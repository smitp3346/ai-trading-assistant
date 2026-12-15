from __future__ import annotations

from dataclasses import dataclass

from app.schemas import FeatureSnapshot, MarketSnapshot, SentimentSnapshot


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass(slots=True)
class FeatureEngine:
    def build(self, market: MarketSnapshot, sentiment: SentimentSnapshot) -> FeatureSnapshot:
        lookup = {metric.label: metric for metric in market.metrics}

        nifty = lookup["NIFTY 50"].value
        gift = lookup["Gift Nifty"].value
        vix = lookup["India VIX"].value
        usd_inr = lookup["USD/INR"].value
        dxy = lookup["DXY"].value
        crude = lookup["Crude Oil"].value
        gold = lookup["Gold"].value
        sp500 = lookup["S&P 500"].value
        nasdaq = lookup["NASDAQ"].value
        nikkei = lookup["Nikkei 225"].value
        dax = lookup["DAX"].value

        gap_pct = ((gift - nifty) / nifty) * 100
        market_score = _clamp((gap_pct / 1.25) + ((13.5 - vix) / 5.0), -1.5, 1.5)
        global_score = _clamp(
            (
                (sp500 - 5600) / 90
                + (nasdaq - 19500) / 120
                + (nikkei - 38900) / 180
                + (dax - 18200) / 160
            )
            / 4.0,
            -1.5,
            1.5,
        )
        news_score = _clamp(
            (sentiment.market_sentiment_index + sentiment.global_sentiment_index + sentiment.sector_sentiment_index) / 3.0,
            -1.5,
            1.5,
        )
        forex_score = _clamp(((83.4 - usd_inr) * 1.6) + ((104.3 - dxy) * 1.1), -1.5, 1.5)
        commodity_score = _clamp(((79.0 - crude) * 0.7) + ((gold - 2350) * 0.02), -1.5, 1.5)
        volatility_score = _clamp((vix - 11.5) / 8.0, 0.0, 1.5)
        final_score = (
            0.35 * market_score
            + 0.25 * global_score
            + 0.20 * news_score
            + 0.10 * forex_score
            + 0.10 * commodity_score
        )

        reason_terms = []
        if gap_pct > 0:
            reason_terms.append(f"Gift Nifty positive by {gap_pct:.2f}%")
        else:
            reason_terms.append(f"Gift Nifty negative by {abs(gap_pct):.2f}%")
        if sentiment.market_sentiment_index >= 0:
            reason_terms.append("News sentiment is constructive")
        else:
            reason_terms.append("News sentiment is cautious")
        if vix < 14:
            reason_terms.append("Volatility remains contained")
        if crude < 80:
            reason_terms.append("Crude oil is easing")
        if usd_inr < 83.4:
            reason_terms.append("Rupee pressure is limited")

        return FeatureSnapshot(
            market_score=round(market_score, 3),
            global_score=round(global_score, 3),
            news_score=round(news_score, 3),
            forex_score=round(forex_score, 3),
            commodity_score=round(commodity_score, 3),
            final_score=round(final_score, 3),
            gap_pct=round(gap_pct, 3),
            volatility_score=round(volatility_score, 3),
            reason_terms=reason_terms,
        )

