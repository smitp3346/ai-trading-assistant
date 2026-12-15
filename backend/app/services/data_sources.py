from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.schemas import MarketMetric, MarketSnapshot, NewsItem


def _stable_seed(*parts: str) -> int:
    seed = 0
    for part in parts:
        for char in part:
            seed = (seed * 33 + ord(char)) % 2_147_483_647
    return seed


def _trend_series(base: float, drift: float, volatility: float, count: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    values = [base]
    for idx in range(1, count):
        shock = rng.uniform(-volatility, volatility)
        seasonal = math.sin(idx / 4.0) * volatility * 0.35
        values.append(max(0.01, values[-1] * (1 + drift + shock + seasonal)))
    return values


@dataclass(slots=True)
class SyntheticMarketDataSource:
    name: str = "synthetic"

    def fetch(self) -> MarketSnapshot:
        now = datetime.now(tz=UTC)
        seed = _stable_seed(now.strftime("%Y%m%d%H"))

        nifty_close = 22400.0
        gift_nifty = nifty_close * (1 + 0.007 + math.sin(now.hour) * 0.0008)
        sp500 = 5600 + math.sin(now.hour / 3) * 40
        nasdaq = 19500 + math.cos(now.hour / 4) * 55
        dow = 39500 + math.sin(now.hour / 5) * 35
        nikkei = 38900 + math.sin(now.hour / 6) * 110
        dax = 18200 + math.cos(now.hour / 5) * 75
        usd_inr = 83.25 + math.sin(now.hour / 7) * 0.18
        dxy = 104.20 + math.cos(now.hour / 8) * 0.25
        gold = 2350 + math.sin(now.hour / 6) * 14
        silver = 29.0 + math.cos(now.hour / 8) * 0.3
        crude = 79.5 + math.sin(now.hour / 5) * 1.1
        india_vix = 12.8 + abs(math.sin(now.hour / 5)) * 1.9
        bank_nifty = 48200 + math.sin(now.hour / 4) * 220

        candles = []
        series = _trend_series(nifty_close * 0.985, 0.0008, 0.0025, 24, seed)
        for index, close in enumerate(series):
            open_price = close * (1 - 0.0008)
            high = max(open_price, close) * 1.0015
            low = min(open_price, close) * 0.9985
            candles.append(
                {
                    "time": (now - timedelta(minutes=24 - index)).isoformat(),
                    "open": round(open_price, 2),
                    "high": round(high, 2),
                    "low": round(low, 2),
                    "close": round(close, 2),
                    "volume": int(1_000_000 + index * 15_000),
                }
            )

        metrics = [
            MarketMetric(label="NIFTY 50", value=nifty_close, change_pct=0.42, unit="pts", trend="up"),
            MarketMetric(label="BANK NIFTY", value=bank_nifty, change_pct=0.55, unit="pts", trend="up"),
            MarketMetric(label="India VIX", value=india_vix, change_pct=-1.85, unit="", trend="down"),
            MarketMetric(label="Gift Nifty", value=gift_nifty, change_pct=0.71, unit="pts", trend="up"),
            MarketMetric(label="S&P 500", value=sp500, change_pct=0.33, unit="pts", trend="up"),
            MarketMetric(label="NASDAQ", value=nasdaq, change_pct=0.47, unit="pts", trend="up"),
            MarketMetric(label="Dow Jones", value=dow, change_pct=0.21, unit="pts", trend="up"),
            MarketMetric(label="Nikkei 225", value=nikkei, change_pct=0.16, unit="pts", trend="up"),
            MarketMetric(label="DAX", value=dax, change_pct=-0.08, unit="pts", trend="down"),
            MarketMetric(label="USD/INR", value=usd_inr, change_pct=0.06, unit="", trend="up"),
            MarketMetric(label="DXY", value=dxy, change_pct=0.11, unit="", trend="up"),
            MarketMetric(label="Gold", value=gold, change_pct=0.04, unit="$/oz", trend="up"),
            MarketMetric(label="Silver", value=silver, change_pct=-0.15, unit="$/oz", trend="down"),
            MarketMetric(label="Crude Oil", value=crude, change_pct=-0.62, unit="$/bbl", trend="down"),
        ]

        return MarketSnapshot(
            timestamp=now,
            source=self.name,
            metrics=metrics,
            candles=candles,
            notes=[
                "Synthetic market feed active.",
                "Connect live providers for production deployment.",
            ],
        )


@dataclass(slots=True)
class SyntheticNewsSource:
    name: str = "synthetic-news"

    def fetch(self) -> list[NewsItem]:
        now = datetime.now(tz=UTC)
        headline_bank = [
            ("US futures extend gains after softer inflation print", "global", 0.72, 0.9),
            ("Gift Nifty trades higher in early pre-market session", "india", 0.88, 1.0),
            ("Crude eases on supply optimism, aiding import-sensitive economies", "commodities", 0.64, 0.7),
            ("Rupee steady as dollar index cools", "forex", 0.31, 0.4),
            ("Banks see selective profit booking after strong run", "banking", -0.18, 0.5),
            ("Asian equities mixed as Japan leads regional strength", "global", 0.15, 0.3),
            ("Risk appetite improves ahead of key macro print", "macro", 0.43, 0.8),
        ]

        items: list[NewsItem] = []
        for index, (title, category, sentiment, impact) in enumerate(headline_bank):
            items.append(
                NewsItem(
                    title=title,
                    source="synthetic-wire",
                    category=category,
                    sentiment=sentiment,
                    impact=impact,
                    published_at=now - timedelta(minutes=index * 17),
                )
            )
        return items

