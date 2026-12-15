from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from app.schemas import DashboardSnapshot, MarketSnapshot, PredictionSnapshot, SentimentSnapshot
from app.services.data_sources import SyntheticMarketDataSource
from app.services.FinancialNewsPipeline import news_pipeline
from app.services.feature_engine import FeatureEngine
from app.services.predictor import HybridPredictor


@dataclass
class TradingIntelEngine:
    market_source: SyntheticMarketDataSource = field(default_factory=SyntheticMarketDataSource)
    feature_engine: FeatureEngine = field(default_factory=FeatureEngine)
    predictor: HybridPredictor = field(default_factory=HybridPredictor)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)
    _last_market: MarketSnapshot | None = field(default=None, init=False, repr=False)
    _last_prediction: PredictionSnapshot | None = field(default=None, init=False, repr=False)

    async def market_data(self) -> MarketSnapshot:
        async with self._lock:
            self._last_market = self.market_source.fetch()
            return self._last_market

    async def news_sentiment(self) -> SentimentSnapshot:
        return news_pipeline.get_snapshot()

    async def prediction(self) -> PredictionSnapshot:
        market = await self.market_data()
        sentiment = await self.news_sentiment()
        features = self.feature_engine.build(market, sentiment)
        previous_gap = self._last_prediction.feature_snapshot.gap_pct if self._last_prediction else None
        prediction = self.predictor.predict(features, sentiment, previous_gap_pct=previous_gap)
        self._last_prediction = prediction
        return prediction

    async def dashboard(self) -> DashboardSnapshot:
        market = await self.market_data()
        sentiment = await self.news_sentiment()
        features = self.feature_engine.build(market, sentiment)
        previous_gap = self._last_prediction.feature_snapshot.gap_pct if self._last_prediction else None
        prediction = self.predictor.predict(features, sentiment, previous_gap_pct=previous_gap)
        self._last_prediction = prediction
        return DashboardSnapshot(timestamp=prediction.timestamp, market=market, sentiment=sentiment, prediction=prediction)


engine = TradingIntelEngine()
