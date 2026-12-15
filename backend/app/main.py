from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.orders import router as orders_router
from app.db import init_db
from app.dependencies import get_current_user
from app.schemas import DashboardSnapshot
from app.services.global_macro import macro_pipeline
from app.services.nse_corporate_scraper import institutional_archive
from app.services.live_news import live_news_service
from app.services.FinancialNewsPipeline import news_pipeline
from app.services.orchestrator import engine
from app.services.yahoo_stream import market_stream_manager
from app.services.prediction import generate_live_prediction
from app.services.options_data import fetch_live_option_chain


logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


@lru_cache(maxsize=64)
def _resolve_live_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper().replace(" ", "").replace("-", "_")
    mapping = {
        "NIFTY": "NIFTY50",
        "NIFTY50": "NIFTY50",
        "NIFTY_50": "NIFTY50",
        "BANKNIFTY": "BANKNIFTY",
        "BANK_NIFTY": "BANKNIFTY",
        "NIFTYMIDCAP": "NIFTYMIDCAP",
        "GIFTNIFTY": "GIFTNIFTY",
        "SENSEX": "SENSEX",
    }
    return mapping.get(normalized, normalized)


def _normalize_live_symbol(symbol: str) -> str:
    return symbol.strip().upper().replace(" ", "").replace("-", "_")


def _normalize_history_frame(history: Any) -> Any:
    if history is None:
        return None

    try:
        if hasattr(history, "columns"):
            history.columns = [c[0] if isinstance(c, tuple) else c for c in history.columns]
    except Exception:
        pass
    return history


def _coerce_numeric(value: Any) -> float | None:
    extracted = _extract_numeric_price(value)
    return extracted


def _payload_is_empty(payload: Any) -> bool:
    if payload in (None, "", [], {}):
        return True
    if isinstance(payload, dict):
        return not any(value not in (None, "", [], {}) for value in payload.values())
    if isinstance(payload, (list, tuple)):
        return len(payload) == 0
    return False


def _extract_payload_field(payload: Any, keys: tuple[str, ...]) -> float | None:
    if isinstance(payload, dict):
        for key in keys:
            if key in payload:
                value = _coerce_numeric(payload[key])
                if value is not None:
                    return value
        for value in payload.values():
            if isinstance(value, (dict, list, tuple)):
                extracted = _extract_payload_field(value, keys)
                if extracted is not None:
                    return extracted
    elif isinstance(payload, (list, tuple)):
        for item in payload:
            extracted = _extract_payload_field(item, keys)
            if extracted is not None:
                return extracted
    return None


def _build_price_snapshot(
    *,
    symbol: str,
    ticker_symbol: str,
    close_price: float,
    history: Any | None = None,
    status: str,
    source: str,
    error: str | None = None,
) -> dict[str, object]:
    normalized = _normalize_live_symbol(symbol)
    open_price = None
    day_low = None
    day_high = None
    percentage_change = None
    timestamp = datetime.now(tz=UTC).isoformat()

    try:
        history = _normalize_history_frame(history)
        if history is not None and not history.empty:
            close_series = history["Close"].dropna() if "Close" in history else []
            open_series = history["Open"].dropna() if "Open" in history else []
            low_series = history["Low"].dropna() if "Low" in history else []
            high_series = history["High"].dropna() if "High" in history else []

            if len(open_series) > 0:
                open_price = float(open_series.iloc[0])
            if len(low_series) > 0:
                day_low = float(low_series.min())
            if len(high_series) > 0:
                day_high = float(high_series.max())
            if len(close_series) > 0:
                close_price = float(close_series.iloc[-1])
                latest_index = history.index[-1]
                if hasattr(latest_index, "isoformat"):
                    timestamp = latest_index.isoformat()
                else:
                    timestamp = str(latest_index)
    except Exception as exc:
        print(f"[live-price] history augmentation failed for {symbol} ({ticker_symbol}): {exc}", flush=True)

    if open_price in (None, 0):
        open_price = close_price
    if day_low is None:
        day_low = min(open_price, close_price)
    if day_high is None:
        day_high = max(open_price, close_price)

    try:
        if open_price not in (None, 0):
            percentage_change = round(((close_price - float(open_price)) / float(open_price)) * 100.0, 4)
        else:
            percentage_change = 0.0
    except Exception:
        percentage_change = 0.0

    return {
        "symbol": normalized,
        "ticker": ticker_symbol,
        "close": round(float(close_price), 2),
        "open": round(float(open_price), 2) if open_price is not None else None,
        "dayLow": round(float(day_low), 2) if day_low is not None else None,
        "dayHigh": round(float(day_high), 2) if day_high is not None else None,
        "percentageChange": round(float(percentage_change or 0.0), 4),
        "timestamp": timestamp,
        "status": status,
        "source": source,
        "error": error,
    }


def _chart_timestamp_to_ist_epoch(index: Any) -> int:
    """
    lightweight-charts renders against UTC epoch seconds. We intentionally shift
    the wall clock into IST first so the visible x-axis aligns with NSE trading
    hours in the browser UI.
    """
    try:
        if getattr(index, "tzinfo", None) is None and hasattr(index, "tz_localize"):
            aware_index = index.tz_localize("UTC")
        else:
            aware_index = index

        if hasattr(aware_index, "tz_convert"):
            ist_index = aware_index.tz_convert(IST)
        elif hasattr(aware_index, "astimezone"):
            ist_index = aware_index.astimezone(IST)
        else:
            ist_index = datetime.fromtimestamp(float(aware_index), tz=IST)

        if hasattr(ist_index, "to_pydatetime"):
            ist_datetime = ist_index.to_pydatetime()
        else:
            ist_datetime = ist_index

        return int(ist_datetime.replace(tzinfo=UTC).timestamp())
    except Exception:
        return int(index.timestamp())


def _extract_numeric_price(payload: Any) -> float | None:
    if payload is None:
        return None

    if isinstance(payload, bool):
        return None

    if isinstance(payload, (int, float)):
        return float(payload)

    if isinstance(payload, str):
        try:
            return float(payload.replace(",", "").strip())
        except ValueError:
            return None

    if isinstance(payload, dict):
        if "lastPrice" in payload:
            extracted = _extract_numeric_price(payload["lastPrice"])
            if extracted is not None:
                return extracted

        if "ltp" in payload:
            extracted = _extract_numeric_price(payload["ltp"])
            if extracted is not None:
                return extracted

        for key in ("lastPrice", "ltp", "price", "close", "value", "currentPrice", "last_traded_price"):
            if key in payload:
                extracted = _extract_numeric_price(payload[key])
                if extracted is not None:
                    return extracted

        for value in payload.values():
            extracted = _extract_numeric_price(value)
            if extracted is not None:
                return extracted

    if isinstance(payload, (list, tuple)):
        for item in payload:
            extracted = _extract_numeric_price(item)
            if extracted is not None:
                return extracted

    return None


def _price_snapshot_from_packet(symbol: str, packet: dict[str, Any] | None) -> dict[str, object]:
    normalized = _normalize_live_symbol(symbol)
    if not packet:
        return {
            "symbol": normalized,
            "ticker": normalized,
            "close": None,
            "open": None,
            "dayLow": None,
            "dayHigh": None,
            "percentageChange": None,
            "timestamp": None,
            "status": "loading",
            "source": "yfinance",
        }

    previous_close = _extract_numeric_price(
        packet.get("regularMarketPreviousClose") or packet.get("previousClose")
    )
    close_price = _extract_numeric_price(packet.get("close") or packet.get("ltp") or packet.get("price"))
    if str(packet.get("status", "")).upper() in {"PRE-OPEN", "SETTLING"} and previous_close is not None:
        close_price = previous_close
    open_price = _extract_numeric_price(packet.get("open"))
    day_low = _extract_numeric_price(packet.get("low") or packet.get("dayLow"))
    day_high = _extract_numeric_price(packet.get("high") or packet.get("dayHigh"))
    percentage_change = _extract_numeric_price(packet.get("percentageChange") or packet.get("pChange"))
    change = _extract_numeric_price(packet.get("change"))
    timestamp = packet.get("timestamp")

    if open_price not in (None, 0) and close_price is not None and percentage_change is None:
        try:
            percentage_change = round(((float(close_price) - float(open_price)) / float(open_price)) * 100.0, 4)
        except Exception:
            percentage_change = 0.0

    return {
        "symbol": normalized,
        "ticker": str(packet.get("ticker") or normalized),
        "close": round(float(close_price), 2) if close_price is not None else None,
        "regularMarketPreviousClose": round(float(previous_close), 2) if previous_close is not None else None,
        "previousClose": round(float(previous_close), 2) if previous_close is not None else None,
        "open": round(float(open_price), 2) if open_price is not None else None,
        "dayLow": round(float(day_low), 2) if day_low is not None else None,
        "dayHigh": round(float(day_high), 2) if day_high is not None else None,
        "percentageChange": round(float(percentage_change), 4) if percentage_change is not None else None,
        "change": round(float(change), 2) if change is not None else None,
        "timestamp": timestamp,
        "status": str(packet.get("mode") or packet.get("status") or packet.get("type") or packet.get("source") or "live"),
        "source": str(packet.get("source") or "yfinance"),
    }


def _fetch_latest_close_price(symbol: str) -> dict[str, object]:
    normalized = _resolve_live_symbol(symbol)
    packet = market_stream_manager.get_latest_packet(normalized)
    if packet is None:
        packet = market_stream_manager.get_latest_packet(symbol)
    if packet is None:
        packet = market_stream_manager.fetch_snapshot_sync(normalized)
        print(f"[live-price] cache miss for {normalized}; fetched fresh Yahoo snapshot", flush=True)
    return _price_snapshot_from_packet(normalized, packet)


def _seed_market_stream_payload(symbol: str) -> dict[str, object]:
    normalized = _resolve_live_symbol(symbol)
    packet = market_stream_manager.get_latest_packet(normalized) or market_stream_manager.get_latest_packet(symbol)
    if packet is None:
        # Seed immediately on a fresh browser connection instead of waiting
        # for the next 30-second polling cycle.
        packet = market_stream_manager.fetch_snapshot_sync(normalized)
    snapshot = _price_snapshot_from_packet(normalized, packet)
    close_value = snapshot.get("close")
    change_value = snapshot.get("percentageChange")
    return {
        "type": "seed",
        "symbol": snapshot["symbol"],
        "ticker": snapshot["ticker"],
        "ltp": close_value,
        "price": close_value,
        "change": change_value,
        "change": snapshot.get("change"),
        "open": snapshot.get("open"),
        "high": snapshot.get("dayHigh"),
        "low": snapshot.get("dayLow"),
        "close": close_value,
        "percentageChange": change_value,
        "regularMarketPreviousClose": snapshot.get("regularMarketPreviousClose"),
        "previousClose": snapshot.get("previousClose"),
        "timestamp": snapshot.get("timestamp"),
        "status": snapshot.get("status"),
        "source": snapshot.get("source"),
    }


def _fetch_market_summary() -> list[dict[str, object]]:
    symbols = [
        "NIFTY50", "SENSEX", "BANKNIFTY", "NIFTYIT", "NIFTYFINANCE",
        "CRUDEOIL", "GOLD", "USDINR", "GIFTNIFTY",
    ]
    return market_stream_manager.get_market_summary(symbols)


def _extract_option_chain_rows(payload: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "CE" in node or "PE" in node or "ce" in node or "pe" in node:
                rows.append(node)
                return
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    return rows


def _extract_option_chain_expiry(payload: Any) -> str | None:
    if payload is None:
        return None
    if isinstance(payload, str) and payload.strip():
        return payload.strip()
    if isinstance(payload, dict):
        for key in ("expiry", "expiryDate", "expiry_date", "expiry_date_time", "expiry_dt"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        for value in payload.values():
            expiry = _extract_option_chain_expiry(value)
            if expiry:
                return expiry
    if isinstance(payload, (list, tuple)):
        for item in payload:
            expiry = _extract_option_chain_expiry(item)
            if expiry:
                return expiry
    return None


def _sum_option_chain_oi(payload: Any) -> tuple[float, float]:
    call_oi = 0.0
    put_oi = 0.0
    for row in _extract_option_chain_rows(payload):
        ce = row.get("CE") or row.get("ce")
        pe = row.get("PE") or row.get("pe")
        if isinstance(ce, dict):
            ce_oi = _extract_payload_field(ce, ("openInterest", "oi", "totalOI"))
            if ce_oi is not None:
                call_oi += float(ce_oi)
        if isinstance(pe, dict):
            pe_oi = _extract_payload_field(pe, ("openInterest", "oi", "totalOI"))
            if pe_oi is not None:
                put_oi += float(pe_oi)
    return call_oi, put_oi


def _resolve_option_chain_symbol(symbol: str) -> str:
    normalized = _normalize_live_symbol(symbol)
    mapping = {
        "NIFTY50": "NIFTY",
        "NIFTY": "NIFTY",
        "BANKNIFTY": "BANKNIFTY",
        "BANK_NIFTY": "BANKNIFTY",
        "NIFTYMIDCAP": "MIDCPNIFTY",
        "GIFTNIFTY": "NIFTY",
        "SENSEX": "SENSEX",
    }
    return mapping.get(normalized, normalized)


def _option_chain_empty_payload(symbol: str, underlying: str, error: str) -> dict[str, object]:
    return {
        "symbol": _normalize_live_symbol(symbol),
        "underlying": underlying,
        "option_chain": {"calls": [], "puts": []},
        "call_oi": None,
        "put_oi": None,
        "pcr": None,
        "status": "fallback_unavailable",
        "error": error,
    }


def _fetch_fno_analytics(symbol: str) -> dict[str, object]:
    return fetch_live_option_chain(symbol)

    underlying = _resolve_option_chain_symbol(symbol)
    broker = None
    if broker is None:
        return _option_chain_empty_payload(symbol, underlying, "Option-chain provider unavailable")

    payload: Any = None
    security_id = market_stream_manager.resolve_security_id(underlying)
    exchange_segment = "IDX_B" if underlying == "SENSEX" else "IDX_I"
    expiry_candidates: list[Any] = []
    for candidate_name in ("get_expiry_list", "get_expiry_dates", "expiry_list", "expiry_dates"):
        candidate = getattr(broker, candidate_name, None)
        if not callable(candidate):
            continue
        try:
            expiry_candidates.append(candidate(under_security_id=security_id, under_exchange_segment=exchange_segment))
        except TypeError:
            try:
                expiry_candidates.append(candidate(security_id, exchange_segment))
            except Exception as exc:
                print(f"[fno] expiry lookup failed for {symbol} via {candidate_name}: {exc}", flush=True)
        except Exception as exc:
            print(f"[fno] expiry lookup failed for {symbol} via {candidate_name}: {exc}", flush=True)

    expiry = None
    for candidate in expiry_candidates:
        expiry = _extract_option_chain_expiry(candidate)
        if expiry:
            break

    if not expiry:
        return _option_chain_empty_payload(symbol, underlying, "option chain expiry unavailable")

    candidate_calls: list[tuple[str, dict[str, Any]]] = [
        (
            "option_chain",
            {
                "under_security_id": security_id,
                "under_exchange_segment": exchange_segment,
                "expiry": expiry,
            },
        ),
        (
            "get_option_chain",
            {
                "underlying_security_id": security_id,
                "underlying_type": "INDEX",
                "expiry_date": expiry,
            },
        ),
    ]

    for name, kwargs in candidate_calls:
        func = getattr(broker, name, None)
        if not callable(func):
            continue
        try:
            payload = func(**kwargs)
            if not _payload_is_empty(payload):
                break
        except TypeError:
            try:
                if name == "option_chain":
                    payload = func(security_id, exchange_segment, expiry)
                else:
                    payload = func(security_id, "INDEX", expiry)
                if not _payload_is_empty(payload):
                    break
            except Exception as exc:
                print(f"[fno] {name} failed for {symbol} ({underlying}): {exc}", flush=True)
        except Exception as exc:
            print(f"[fno] {name} failed for {symbol} ({underlying}): {exc}", flush=True)

    if _payload_is_empty(payload):
        return _option_chain_empty_payload(symbol, underlying, "option chain unavailable")

    call_oi, put_oi = _sum_option_chain_oi(payload)
    if call_oi <= 0 and put_oi <= 0:
        return _option_chain_empty_payload(symbol, underlying, "could not parse OI totals")

    pcr = round(put_oi / call_oi, 4) if call_oi > 0 else None
    return {
        "symbol": _normalize_live_symbol(symbol),
        "underlying": underlying,
        "option_chain": payload if isinstance(payload, dict) else {"calls": [], "puts": []},
        "call_oi": round(call_oi, 2),
        "put_oi": round(put_oi, 2),
        "pcr": pcr,
        "status": "live",
    }


def _get_chart_data(symbol: str, interval: str = "1m", period: str = "3d") -> list[dict[str, object]]:
    rows = market_stream_manager.fetch_historical_candles(symbol, interval, period)
    try:
        chart_rows: list[dict[str, object]] = []
        for row in rows:
            try:
                raw_time = row.get("time")
                if hasattr(raw_time, "timestamp"):
                    time_value = _chart_timestamp_to_ist_epoch(raw_time)
                elif isinstance(raw_time, (int, float)):
                    time_value = int(raw_time if raw_time < 1_000_000_000_000 else raw_time / 1000)
                elif isinstance(raw_time, str):
                    parsed = datetime.fromisoformat(raw_time.replace("Z", "+00:00"))
                    time_value = _chart_timestamp_to_ist_epoch(parsed)
                else:
                    time_value = int(datetime.now(tz=UTC).timestamp())

                open_price = float(row["open"])
                high_price = float(row["high"])
                low_price = float(row["low"])
                close_price = float(row["close"])
                volume = float(row.get("volume", 0.0) or 0.0)
            except Exception as exc:
                print(f"[chart-data] row conversion failed for {symbol}: {exc}", flush=True)
                continue

            if any(value != value for value in [open_price, high_price, low_price, close_price]):
                continue

            chart_rows.append(
                {
                    "time": time_value,
                    "open": open_price,
                    "high": high_price,
                    "low": low_price,
                    "close": close_price,
                    "volume": volume,
                }
            )

        return chart_rows
    except Exception as exc:  # pragma: no cover - defensive safety
        print(f"[chart-data] processing failed for {symbol}: {exc}", flush=True)
        return []


async def _news_refresh_loop() -> None:
    interval_seconds = max(60, settings.news_refresh_minutes * 60)
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await news_pipeline.refresh_once()
        except Exception:  # pragma: no cover - background safety
            logger.exception("RSS refresh cycle failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    try:
        await news_pipeline.refresh_once(clear_before_first_batch=settings.clear_news_on_startup)
    except Exception:  # pragma: no cover - startup safety
        logger.exception("Initial RSS refresh failed")
    app.state.engine = engine
    app.state.market_stream = market_stream_manager
    app.state.macro_pipeline = macro_pipeline
    app.state.institutional_archive = institutional_archive

    try:
        await market_stream_manager.start()
        await market_stream_manager.subscribe_symbols(
            [
                "NIFTY50", "SENSEX", "BANKNIFTY", "NIFTYIT", "NIFTYFINANCE",
                "CRUDEOIL", "GOLD", "USDINR", "GIFTNIFTY",
            ],
            mode="quote",
        )
    except Exception:  # pragma: no cover - startup safety
        logger.exception("Yahoo stream startup failed")

    app.state.macro_task = asyncio.create_task(macro_pipeline.run_forever())
    app.state.institutional_task = asyncio.create_task(institutional_archive.run_daily())
    app.state.news_refresh_task = asyncio.create_task(_news_refresh_loop())
    yield
    task = getattr(app.state, "news_refresh_task", None)
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    for task_name in ("macro_task", "institutional_task"):
        task = getattr(app.state, task_name, None)
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
    with suppress(Exception):
        await market_stream_manager.stop()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(orders_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name}


@app.get("/market-data")
async def market_data(_current_user: dict[str, Any] = Depends(get_current_user)):
    return await app.state.engine.market_data()


@app.get("/api/market-summary")
async def api_market_summary(_current_user: dict[str, Any] = Depends(get_current_user)):
    return await run_in_threadpool(_fetch_market_summary)


@app.get("/api/macro-summary")
async def api_macro_summary(_current_user: dict[str, Any] = Depends(get_current_user)):
    snapshot = macro_pipeline.get_snapshot()
    if snapshot:
        return snapshot
    return await run_in_threadpool(macro_pipeline.get_snapshot)


@app.get("/api/live-price/{symbol}")
async def api_live_price(symbol: str, _current_user: dict[str, Any] = Depends(get_current_user)):
    return await run_in_threadpool(_fetch_latest_close_price, symbol)


@app.get("/api/fno-analytics/{symbol}")
async def api_fno_analytics(symbol: str, _current_user: dict[str, Any] = Depends(get_current_user)):
    return await run_in_threadpool(_fetch_fno_analytics, symbol)


@app.get("/news-sentiment")
async def news_sentiment(_current_user: dict[str, Any] = Depends(get_current_user)):
    return await app.state.engine.news_sentiment()


@app.get("/api/news-sentiment")
async def api_news_sentiment(_current_user: dict[str, Any] = Depends(get_current_user)):
    return await app.state.engine.news_sentiment()


@app.get("/api/live-news")
async def api_live_news(_current_user: dict[str, Any] = Depends(get_current_user)):
    return await live_news_service.fetch()


@app.get("/prediction")
async def prediction(_current_user: dict[str, Any] = Depends(get_current_user)):
    return await app.state.engine.prediction()


@app.get("/api/chart-data/{ticker}")
async def get_chart_data(ticker: str, interval: str = "1m", period: str = "3d", _current_user: dict[str, Any] = Depends(get_current_user)):
    return await run_in_threadpool(_get_chart_data, ticker, interval, period)


@app.get("/dashboard")
async def dashboard(_current_user: dict[str, Any] = Depends(get_current_user)) -> DashboardSnapshot:
    return await app.state.engine.dashboard()


@app.websocket("/live-stream")
async def live_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            snapshot = await app.state.engine.dashboard()
            await websocket.send_json(snapshot.model_dump(mode="json"))
            await asyncio.sleep(settings.update_interval_seconds)
    except WebSocketDisconnect:
        return


@app.websocket("/ws/market-stream")
async def market_stream(websocket: WebSocket):
    await websocket.accept()
    queue_ = await market_stream_manager.register_client()
    current_mode = "quote"
    active_symbols = {
        "NIFTY50", "SENSEX", "BANKNIFTY", "NIFTYIT", "NIFTYFINANCE",
        "CRUDEOIL", "GOLD", "USDINR", "GIFTNIFTY",
    }
    try:
        await market_stream_manager.subscribe_symbols(active_symbols, current_mode)
    except Exception:
        logger.exception("Unable to seed market stream subscription")

    try:
        for symbol in ("NIFTY50", "BANKNIFTY"):
            try:
                await websocket.send_json(_seed_market_stream_payload(symbol))
                seed_payload = _seed_market_stream_payload(symbol)
                await websocket.send_json(seed_payload)
                if symbol == "NIFTY50":
                    await websocket.send_json({
                        "type": "prediction_update",
                        "data": generate_live_prediction(seed_payload),
                    })
            except (WebSocketDisconnect, RuntimeError):
                await market_stream_manager.unregister_client(queue_)
                return
    except Exception:
        logger.exception("Unable to send initial websocket seed payload")

    async def command_loop() -> None:
        nonlocal current_mode
        try:
            while True:
                raw = await websocket.receive_text()
                try:
                    message = json.loads(raw)
                except Exception:
                    continue
                action = str(message.get("action", "")).lower()
                if action not in {"subscribe", "watch", "set_symbol", "subscribe_many", "watchlist"}:
                    continue
                mode = str(message.get("mode") or current_mode).strip().lower() or "quote"
                requested_symbols = message.get("symbols")
                if isinstance(requested_symbols, list) and requested_symbols:
                    active_symbols.clear()
                    for item in requested_symbols:
                        symbol = str(item).strip().upper()
                        if symbol:
                            active_symbols.add(symbol)
                else:
                    symbol = str(message.get("symbol") or message.get("ticker") or "NIFTY50").strip().upper()
                    if symbol:
                        active_symbols.add(symbol)
                current_mode = mode
                try:
                    await market_stream_manager.subscribe_symbols(active_symbols, current_mode)
                except Exception:
                    logger.exception("Unable to update market stream subscription")
        except WebSocketDisconnect:
            return

    command_task = asyncio.create_task(command_loop())
    try:
        while True:
            packet = await queue_.get()
            try:
                await websocket.send_json(packet)
                prediction_packet: dict[str, Any] | None = None
                if str(packet.get("type", "")).lower() == "market_snapshot":
                    assets = packet.get("assets")
                    if isinstance(assets, list):
                        prediction_packet = next(
                            (item for item in assets if isinstance(item, dict) and str(item.get("symbol", "")).upper() == "NIFTY50"),
                            None,
                        )
                elif str(packet.get("symbol", "")).upper() == "NIFTY50":
                    prediction_packet = packet

                if prediction_packet is not None:
                    await websocket.send_json({
                        "type": "prediction_update",
                        "data": generate_live_prediction(prediction_packet),
                    })

                if str(packet.get("type", "")).lower() == "market_snapshot":
                    fno_payload = await run_in_threadpool(fetch_live_option_chain, "NIFTY50")
                    await websocket.send_json({
                        "type": "fno_update",
                        "data": fno_payload,
                    })
            except (WebSocketDisconnect, RuntimeError):
                break
    finally:
        command_task.cancel()
        with suppress(asyncio.CancelledError):
            await command_task
        await market_stream_manager.unregister_client(queue_)