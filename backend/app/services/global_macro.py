from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import yfinance as yf

logger = logging.getLogger(__name__)


def _safe_close(frame: Any) -> float | None:
    try:
        if frame is None or frame.empty:
            return None
        return float(frame["Close"].dropna().iloc[-1])
    except Exception:
        return None


def _safe_change(frame: Any) -> float | None:
    try:
        if frame is None or frame.empty:
            return None
        close = float(frame["Close"].dropna().iloc[-1])
        open_ = float(frame["Open"].dropna().iloc[0])
        return round(((close - open_) / open_) * 100.0, 4)
    except Exception:
        return None


def _fetch_macro_quote(ticker: str) -> tuple[float | None, float | None]:
    """Fetch one macro quote without allowing provider errors to escape."""
    try:
        history = yf.Ticker(ticker).history(period="1d", interval="1m", auto_adjust=False)
        if history is None or history.empty:
            history = yf.Ticker(ticker).history(period="5d", interval="1d", auto_adjust=False)
        return _safe_close(history), _safe_change(history)
    except Exception:
        return None, None


@dataclass(slots=True)
class MacroPipeline:
    symbols: dict[str, str] = field(
        default_factory=lambda: {
            "NASDAQ": "^IXIC",
            "SP500": "^GSPC",
            "DXY": "DX-Y.NYB",
            "CRUDE": "CL=F",
        }
    )
    snapshot: list[dict[str, Any]] = field(default_factory=list)
    last_refresh: datetime | None = None
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)
    _warning_symbols: set[str] = field(default_factory=set, init=False, repr=False)

    async def refresh_once(self) -> list[dict[str, Any]]:
        async with self._lock:
            rows: list[dict[str, Any]] = []
            for label, ticker in self.symbols.items():
                close, change_pct = await asyncio.to_thread(_fetch_macro_quote, ticker)
                previous = next((item for item in self.snapshot if item.get("symbol") == label), None)
                if close is None and previous and previous.get("close") is not None:
                    close = previous["close"]
                    change_pct = previous.get("changePct")

                if close is None and label not in self._warning_symbols:
                    logger.warning("Yahoo macro data unavailable for %s; skipping", label)
                    self._warning_symbols.add(label)

                rows.append(
                    {
                        "symbol": label,
                        "ticker": ticker,
                        "close": close,
                        "changePct": change_pct,
                        "timestamp": datetime.now(tz=UTC).isoformat(),
                        "status": "LIVE" if close is not None else "UNAVAILABLE",
                    }
                )

            self.snapshot = rows
            self.last_refresh = datetime.now(tz=UTC)
            return rows

    async def run_forever(self, interval_seconds: int = 300) -> None:
        while True:
            try:
                await self.refresh_once()
            except Exception as exc:  # pragma: no cover - background safety
                logger.warning("Macro refresh failed; keeping the last known values: %s", exc)
            await asyncio.sleep(interval_seconds)

    def get_snapshot(self) -> list[dict[str, Any]]:
        return self.snapshot


macro_pipeline = MacroPipeline()
