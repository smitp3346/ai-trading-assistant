from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from calendar import timegm
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"\s+")


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


def _clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    text = _WORD_RE.sub(" ", text)
    return text.strip()


def _normalize(value: str) -> str:
    text = value.lower()
    text = re.sub(r"[^a-z0-9\s]+", " ", text)
    return _WORD_RE.sub(" ", text).strip()


def _parse_datetime(entry: dict[str, Any]) -> datetime:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                return datetime.fromtimestamp(timegm(parsed), tz=UTC)
            except Exception:
                continue

    for key in ("published", "updated", "created"):
        raw = entry.get(key)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
                return dt.astimezone(UTC)
            except Exception:
                continue

    return _utcnow()


def _sentiment_score(text: str) -> float:
    try:
        from textblob import TextBlob

        score = float(TextBlob(text).sentiment.polarity)
        return max(-1.0, min(1.0, round(score, 4)))
    except Exception as exc:  # pragma: no cover - optional dependency/runtime issue
        logger.warning("TextBlob sentiment failed: %s", exc)
        lowered = text.lower()
        positive_markers = ("beat", "surge", "rally", "gain", "bull", "up", "record", "profit", "strong")
        negative_markers = ("fall", "drop", "slump", "bear", "down", "loss", "weak", "risk", "slow")
        score = 0.0
        if any(marker in lowered for marker in positive_markers):
            score += 0.3
        if any(marker in lowered for marker in negative_markers):
            score -= 0.3
        return max(-1.0, min(1.0, round(score, 4)))


def _make_id(headline: str, source: str, timestamp: datetime) -> str:
    base = f"{_normalize(headline)}|{source}|{timestamp.isoformat()}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()


@dataclass(slots=True)
class LiveNewsItem:
    id: str
    timestamp: str
    headline: str
    source: str
    sentiment_score: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "headline": self.headline,
            "source": self.source,
            "sentiment_score": self.sentiment_score,
        }


class LiveNewsService:
    def __init__(self) -> None:
        self.rss_urls = list(settings.rss_feeds)

    async def fetch(self) -> list[dict[str, Any]]:
        rss_items = await self._fetch_rss_news()

        merged: dict[str, LiveNewsItem] = {}
        for item in rss_items:
            merged.setdefault(item.id, item)

        ordered = sorted(merged.values(), key=lambda item: (item.timestamp, item.id), reverse=True)
        return [item.as_dict() for item in ordered]

    async def _fetch_rss_news(self) -> list[LiveNewsItem]:
        headers = {"User-Agent": settings.rss_user_agent}
        timeout = httpx.Timeout(20.0, connect=10.0)

        async with httpx.AsyncClient(headers=headers, timeout=timeout, follow_redirects=True) as client:
            responses = await asyncio.gather(
                *[client.get(url) for url in self.rss_urls],
                return_exceptions=True,
            )

        items: list[LiveNewsItem] = []
        for response in responses:
            if isinstance(response, Exception):
                logger.warning("RSS request failed: %s", response)
                continue

            parsed = feedparser.parse(response.content)
            feed_title = _clean_text(parsed.feed.get("title", "")) or "RSS"
            for entry in parsed.entries:
                headline = _clean_text(entry.get("title", ""))
                if not headline:
                    continue
                summary = _clean_text(entry.get("summary") or entry.get("description"))
                timestamp = _parse_datetime(entry)
                score = _sentiment_score(f"{headline}. {summary}".strip())
                items.append(
                    LiveNewsItem(
                        id=_make_id(headline, feed_title, timestamp),
                        timestamp=timestamp.isoformat(),
                        headline=headline,
                        source=feed_title,
                        sentiment_score=score,
                    )
                )
        return items

live_news_service = LiveNewsService()
