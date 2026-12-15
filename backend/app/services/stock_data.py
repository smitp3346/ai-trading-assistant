from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Any

from fastapi import HTTPException


logger = logging.getLogger(__name__)

SYMBOL_MAP = {
    "NIFTY": "^NSEI",
    "NIFTY50": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
    "BANK_NIFTY": "^NSEBANK",
    "NIFTYMIDCAP": "^NSEMDCP50",
    # Yahoo Finance does not expose a consistently reliable dedicated GIFT Nifty
    # ticker through yfinance. Use the NIFTY 50 index as the most stable fallback.
    "GIFTNIFTY": "^NSEI",
    "SENSEX": "^BSESN",
}


@lru_cache(maxsize=32)
def _resolve_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper().replace(" ", "").replace("-", "_")
    return SYMBOL_MAP.get(normalized, symbol.strip())


def fetch_latest_close_price(symbol: str) -> dict[str, Any]:
    """Fetch the latest close price for a symbol using yfinance.

    Returns a small JSON-serializable payload and raises HTTPException if the
    symbol cannot be resolved or the downloaded data is empty.
    """

    try:
        import yfinance as yf
    except ImportError as exc:  # pragma: no cover - install-time issue
        raise HTTPException(
            status_code=503,
            detail="yfinance is not installed. Run `pip install yfinance`.",
        ) from exc

    ticker_symbol = _resolve_symbol(symbol)
    ticker = yf.Ticker(ticker_symbol)
    debug_mode = os.getenv("MARKET_DATA_DEBUG", "0").lower() in {"1", "true", "yes", "on"}

    logger.info("Fetching market data", extra={"symbol": symbol.upper(), "ticker": ticker_symbol})

    try:
        history = ticker.history(period="1d", interval="1m", auto_adjust=False)
    except Exception as exc:  # pragma: no cover - upstream/network issue
        logger.exception(
            "Yahoo Finance history request failed",
            extra={"symbol": symbol.upper(), "ticker": ticker_symbol},
        )
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch market data for {symbol}: {exc}",
        ) from exc

    if history is None or history.empty:
        if debug_mode:
            try:
                info = ticker.info
                logger.warning(
                    "Empty history returned by Yahoo Finance",
                    extra={
                        "symbol": symbol.upper(),
                        "ticker": ticker_symbol,
                        "history_empty": True,
                        "info_available": bool(info),
                        "info_keys": list(info.keys())[:20] if isinstance(info, dict) else None,
                    },
                )
            except Exception as exc:  # pragma: no cover - upstream/network issue
                logger.exception(
                    "Yahoo Finance info lookup failed after empty history",
                    extra={"symbol": symbol.upper(), "ticker": ticker_symbol},
                )
                logger.debug("Ticker info lookup error: %s", exc)
        else:
            logger.warning(
                "Empty history returned by Yahoo Finance",
                extra={"symbol": symbol.upper(), "ticker": ticker_symbol, "history_empty": True},
            )

        raise HTTPException(
            status_code=404,
            detail=f"No price data available for {symbol} using ticker {ticker_symbol}",
        )

    latest_close = float(history["Close"].dropna().iloc[-1])
    latest_index = history.index[-1]

    return {
        "symbol": symbol.upper(),
        "ticker": ticker_symbol,
        "close": round(latest_close, 2),
        "timestamp": latest_index.isoformat() if hasattr(latest_index, "isoformat") else str(latest_index),
    }


def fetch_market_summary() -> list[dict[str, Any]]:
    """Fetch the latest close price for the dashboard's core indices."""

    symbols = ["NIFTY50", "BANKNIFTY", "NIFTYMIDCAP", "GIFTNIFTY", "SENSEX"]
    summary: list[dict[str, Any]] = []

    for symbol in symbols:
        try:
            summary.append(fetch_latest_close_price(symbol))
        except HTTPException as exc:
            summary.append(
                {
                    "symbol": symbol,
                    "ticker": _resolve_symbol(symbol),
                    "close": None,
                    "timestamp": None,
                    "error": exc.detail if isinstance(exc.detail, str) else "Failed to fetch price",
                }
            )

    return summary
