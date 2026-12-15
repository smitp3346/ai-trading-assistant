from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from calendar import timegm
from typing import Iterable
from difflib import SequenceMatcher

import feedparser
import httpx

from app.core.config import settings
from app.db import SessionLocal, clear_news_table
from app.models import NewsArticle
from app.schemas import NewsItem, SentimentSnapshot
from app.services.sentiment import get_sentiment_analyzer


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


def _clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _normalize(value: str) -> str:
    text = value.lower()
    text = re.sub(r"[^a-z0-9\s]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _headline_hash(headline: str) -> str:
    return hashlib.sha256(_normalize(headline).encode("utf-8")).hexdigest()


def _parse_datetime(entry: dict) -> datetime:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                return datetime.fromtimestamp(timegm(parsed), tz=UTC)
            except Exception:
                pass

    for key in ("published", "updated", "created"):
        raw = entry.get(key)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
                return dt.astimezone(UTC)
            except Exception:
                pass

    return _utcnow()


def _infer_category(headline: str, source: str) -> str:
    text = f"{headline} {source}".lower()

    if any(token in text for token in ("rupee", "forex", "usd", "dxy", "currency", "exchange")):
        return "forex"
    if any(token in text for token in ("oil", "gold", "silver", "commodity", "crude")):
        return "commodities"
    if any(token in text for token in ("bank", "banking", "nbfc", "rbi", "interest")):
        return "banking"
    if any(token in text for token in ("nifty", "sensex", "india", "bse", "nse", "market")):
        return "india"
    if any(token in text for token in ("wall street", "fed", "dow", "nasdaq", "spx", "us ", "global", "europe", "asia")):
        return "global"

    return "macro"


def _source_weight(source: str) -> float:
    return settings.source_weights.get(source, 0.8)


@dataclass(slots=True)
class RawNewsItem:
    headline: str
    source: str
    category: str
    url: str | None
    summary: str | None
    timestamp: datetime
    source_weight: float

    @property
    def text(self) -> str:
        return f"{self.headline}. {self.summary or ''}".strip()

    @property
    def hash(self) -> str:
        return _headline_hash(self.headline)


class FinancialNewsPipeline:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._analyzer = get_sentiment_analyzer()
        self._last_refresh: datetime | None = None

    async def refresh_once(self, clear_before_first_batch: bool = False) -> int:
        async with self._lock:
            if clear_before_first_batch:
                clear_news_table()

            raw_items = await self._fetch_all_feeds()
            unique_items = self._dedupe(raw_items)

            if not unique_items:
                self._last_refresh = _utcnow()
                return 0

            scores = self._analyzer.score_texts([item.text for item in unique_items])
            persisted = self._persist(unique_items, scores)
            self._last_refresh = _utcnow()
            return persisted

    async def _fetch_all_feeds(self) -> list[RawNewsItem]:
        headers = {"User-Agent": settings.rss_user_agent}
        timeout = httpx.Timeout(20.0, connect=10.0)

        async with httpx.AsyncClient(headers=headers, timeout=timeout, follow_redirects=True) as client:
            responses = await asyncio.gather(
                *[client.get(url) for url in settings.rss_feeds],
                return_exceptions=True,
            )

        items: list[RawNewsItem] = []
        for response in responses:
            if isinstance(response, Exception):
                continue

            parsed = feedparser.parse(response.content)
            feed_source = _clean_text(parsed.feed.get("title", "")).strip() or "RSS"

            for entry in parsed.entries:
                headline = _clean_text(entry.get("title", ""))
                if not headline:
                    continue

                summary = _clean_text(entry.get("summary") or entry.get("description"))
                timestamp = _parse_datetime(entry)
                category = _infer_category(headline, feed_source)
                source_weight = _source_weight(feed_source)
                url = entry.get("link")

                items.append(
                    RawNewsItem(
                        headline=headline,
                        source=feed_source,
                        category=category,
                        url=url,
                        summary=summary,
                        timestamp=timestamp,
                        source_weight=source_weight,
                    )
                )

        return items

    def _dedupe(self, items: list[RawNewsItem]) -> list[RawNewsItem]:
        if not items:
            return []

        ordered = sorted(items, key=lambda item: (item.source_weight, item.timestamp), reverse=True)
        keep: list[RawNewsItem] = []

        threshold = settings.dedupe_threshold
        if threshold > 1:
            threshold = threshold / 100.0

        for item in ordered:
            normalized = _normalize(item.headline)
            duplicate = False

            for kept_item in keep:
                kept_normalized = _normalize(kept_item.headline)
                similarity = SequenceMatcher(None, normalized, kept_normalized).ratio()
                if similarity >= threshold:
                    duplicate = True
                    break

            if not duplicate:
                keep.append(item)

        return keep

    def _persist(self, items: list[RawNewsItem], scores: list[float]) -> int:
        persisted = 0

        with SessionLocal() as session:
            for item, sentiment_score in zip(items, scores):
                impact_score = round(float(sentiment_score) * item.source_weight, 6)

                existing = session.query(NewsArticle).filter(NewsArticle.headline_hash == item.hash).one_or_none()

                if existing:
                    existing.headline = item.headline
                    existing.source = item.source
                    existing.category = item.category
                    existing.url = item.url
                    existing.summary = item.summary
                    existing.timestamp = item.timestamp
                    existing.sentiment_score = float(sentiment_score)
                    existing.impact_score = impact_score
                    existing.source_weight = item.source_weight
                    existing.is_mock = False
                else:
                    session.add(
                        NewsArticle(
                            headline=item.headline,
                            headline_hash=item.hash,
                            source=item.source,
                            category=item.category,
                            url=item.url,
                            summary=item.summary,
                            timestamp=item.timestamp,
                            sentiment_score=float(sentiment_score),
                            impact_score=impact_score,
                            source_weight=item.source_weight,
                            is_mock=False,
                        )
                    )

                persisted += 1

            session.commit()

        return persisted

    def _query_items(self, session, limit: int = 12) -> list[NewsArticle]:
        cutoff = _utcnow() - timedelta(hours=24)

        return (
            session.query(NewsArticle)
            .filter(NewsArticle.timestamp >= cutoff)
            .order_by(NewsArticle.timestamp.desc(), NewsArticle.impact_score.desc())
            .limit(max(1, limit * 4))
            .all()
        )

    def _weighted_average(self, items: Iterable[NewsArticle]) -> float:
        values = []
        weights = []

        for item in items:
            weight = max(0.25, abs(item.impact_score) + 0.25)
            values.append(item.sentiment_score * weight)
            weights.append(weight)

        if not values:
            return 0.0

        return float(sum(values) / sum(weights))

    def get_snapshot(self, limit: int = 12) -> SentimentSnapshot:
        with SessionLocal() as session:
            items = self._query_items(session, limit=limit)

            if not items:
                return SentimentSnapshot(
                    market_sentiment_index=0.0,
                    global_sentiment_index=0.0,
                    sector_sentiment_index=0.0,
                    shock_score=0.0,
                    headlines=[],
                )

            market_items = [
                item
                for item in items
                if item.category in {"india", "banking"}
                or item.source in {"MoneyControl", "Economic Times"}
            ]

            global_items = [
                item
                for item in items
                if item.category in {"global", "macro"}
                or item.source in {"Reuters", "Investing.com"}
            ]

            sector_items = items

            high_impact = sorted(
                items,
                key=lambda item: (abs(item.impact_score), item.timestamp),
                reverse=True,
            )[:limit]

            shock_score = max((abs(item.impact_score) for item in items[:5]), default=0.0)

            headlines = [
                NewsItem(
                    title=item.headline,
                    source=item.source,
                    category=item.category,
                    sentiment=round(float(item.sentiment_score), 4),
                    impact=round(float(item.impact_score), 4),
                    published_at=item.timestamp,
                    summary=item.summary,
                    url=item.url,
                )
                for item in high_impact
            ]

            return SentimentSnapshot(
                market_sentiment_index=round(self._weighted_average(market_items), 4),
                global_sentiment_index=round(self._weighted_average(global_items), 4),
                sector_sentiment_index=round(self._weighted_average(sector_items), 4),
                shock_score=round(float(shock_score), 4),
                headlines=headlines,
            )


news_pipeline = FinancialNewsPipeline()