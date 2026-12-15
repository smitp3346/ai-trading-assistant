from __future__ import annotations

import asyncio
import contextlib
import logging
from datetime import UTC, datetime
from typing import Any, Iterable

import pytz
import yfinance as yf

logger = logging.getLogger(__name__)
_IST = pytz.timezone("Asia/Kolkata")
_PREOPEN_SYMBOLS = {"NIFTY50", "BANKNIFTY", "SENSEX"}


class _TvNoLoginWarningFilter(logging.Filter):
    """Suppress tvDatafeed's repetitive guest-mode informational warning."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage().lower()
        return "you are using nologin method" not in message


_tv_logger = logging.getLogger("tvDatafeed.main")
_tv_logger.addFilter(_TvNoLoginWarningFilter())


def _create_tv_datafeed() -> Any | None:
    """Create one silent TradingView guest client for the whole process."""
    try:
        from tvDatafeed import TvDatafeed

        return TvDatafeed()
    except Exception as exc:
        logger.warning("TradingView client initialization failed; Yahoo fallback will be used: %s", exc)
        return None


# Do not instantiate TvDatafeed inside the 30-second polling loop.
TV_DATAFEED = _create_tv_datafeed()

CORE_SYMBOLS = (
    "NIFTY50",
    "SENSEX",
    "BANKNIFTY",
    "NIFTYIT",
    "NIFTYFINANCE",
    "CRUDEOIL",
    "GOLD",
    "USDINR",
    "GIFTNIFTY",
)

DISPLAY_SYMBOLS: dict[str, str] = {
    "NIFTY50": "NIFTY 50",
    "NIFTY": "NIFTY 50",
    "BANKNIFTY": "BANK NIFTY",
    "BANK_NIFTY": "BANK NIFTY",
    "NIFTYMIDCAP": "NIFTY MIDCAP",
    "GIFTNIFTY": "GIFT NIFTY",
    "SENSEX": "SENSEX",
    "NIFTYIT": "NIFTY IT",
    "NIFTYFINANCE": "NIFTY FINANCE",
    "CRUDEOIL": "CRUDE OIL",
    "GOLD": "GOLD",
    "USDINR": "USD/INR",
}

YFINANCE_CANDIDATES: dict[str, tuple[str, ...]] = {
    "NIFTY50": ("^NSEI",),
    "NIFTY": ("^NSEI",),
    "BANKNIFTY": ("^NSEBANK",),
    "BANK_NIFTY": ("^NSEBANK",),
    "SENSEX": ("^BSESN",),
    "NIFTYMIDCAP": ("^NSEMDCP50", "^CNXMIDCAP", "^NSEMIDCAP50"),
    # GIFT Nifty has no valid Yahoo ticker. It is TradingView-only.
    "NIFTYIT": ("^CNXIT",),
    "NIFTYFINANCE": ("NIFTY_FIN_SERVICE.NS",),
    "CRUDEOIL": ("BZ=F",),
    "GOLD": ("GC=F",),
    "USDINR": ("INR=X",),
}

DEFAULT_SECURITY_IDS: dict[str, str] = {
    "NIFTY50": "13",
    "NIFTY": "13",
    "BANKNIFTY": "25",
    "BANK_NIFTY": "25",
    "SENSEX": "51",
    "NIFTYMIDCAP": "NIFTYMIDCAP",
    "GIFTNIFTY": "GIFTNIFTY",
    "NIFTYIT": "NIFTYIT",
    "NIFTYFINANCE": "NIFTYFINANCE",
    "CRUDEOIL": "CRUDEOIL",
    "GOLD": "GOLD",
    "USDINR": "USDINR",
}


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


def _clean_symbol(value: str) -> str:
    return value.strip().upper().replace(" ", "").replace("-", "_")


def _canonical_symbol(value: str) -> str:
    normalized = _clean_symbol(value)
    mapping = {
        "NIFTY": "NIFTY50",
        "NIFTY50": "NIFTY50",
        "NIFTY_50": "NIFTY50",
        "NIFTY50_INDEX": "NIFTY50",
        "BANKNIFTY": "BANKNIFTY",
        "BANK_NIFTY": "BANKNIFTY",
        "SENSEX": "SENSEX",
        "NIFTYIT": "NIFTYIT",
        "NIFTY_IT": "NIFTYIT",
        "NIFTYFINANCE": "NIFTYFINANCE",
        "NIFTY_FINANCE": "NIFTYFINANCE",
        "CRUDEOIL": "CRUDEOIL",
        "CRUDE_OIL": "CRUDEOIL",
        "GOLD": "GOLD",
        "USDINR": "USDINR",
        "USD_INR": "USDINR",
        "NIFTYMIDCAP": "NIFTYMIDCAP",
        "GIFTNIFTY": "GIFTNIFTY",
        "NSEIX:GIFTNIFTY": "GIFTNIFTY",
        "NSEIX_GIFTNIFTY": "GIFTNIFTY",
        "NIFTY1!": "GIFTNIFTY",
    }
    return mapping.get(normalized, normalized)


def _display_symbol(value: str) -> str:
    canonical = _canonical_symbol(value)
    return DISPLAY_SYMBOLS.get(canonical, canonical.replace("_", " "))


def _numeric(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(",", "").strip())
        except ValueError:
            return None
    if isinstance(value, dict):
        for key in ("lastPrice", "ltp", "close", "price", "currentPrice", "value"):
            if key in value:
                extracted = _numeric(value[key])
                if extracted is not None:
                    return extracted
        for nested in value.values():
            extracted = _numeric(nested)
            if extracted is not None:
                return extracted
    if isinstance(value, (list, tuple)):
        for item in value:
            extracted = _numeric(item)
            if extracted is not None:
                return extracted
    return None


def _payload_field(payload: Any, *keys: str) -> Any:
    if isinstance(payload, dict):
        for key in keys:
            if key in payload:
                return payload[key]
        for value in payload.values():
            if isinstance(value, (dict, list, tuple)):
                found = _payload_field(value, *keys)
                if found is not None:
                    return found
    elif isinstance(payload, (list, tuple)):
        for item in payload:
            found = _payload_field(item, *keys)
            if found is not None:
                return found
    return None


def _payload_is_empty(payload: Any) -> bool:
    if payload in (None, "", {}, []):
        return True
    if isinstance(payload, dict):
        return not any(value not in (None, "", {}, []) for value in payload.values())
    if isinstance(payload, (list, tuple)):
        return len(payload) == 0
    return False


def _safe_timestamp(raw: Any) -> str:
    try:
        timestamp = raw
        if getattr(timestamp, "tzinfo", None) is None:
            if hasattr(timestamp, "tz_localize"):
                timestamp = timestamp.tz_localize(_IST)
            elif isinstance(timestamp, datetime):
                timestamp = _IST.localize(timestamp)
        else:
            if hasattr(timestamp, "tz_convert"):
                timestamp = timestamp.tz_convert(_IST)
            elif isinstance(timestamp, datetime):
                timestamp = timestamp.astimezone(_IST)
        if hasattr(timestamp, "isoformat"):
            return timestamp.isoformat()
    except Exception as exc:
        logger.debug("Unable to normalize timestamp %r to IST: %s", raw, exc)
    return _utcnow().isoformat()


def _normalize_history_frame(history: Any) -> Any:
    if history is None:
        return None
    try:
        if hasattr(history, "columns"):
            history.columns = [c[0] if isinstance(c, tuple) else c for c in history.columns]
    except Exception:
        pass
    return history


class YahooStreamManager:
    def __init__(self) -> None:
        self._client_queues: set[asyncio.Queue[dict[str, Any]]] = set()
        self._desired_symbols: dict[str, str] = {}
        self._latest_packets: dict[str, dict[str, Any]] = {}
        self._started = False
        self._stop_event: asyncio.Event | None = None
        self._refresh_lock: asyncio.Lock | None = None
        self._poll_task: asyncio.Task[None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._tv_warning_emitted = False
        self._yahoo_warning_symbols: set[str] = set()
        self._previous_close_cache: dict[str, tuple[str, float]] = {}
        self._previous_close_warning_symbols: set[str] = set()

    @property
    def is_ready(self) -> bool:
        return True

    def resolve_security_id(self, symbol: str) -> str:
        canonical = _canonical_symbol(symbol)
        return DEFAULT_SECURITY_IDS.get(canonical, canonical)

    def _yfinance_candidates(self, symbol: str) -> tuple[str, ...]:
        canonical = _canonical_symbol(symbol)
        if canonical in YFINANCE_CANDIDATES:
            return YFINANCE_CANDIDATES[canonical]
        return (canonical,)

    def _get_previous_close_sync(self, canonical: str, ticker: Any, history: Any) -> float | None:
        """Resolve Yahoo's explicit previous close without using today's LTP."""
        today = datetime.now(tz=_IST).date().isoformat()
        cached = self._previous_close_cache.get(canonical)
        if cached and cached[0] == today:
            return cached[1]

        previous_close: float | None = None
        try:
            info = ticker.info
            if isinstance(info, dict):
                previous_close = _numeric(info.get("regularMarketPreviousClose"))
        except Exception as exc:
            logger.warning("Yahoo regularMarketPreviousClose lookup failed for %s: %s", canonical, exc)

        if previous_close is None:
            try:
                fast_info = ticker.fast_info
                for key in ("previousClose", "previous_close"):
                    previous_close = _numeric(fast_info.get(key)) if hasattr(fast_info, "get") else None
                    if previous_close is not None:
                        break
            except Exception as exc:
                logger.warning("Yahoo fast_info previous close lookup failed for %s: %s", canonical, exc)

        # This is only a final historical fallback. It deliberately never uses
        # the current intraday close as the previous-day baseline.
        if previous_close is None:
            try:
                daily = ticker.history(period="5d", interval="1d", auto_adjust=False)
                daily = _normalize_history_frame(daily)
                if daily is not None and not daily.empty:
                    closes = daily["Close"].dropna()
                    if len(closes) >= 2:
                        previous_close = _numeric(closes.iloc[-2])
            except Exception as exc:
                logger.warning("Yahoo daily previous close fallback failed for %s: %s", canonical, exc)

        if previous_close is not None and previous_close > 0.0:
            self._previous_close_cache[canonical] = (today, previous_close)
            return previous_close

        if canonical not in self._previous_close_warning_symbols:
            logger.warning(
                "Yahoo field regularMarketPreviousClose missing for %s; available packet cannot seed a pre-open settlement",
                canonical,
            )
            self._previous_close_warning_symbols.add(canonical)
        return None

    def _build_snapshot_sync(self, symbol: str, mode: str = "quote") -> dict[str, Any]:
        canonical = _canonical_symbol(symbol)
        if canonical == "GIFTNIFTY":
            gift_packet = self._build_gift_snapshot_sync()
            return gift_packet or self._unavailable_gift_snapshot("TradingView returned no usable NSEIX:NIFTY1! data")
        candidates = self._yfinance_candidates(canonical)
        last_error: Exception | None = None

        for ticker_symbol in candidates:
            try:
                ticker = yf.Ticker(ticker_symbol)
                history = ticker.history(period="1d", interval="1m", auto_adjust=False)
                history = _normalize_history_frame(history)
                if history is None or getattr(history, "empty", True):
                    history = ticker.history(period="5d", interval="1d", auto_adjust=False)
                    history = _normalize_history_frame(history)
                if history is None or getattr(history, "empty", True):
                    continue

                row = history.iloc[-1]
                close_price = _numeric(row.get("Close") or row.get("close"))
                open_price = _numeric(row.get("Open") or row.get("open"))
                high_price = _numeric(row.get("High") or row.get("high"))
                low_price = _numeric(row.get("Low") or row.get("low"))
                volume = _numeric(row.get("Volume") or row.get("volume")) or 0.0

                if close_price is None:
                    continue
                if open_price in (None, 0):
                    open_price = close_price
                if low_price is None:
                    low_price = min(open_price, close_price)
                if high_price is None:
                    high_price = max(open_price, close_price)

                previous_close = self._get_previous_close_sync(canonical, ticker, history)
                now_ist = datetime.now(tz=_IST)
                pre_open = (
                    canonical in _PREOPEN_SYMBOLS
                    and (now_ist.hour * 60 + now_ist.minute) < (9 * 60 + 15)
                    and previous_close is not None
                )
                if pre_open:
                    # Yahoo often exposes a stale/current intraday row before
                    # the cash market opens. Show the settlement explicitly.
                    close_price = previous_close
                    open_price = previous_close
                    high_price = previous_close
                    low_price = previous_close

                percentage_change = 0.0
                if open_price not in (None, 0):
                    percentage_change = round(((close_price - float(open_price)) / float(open_price)) * 100.0, 4)

                timestamp = _safe_timestamp(history.index[-1])
                packet = {
                    "symbol": canonical,
                    "displaySymbol": _display_symbol(canonical),
                    "ticker": ticker_symbol,
                    "ltp": round(float(close_price), 2),
                    "price": round(float(close_price), 2),
                    "close": round(float(close_price), 2),
                    "regularMarketPreviousClose": round(float(previous_close), 2) if previous_close is not None else None,
                    "previousClose": round(float(previous_close), 2) if previous_close is not None else None,
                    "open": round(float(open_price), 2),
                    "high": round(float(high_price), 2),
                    "low": round(float(low_price), 2),
                    "volume": float(volume),
                    "change": 0.0 if pre_open else round(float(close_price) - float(open_price), 2),
                    "percentageChange": 0.0 if pre_open else percentage_change,
                    "timestamp": timestamp,
                    "type": "ticker",
                    "status": (
                        "PRE-OPEN" if pre_open else
                        "live" if str(mode).lower() != "full" else "quote"
                    ),
                    "source": "yfinance",
                }
                return packet
            except Exception as exc:
                last_error = exc
                logger.debug("Yahoo snapshot failed for %s via %s: %s", canonical, ticker_symbol, exc)

        fallback_error = str(last_error) if last_error else "no yfinance data available"
        previous_packet = self._latest_packets.get(canonical)
        if previous_packet and previous_packet.get("close") is not None:
            stale_packet = dict(previous_packet)
            stale_packet["status"] = "stale"
            stale_packet["error"] = fallback_error
            stale_packet["timestamp"] = _utcnow().isoformat()
            return stale_packet

        if canonical in {"CRUDEOIL", "GOLD"} and canonical not in self._yahoo_warning_symbols:
            logger.warning("Yahoo data unavailable for %s; using safe unavailable values", canonical)
            self._yahoo_warning_symbols.add(canonical)
        return {
            "symbol": canonical,
            "displaySymbol": _display_symbol(canonical),
            "ticker": candidates[0] if candidates else canonical,
            "ltp": None,
            "price": None,
            "close": None,
            "open": None,
            "high": None,
            "low": None,
            "volume": 0.0,
            "change": None,
            "percentageChange": None,
            "timestamp": _utcnow().isoformat(),
            "type": "ticker",
            "status": "unavailable",
            "source": "yfinance",
            "error": fallback_error,
        }

    def _unavailable_gift_snapshot(self, error: str) -> dict[str, Any]:
        """Return an explicit unavailable packet instead of a fake NIFTY price."""
        return {
            "symbol": "GIFTNIFTY",
            "displaySymbol": _display_symbol("GIFTNIFTY"),
            "ticker": "NSEIX:NIFTY1!",
            "ltp": None,
            "price": None,
            "close": None,
            "open": None,
            "high": None,
            "low": None,
            "volume": 0.0,
            "change": None,
            "percentageChange": None,
            "timestamp": _utcnow().isoformat(),
            "type": "ticker",
            "status": "unavailable",
            "source": "tradingview",
            "gift_nifty_source": "unavailable",
            "error": error,
        }

    def _build_gift_domestic_fallback(self, error: str) -> dict[str, Any]:
        """Use ^NSEI only as an explicitly labeled last-resort proxy."""
        nifty_packet = self._build_snapshot_sync("NIFTY50", mode="quote")
        ltp = _numeric(nifty_packet.get("ltp"))
        if ltp is None or ltp <= 0.0:
            return self._unavailable_gift_snapshot(error)

        fallback = dict(nifty_packet)
        fallback.update(
            {
                "symbol": "GIFTNIFTY",
                "displaySymbol": _display_symbol("GIFTNIFTY"),
                "ticker": "^NSEI",
                "status": "domestic_fallback",
                "source": "yfinance_nifty_proxy",
                "gift_nifty_source": "domestic_nifty_fallback",
                "error": error,
            }
        )
        return fallback

    def _build_gift_snapshot_sync(self) -> dict[str, Any] | None:
        """Fetch the genuine GIFT Nifty continuous contract from TradingView."""
        try:
            from tvDatafeed import Interval

            if TV_DATAFEED is None:
                raise RuntimeError("TradingView client is unavailable")

            # This is the actual NSE IX continuous GIFT Nifty contract.
            frame = TV_DATAFEED.get_hist(
                symbol="NIFTY1!",
                exchange="NSEIX",
                interval=Interval.in_1_minute,
                n_bars=2,
            )
            if frame is None or frame.empty:
                raise RuntimeError("TradingView returned no data for NIFTY on NSE")
            row = frame.iloc[-1]
            close_price = _numeric(row.get("close"))
            if close_price is None:
                raise RuntimeError("TradingView NIFTY response has no close field")
            open_price = _numeric(row.get("open")) or close_price
            high_price = _numeric(row.get("high")) or max(open_price, close_price)
            low_price = _numeric(row.get("low")) or min(open_price, close_price)
            change = ((close_price - open_price) / open_price * 100.0) if open_price else 0.0
            return {
                "symbol": "GIFTNIFTY",
                "displaySymbol": _display_symbol("GIFTNIFTY"),
                "ticker": "NSEIX:NIFTY1!",
                "ltp": round(close_price, 2), "price": round(close_price, 2), "close": round(close_price, 2),
                "open": round(open_price, 2), "high": round(high_price, 2), "low": round(low_price, 2),
                "volume": _numeric(row.get("volume")) or 0.0,
                "change": round(close_price - open_price, 2), "percentageChange": round(change, 4),
                "timestamp": _safe_timestamp(frame.index[-1]), "type": "ticker", "status": "live", "source": "tvdatafeed",
                "gift_nifty_source": "NSEIX:NIFTY1!",
            }
        except Exception as exc:
            if not self._tv_warning_emitted:
                logger.warning(
                    "TV Datafeed unavailable for NSEIX:NIFTY1!; using explicitly labeled ^NSEI fallback: %s",
                    exc,
                )
                self._tv_warning_emitted = True
            return self._build_gift_domestic_fallback(str(exc))

    def fetch_snapshot_sync(self, symbol: str, mode: str = "quote") -> dict[str, Any]:
        packet = self._build_snapshot_sync(symbol, mode=mode)
        canonical = _canonical_symbol(symbol)
        self._latest_packets[canonical] = packet
        return packet

    async def start(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
        if self._started:
            return
        self._started = True
        self._loop = loop or asyncio.get_running_loop()
        self._stop_event = asyncio.Event()
        self._refresh_lock = asyncio.Lock()
        self._poll_task = asyncio.create_task(self._poll_loop(), name="yahoo-market-poller")

    async def stop(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()
        if self._poll_task is not None:
            self._poll_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._poll_task
        self._started = False

    async def register_client(self) -> asyncio.Queue[dict[str, Any]]:
        queue_: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=512)
        self._client_queues.add(queue_)
        return queue_

    async def unregister_client(self, queue_: asyncio.Queue[dict[str, Any]]) -> None:
        self._client_queues.discard(queue_)
        while not queue_.empty():
            try:
                queue_.get_nowait()
            except Exception:
                break

    async def publish(self, packet: dict[str, Any]) -> None:
        if not packet:
            return
        symbol = _canonical_symbol(str(packet.get("symbol") or packet.get("ticker") or ""))
        if symbol:
            self._latest_packets[symbol] = packet
        for queue_ in list(self._client_queues):
            try:
                queue_.put_nowait(packet)
            except asyncio.QueueFull:
                try:
                    queue_.get_nowait()
                    queue_.put_nowait(packet)
                except Exception:
                    continue
            except Exception:
                continue

    def publish_threadsafe(self, packet: dict[str, Any]) -> None:
        if not packet:
            return
        if self._loop is None or not self._loop.is_running():
            symbol = _canonical_symbol(str(packet.get("symbol") or packet.get("ticker") or ""))
            if symbol:
                self._latest_packets[symbol] = packet
            return
        asyncio.run_coroutine_threadsafe(self.publish(packet), self._loop)

    async def subscribe_symbols(self, symbols: Iterable[str], mode: str = "quote") -> list[dict[str, Any]]:
        canonical_symbols = [_canonical_symbol(symbol) for symbol in symbols if str(symbol).strip()]
        if not canonical_symbols:
            canonical_symbols = list(CORE_SYMBOLS)
        self._desired_symbols = {symbol: mode for symbol in canonical_symbols}
        return await self.refresh_once(canonical_symbols, publish=True, mode=mode)

    async def set_symbol(self, symbol: str, mode: str = "quote") -> list[dict[str, Any]]:
        return await self.subscribe_symbols([symbol], mode=mode)

    async def refresh_once(
        self,
        symbols: Iterable[str] | None = None,
        *,
        publish: bool = True,
        mode: str = "quote",
    ) -> list[dict[str, Any]]:
        if self._refresh_lock is None:
            self._refresh_lock = asyncio.Lock()
        async with self._refresh_lock:
            targets = [_canonical_symbol(symbol) for symbol in (symbols or self._desired_symbols.keys() or CORE_SYMBOLS)]
            unique_targets = list(dict.fromkeys(targets))
            if not unique_targets:
                return []

            tasks = [
                asyncio.to_thread(self._build_snapshot_sync, symbol, self._desired_symbols.get(symbol, mode))
                for symbol in unique_targets
            ]
            packets = await asyncio.gather(*tasks, return_exceptions=True)
            results: list[dict[str, Any]] = []
            for symbol, packet in zip(unique_targets, packets):
                if isinstance(packet, Exception):
                    logger.debug("Yahoo refresh failed for %s: %s", symbol, packet)
                    continue
                if not isinstance(packet, dict):
                    continue
                results.append(packet)
                self._latest_packets[symbol] = packet
                if publish:
                    await self.publish(packet)
            if publish and results:
                await self.publish({
                    "type": "market_snapshot",
                    "timestamp": _utcnow().isoformat(),
                    "source": "yfinance",
                    "assets": results,
                })
            return results

    async def _poll_loop(self) -> None:
        assert self._stop_event is not None
        while not self._stop_event.is_set():
            try:
                if self._desired_symbols:
                    await self.refresh_once(publish=True)
            except Exception as exc:
                logger.warning("Yahoo polling cycle failed; keeping the last known values: %s", exc)
            await asyncio.sleep(30)

    def get_latest_packet(self, symbol: str) -> dict[str, Any] | None:
        canonical = _canonical_symbol(symbol)
        packet = self._latest_packets.get(canonical)
        if packet is not None:
            return packet
        if canonical == "NIFTY50":
            return self._latest_packets.get("NIFTY")
        return None

    def get_market_summary(self, symbols: Iterable[str]) -> list[dict[str, Any]]:
        summary: list[dict[str, Any]] = []
        for symbol in symbols:
            canonical = _canonical_symbol(symbol)
            packet = self.get_latest_packet(canonical)
            if packet is None:
                packet = self.fetch_snapshot_sync(canonical)
            if packet is None:
                packet = {
                    "symbol": canonical,
                    "displaySymbol": _display_symbol(canonical),
                    "ticker": canonical,
                    "ltp": None,
                    "price": None,
                    "close": None,
                    "open": None,
                    "high": None,
                    "low": None,
                    "volume": 0.0,
                    "change": None,
                    "percentageChange": None,
                    "timestamp": None,
                    "type": "ticker",
                    "status": "loading",
                    "source": "yfinance",
                }
            summary.append(packet)
        return summary

    def fetch_historical_candles(self, symbol: str, interval: str = "1m", period: str = "3d") -> list[dict[str, Any]]:
        canonical = _canonical_symbol(symbol)
        candidates = self._yfinance_candidates(canonical)
        last_error: Exception | None = None

        for ticker_symbol in candidates:
            try:
                history = yf.Ticker(ticker_symbol).history(period=period, interval=interval, auto_adjust=False)
                history = _normalize_history_frame(history)
                if history is None or getattr(history, "empty", True):
                    continue

                rows: list[dict[str, Any]] = []
                for index, row in history.iterrows():
                    open_price = _numeric(row.get("Open") or row.get("open"))
                    high_price = _numeric(row.get("High") or row.get("high"))
                    low_price = _numeric(row.get("Low") or row.get("low"))
                    close_price = _numeric(row.get("Close") or row.get("close"))
                    volume = _numeric(row.get("Volume") or row.get("volume")) or 0.0
                    if None in (open_price, high_price, low_price, close_price):
                        continue
                    rows.append(
                        {
                            "time": index,
                            "open": float(open_price),
                            "high": float(high_price),
                            "low": float(low_price),
                            "close": float(close_price),
                            "volume": float(volume),
                        }
                    )
                if rows:
                    return rows
            except Exception as exc:
                last_error = exc
                logger.debug("Yahoo historical fetch failed for %s via %s: %s", canonical, ticker_symbol, exc)

        if last_error is not None:
            logger.debug("Yahoo historical fetch exhausted for %s: %s", canonical, last_error)
        return []


market_stream_manager = YahooStreamManager()
yahoo_stream_manager = market_stream_manager

__all__ = [
    "CORE_SYMBOLS",
    "DEFAULT_SECURITY_IDS",
    "YahooStreamManager",
    "market_stream_manager",
    "yahoo_stream_manager",
    "_clean_symbol",
    "_numeric",
    "_payload_field",
    "_payload_is_empty",
]