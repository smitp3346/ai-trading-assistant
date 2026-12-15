from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


Direction = Literal["UP", "DOWN", "FLAT"]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]


class MarketMetric(BaseModel):
    label: str
    value: float
    change_pct: float
    unit: str = ""
    trend: Literal["up", "down", "flat"] = "flat"


class NewsItem(BaseModel):
    title: str
    source: str
    category: str
    sentiment: float
    impact: float
    published_at: datetime
    summary: str | None = None
    url: str | None = None


class FeatureSnapshot(BaseModel):
    market_score: float
    global_score: float
    news_score: float
    forex_score: float
    commodity_score: float
    final_score: float
    gap_pct: float
    volatility_score: float
    reason_terms: list[str] = Field(default_factory=list)


class SentimentSnapshot(BaseModel):
    market_sentiment_index: float
    global_sentiment_index: float
    sector_sentiment_index: float
    shock_score: float
    headlines: list[NewsItem]


class PredictionSnapshot(BaseModel):
    timestamp: datetime
    direction: Direction
    expected_move_pct: float
    confidence: int
    risk_level: RiskLevel
    final_score: float
    reasons: list[str]
    what_changed: list[str]
    feature_snapshot: FeatureSnapshot
    sentiment_snapshot: SentimentSnapshot


class MarketSnapshot(BaseModel):
    timestamp: datetime
    source: str
    metrics: list[MarketMetric]
    candles: list[dict[str, Any]]
    notes: list[str] = Field(default_factory=list)


class DashboardSnapshot(BaseModel):
    timestamp: datetime
    market: MarketSnapshot
    sentiment: SentimentSnapshot
    prediction: PredictionSnapshot
