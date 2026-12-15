from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, pd.NA)
    return 100 - (100 / (1 + rs))


@dataclass
class RollingFeaturePipeline:
    window: int = 120
    buffer: list[dict[str, Any]] = field(default_factory=list)

    def append_tick(self, tick: dict[str, Any]) -> None:
        self.buffer.append(tick)
        if len(self.buffer) > self.window:
            self.buffer = self.buffer[-self.window :]

    def to_frame(self) -> pd.DataFrame:
        if not self.buffer:
            return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        frame = pd.DataFrame(self.buffer)
        if "timestamp" in frame.columns:
            frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce", utc=True)
            frame = frame.dropna(subset=["timestamp"])
            frame = frame.sort_values("timestamp")
        return frame

    def build_features(self) -> pd.DataFrame:
        frame = self.to_frame()
        if frame.empty or "close" not in frame.columns:
            return pd.DataFrame()

        close = pd.to_numeric(frame["close"], errors="coerce").fillna(method="ffill").fillna(method="bfill")
        volume = pd.to_numeric(frame.get("volume", pd.Series(index=frame.index, dtype="float64")), errors="coerce").fillna(0.0)

        features = pd.DataFrame(index=frame.index)
        features["close"] = close
        features["return_1"] = close.pct_change().fillna(0.0)
        features["ema_12"] = _ema(close, 12)
        features["ema_26"] = _ema(close, 26)
        features["macd"] = features["ema_12"] - features["ema_26"]
        features["macd_signal"] = _ema(features["macd"].fillna(0.0), 9)
        features["rsi_14"] = _rsi(close, 14).fillna(50.0)
        features["volume_momentum"] = volume.pct_change().replace([pd.NA, pd.NaT], 0.0).fillna(0.0)
        features["volatility_20"] = close.pct_change().rolling(20).std().fillna(0.0)
        return features.fillna(0.0)

    def latest_row(self) -> dict[str, float]:
        features = self.build_features()
        if features.empty:
            return {}
        row = features.iloc[-1].to_dict()
        return {key: float(value) for key, value in row.items() if value is not None}


feature_pipeline = RollingFeaturePipeline()

