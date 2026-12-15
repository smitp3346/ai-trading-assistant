from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from app.schemas import FeatureSnapshot, PredictionSnapshot, SentimentSnapshot


def _direction(score: float) -> str:
    if score > 0.5:
        return "UP"
    if score < -0.5:
        return "DOWN"
    return "FLAT"


def _risk(volatility_score: float, shock_score: float) -> str:
    if volatility_score > 0.95 or shock_score > 0.6:
        return "HIGH"
    if volatility_score > 0.55 or shock_score > 0.35:
        return "MEDIUM"
    return "LOW"


@dataclass(slots=True)
class HybridPredictor:
    def predict(self, features: FeatureSnapshot, sentiment: SentimentSnapshot, previous_gap_pct: float | None = None) -> PredictionSnapshot:
        final_score = features.final_score
        direction = _direction(final_score)
        expected_move_pct = round((features.gap_pct * 0.55) + (final_score * 1.15), 2)

        confidence_raw = 55 + abs(final_score) * 28 + max(0.0, (features.gap_pct / 2.5) * 8)
        confidence_raw -= features.volatility_score * 12
        confidence_raw += max(0.0, sentiment.market_sentiment_index * 6)
        confidence = int(max(5, min(99, round(confidence_raw))))

        risk_level = _risk(features.volatility_score, sentiment.shock_score)

        reasons = list(features.reason_terms)
        if final_score > 0:
            reasons.append("Composite score tilts bullish")
        elif final_score < 0:
            reasons.append("Composite score tilts bearish")
        else:
            reasons.append("Composite score is balanced")

        what_changed: list[str] = []
        if previous_gap_pct is not None:
            delta = features.gap_pct - previous_gap_pct
            if abs(delta) >= 0.1:
                direction_word = "higher" if delta > 0 else "lower"
                what_changed.append(f"Gap estimate is {direction_word} by {abs(delta):.2f}% versus the prior snapshot")

        if sentiment.shock_score > 0.4:
            what_changed.append("A news shock pattern is visible in the latest headlines")
        if features.volatility_score > 0.6:
            what_changed.append("Volatility has increased and is reducing confidence")

        return PredictionSnapshot(
            timestamp=datetime.now(tz=UTC),
            direction=direction,
            expected_move_pct=expected_move_pct,
            confidence=confidence,
            risk_level=risk_level,
            final_score=round(final_score, 3),
            reasons=reasons,
            what_changed=what_changed or ["No major delta detected since the last refresh"],
            feature_snapshot=features,
            sentiment_snapshot=sentiment,
        )

