from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import yfinance as yf

logger = logging.getLogger(__name__)

YAHOO_OPTION_SYMBOLS: dict[str, str] = {
    "NIFTY": "^NSEI",
    "NIFTY50": "^NSEI",
    "NIFTY_50": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
    "BANK_NIFTY": "^NSEBANK",
    "SENSEX": "^BSESN",
}


def _normalize_symbol(symbol: str) -> str:
    return symbol.strip().upper().replace(" ", "").replace("-", "_")


def _unavailable(symbol: str, error: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "symbol": _normalize_symbol(symbol),
        "pcr": 0.0,
        "call_oi": 0,
        "put_oi": 0,
        "status": "UNAVAILABLE",
        "timestamp": datetime.now(tz=UTC).isoformat(),
    }
    if error:
        payload["error"] = error
    return payload


def _sum_open_interest(frame: Any) -> int:
    if frame is None or getattr(frame, "empty", True) or "openInterest" not in frame.columns:
        return 0
    values = frame["openInterest"].fillna(0)
    return int(values.sum())


def fetch_live_option_chain(symbol: str) -> dict:
    """Fetch the nearest Yahoo expiry and calculate CE/PE OI and PCR.

    Yahoo does not publish options for every Indian index. In that case this
    function returns a stable ``UNAVAILABLE`` payload rather than inventing
    live derivatives data or breaking the WebSocket stream.
    """
    normalized = _normalize_symbol(symbol)
    yahoo_symbol = YAHOO_OPTION_SYMBOLS.get(normalized)
    if not yahoo_symbol:
        return _unavailable(normalized, "No Yahoo options symbol is configured")

    try:
        ticker = yf.Ticker(yahoo_symbol)
        expiries = tuple(ticker.options or ())
        if not expiries:
            return _unavailable(normalized, "No option expiries returned by Yahoo Finance")

        chain = ticker.option_chain(expiries[0])
        call_oi = _sum_open_interest(chain.calls)
        put_oi = _sum_open_interest(chain.puts)
        if call_oi <= 0 and put_oi <= 0:
            return _unavailable(normalized, "Option chain returned no open interest")

        return {
            "symbol": normalized,
            "pcr": round(put_oi / call_oi, 4) if call_oi else 0.0,
            "call_oi": call_oi,
            "put_oi": put_oi,
            "status": "LIVE",
            "expiry": expiries[0],
            "timestamp": datetime.now(tz=UTC).isoformat(),
        }
    except Exception as exc:
        logger.warning("Option chain unavailable for %s via %s: %s", normalized, yahoo_symbol, exc)
        return _unavailable(normalized, str(exc))


__all__ = ["fetch_live_option_chain"]