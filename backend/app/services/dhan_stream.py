# from __future__ import annotations

# import asyncio
# import inspect
# import json
# import logging
# import os
# import queue
# import threading
# import time
# import traceback
# from dataclasses import dataclass, field
# from datetime import UTC, datetime, timedelta
# from typing import Any, Iterable

# import yfinance as yf

# try:  # pragma: no cover - optional dependency
#     from dhanhq import DhanContext, DhanLogin, FullDepth, OrderUpdate, dhanhq, marketfeed
# except Exception:  # pragma: no cover - local development fallback
#     DhanContext = None  # type: ignore[assignment]
#     DhanLogin = None  # type: ignore[assignment]
#     FullDepth = None  # type: ignore[assignment]
#     marketfeed = None  # type: ignore[assignment]

#     class _FallbackFeed:
#         NSE = "NSE"
#         BSE = "BSE"
#         Ticker = "Ticker"
#         Quote = "Quote"
#         Full = "Full"

#         def __init__(self, *_args: Any, **_kwargs: Any) -> None:
#             raise RuntimeError("dhanhq is not installed")

#     MarketFeed = _FallbackFeed  # type: ignore[assignment]
#     OrderUpdate = None  # type: ignore[assignment]
#     dhanhq = None  # type: ignore[assignment]

# logger = logging.getLogger(__name__)


# def _utcnow() -> datetime:
#     return datetime.now(tz=UTC)


# def _clean_symbol(value: str) -> str:
#     return value.strip().upper().replace(" ", "").replace("-", "_")


# def _numeric(value: Any) -> float | None:
#     if value is None or isinstance(value, bool):
#         return None
#     if isinstance(value, (int, float)):
#         return float(value)
#     if isinstance(value, str):
#         try:
#             return float(value.replace(",", "").strip())
#         except ValueError:
#             return None
#     if isinstance(value, dict):
#         for key in ("lastPrice", "ltp", "close", "price", "currentPrice", "value"):
#             if key in value:
#                 extracted = _numeric(value[key])
#                 if extracted is not None:
#                     return extracted
#         for nested in value.values():
#             extracted = _numeric(nested)
#             if extracted is not None:
#                 return extracted
#     if isinstance(value, (list, tuple)):
#         for item in value:
#             extracted = _numeric(item)
#             if extracted is not None:
#                 return extracted
#     return None


# def _first_text(values: Iterable[Any]) -> str | None:
#     for value in values:
#         if isinstance(value, str) and value.strip():
#             return value.strip()
#         if isinstance(value, dict):
#             nested = _first_text(value.values())
#             if nested:
#                 return nested
#         if isinstance(value, (list, tuple)):
#             nested = _first_text(value)
#             if nested:
#                 return nested
#     return None


# def _payload_field(payload: Any, *keys: str) -> Any:
#     if isinstance(payload, dict):
#         for key in keys:
#             if key in payload:
#                 return payload[key]
#         for value in payload.values():
#             if isinstance(value, (dict, list, tuple)):
#                 found = _payload_field(value, *keys)
#                 if found is not None:
#                     return found
#     elif isinstance(payload, (list, tuple)):
#         for item in payload:
#             found = _payload_field(item, *keys)
#             if found is not None:
#                 return found
#     return None


# def _payload_is_empty(payload: Any) -> bool:
#     if payload in (None, "", {}, []):
#         return True
#     if isinstance(payload, dict):
#         return not any(value not in (None, "", {}, []) for value in payload.values())
#     if isinstance(payload, (list, tuple)):
#         return len(payload) == 0
#     return False


# def _safe_timestamp(raw: Any) -> str:
#     if isinstance(raw, datetime):
#         return raw.astimezone(UTC).isoformat()
#     if hasattr(raw, "isoformat"):
#         try:
#             return raw.isoformat()
#         except Exception:
#             pass
#     return _utcnow().isoformat()


# def _callable_signature_names(callable_obj: Any) -> list[str]:
#     try:
#         signature = inspect.signature(callable_obj)
#     except (TypeError, ValueError):
#         return []
#     names: list[str] = []
#     for parameter in signature.parameters.values():
#         if parameter.name not in {"self", "cls"}:
#             names.append(parameter.name)
#     return names


# def _callable_accepts_positional_count(callable_obj: Any, expected: int) -> bool:
#     try:
#         signature = inspect.signature(callable_obj)
#     except (TypeError, ValueError):
#         return False
#     positional: list[inspect.Parameter] = []
#     for parameter in signature.parameters.values():
#         if parameter.name in {"self", "cls"}:
#             continue
#         if parameter.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD):
#             positional.append(parameter)
#     required = [parameter for parameter in positional if parameter.default is inspect._empty]
#     return len(required) <= expected <= len(positional)


# DEFAULT_SECURITY_IDS: dict[str, str] = {
#     "NIFTY50": "13",
#     "NIFTY": "13",
#     "BANKNIFTY": "25",
#     "BANK_NIFTY": "25",
#     "SENSEX": "51",
#     "NIFTYMIDCAP": "YOUR_DHAN_SECURITY_ID_NIFTYMIDCAP",
#     "GIFTNIFTY": "YOUR_DHAN_SECURITY_ID_GIFTNIFTY",
# }

# DEFAULT_SEGMENTS: dict[str, str] = {
#     "NIFTY50": "NSE",
#     "NIFTY": "NSE",
#     "BANKNIFTY": "NSE",
#     "BANK_NIFTY": "NSE",
#     "NIFTYMIDCAP": "NSE",
#     "GIFTNIFTY": "NSE",
#     "SENSEX": "BSE",
# }

# HISTORICAL_CONTEXT: dict[str, tuple[str, str, str]] = {
#     "NIFTY50": ("13", "IDX_I", "INDEX"),
#     "NIFTY": ("13", "IDX_I", "INDEX"),
#     "BANKNIFTY": ("25", "IDX_I", "INDEX"),
#     "BANK_NIFTY": ("25", "IDX_I", "INDEX"),
#     "SENSEX": ("51", "BSE_IDX", "INDEX"),
# }

# DEFAULT_MODES: dict[str, str] = {
#     "ltp": "Ticker",
#     "ticker": "Ticker",
#     "quote": "Quote",
#     "full": "Full",
#     "depth": "Full",
#     "oi": "Quote",
# }


# @dataclass(slots=True)
# class StreamInstrument:
#     symbol: str
#     exchange_segment: str
#     security_id: str
#     subscription_type: str = "Ticker"


# @dataclass(slots=True)
# class LivePacket:
#     symbol: str
#     ticker: str
#     mode: str
#     timestamp: str
#     close: float | None = None
#     open: float | None = None
#     high: float | None = None
#     low: float | None = None
#     volume: float | None = None
#     open_interest: float | None = None
#     depth: dict[str, Any] | None = None
#     source: str = "dhan"
#     raw: Any = field(default=None, repr=False)

#     def as_dict(self) -> dict[str, Any]:
#         return {
#             "symbol": self.symbol,
#             "ticker": self.ticker,
#             "mode": self.mode,
#             "timestamp": self.timestamp,
#             "close": self.close,
#             "open": self.open,
#             "high": self.high,
#             "low": self.low,
#             "volume": self.volume,
#             "open_interest": self.open_interest,
#             "depth": self.depth,
#             "source": self.source,
#         }


# class DhanStreamManager:
#     def __init__(self) -> None:
#         self.client_id = (os.getenv("DHAN_CLIENT_ID") or "").strip()
#         self.access_token = (os.getenv("DHAN_ACCESS_TOKEN") or "").strip()
#         self.enable_order_stream = os.getenv("ENABLE_DHAN_ORDER_STREAM", "false").lower() in {"1", "true", "yes", "on"}
#         self._loop: asyncio.AbstractEventLoop | None = None
#         self._client_queues: set[asyncio.Queue[dict[str, Any]]] = set()
#         self._desired_symbols: dict[str, str] = {}
#         self._instrument_cache: dict[str, StreamInstrument] = {}
#         self._market_thread: threading.Thread | None = None
#         self._order_thread: threading.Thread | None = None
#         self._gift_thread: threading.Thread | None = None
#         self._stop_event = threading.Event()
#         self._restart_event = threading.Event()
#         self._started = False
#         self._market_feed = None
#         self._order_feed = None
#         self._broker = None
#         self._discovered_security_ids: dict[str, str] = {}
#         self._discovery_attempted = False
#         self._latest_packets: dict[str, dict[str, Any]] = {}
#         self._symbol_by_security_id: dict[str, str] = {}

#     @property
#     def is_ready(self) -> bool:
#         return bool(
#             self.client_id
#             and self.access_token
#         )

#     def _get_broker(self):
#         if self._broker is not None:
#             return self._broker
#         if dhanhq is None or DhanContext is None:
#             return None
#         try:
#             context = self._build_dhan_context()
#             broker_signature_names = _callable_signature_names(dhanhq)
#             logger.info("Detected dhanhq signature parameters: %s", broker_signature_names)
#             broker_names = set(broker_signature_names)
#             if {"client_id", "access_token"}.issubset(broker_names):
#                 self._broker = dhanhq(client_id=self.client_id, access_token=self.access_token)
#             elif "context" in broker_names:
#                 self._broker = dhanhq(context=context)
#             elif "dhan_context" in broker_names:
#                 self._broker = dhanhq(dhan_context=context)
#             elif _callable_accepts_positional_count(dhanhq, 2):
#                 self._broker = dhanhq(self.client_id, self.access_token)
#             elif _callable_accepts_positional_count(dhanhq, 1):
#                 self._broker = dhanhq(context)
#             else:
#                 raise TypeError(f"Unable to determine a valid dhanhq constructor signature: {broker_signature_names}")
#         except Exception as exc:
#             logger.exception("Failed to initialize Dhan client: %s", exc)
#             traceback.print_exc()
#             self._broker = None
#         return self._broker

#     def _build_dhan_context(self) -> Any:
#         if DhanContext is None:
#             raise TypeError("DhanContext is unavailable")

#         context_names = _callable_signature_names(DhanContext)
#         logger.info("Detected DhanContext signature parameters: %s", context_names)
#         context_name_set = set(context_names)
#         if {"client_id", "access_token"}.issubset(context_name_set):
#             return DhanContext(client_id=self.client_id, access_token=self.access_token)
#         if _callable_accepts_positional_count(DhanContext, 2):
#             return DhanContext(self.client_id, self.access_token)
#         if _callable_accepts_positional_count(DhanContext, 1):
#             return DhanContext(self.client_id)
#         raise TypeError(f"Unable to determine a valid DhanContext constructor signature: {context_names}")

#     def _discover_security_ids(self) -> None:
#         if self._discovery_attempted:
#             return
#         self._discovery_attempted = True

#         broker = self._get_broker()
#         if broker is None:
#             return

#         try:
#             payload = broker.fetch_security_list("compact")
#         except Exception as exc:  # pragma: no cover - depends on credentials/network
#             logger.warning("Security discovery failed: %s", exc)
#             return

#         rows: list[dict[str, Any]] = []

#         def walk(node: Any) -> None:
#             if isinstance(node, dict):
#                 rows.append(node)
#                 for value in node.values():
#                     walk(value)
#             elif isinstance(node, list):
#                 for item in node:
#                     walk(item)

#         walk(payload)

#         patterns = {
#             "NIFTY50": ("NIFTY 50", "NIFTY50", "NIFTY"),
#             "NIFTY": ("NIFTY 50", "NIFTY50", "NIFTY"),
#             "BANKNIFTY": ("NIFTY BANK", "BANKNIFTY", "BANK NIFTY"),
#             "NIFTYMIDCAP": ("MIDCAP", "NIFTY MIDCAP", "MIDCPNIFTY"),
#             "GIFTNIFTY": ("GIFT NIFTY", "GIFTNIFTY"),
#             "SENSEX": ("SENSEX",),
#         }

#         for row in rows:
#             row_text = " ".join(
#                 str(value)
#                 for value in (
#                     row.get("SEM_TRADING_SYMBOL"),
#                     row.get("SEM_CUSTOM_SYMBOL"),
#                     row.get("tradingSymbol"),
#                     row.get("symbol"),
#                     row.get("name"),
#                 )
#                 if value is not None
#             ).upper()
#             security_id = (
#                 row.get("SEM_SMST_SECURITY_ID")
#                 or row.get("security_id")
#                 or row.get("securityId")
#                 or row.get("securityID")
#             )
#             if not security_id:
#                 continue
#             for symbol, candidates in patterns.items():
#                 if any(candidate in row_text for candidate in candidates):
#                     self._discovered_security_ids.setdefault(symbol, str(security_id))

#     def resolve_security_id(self, symbol: str) -> str:
#         normalized = _clean_symbol(symbol)
#         env_key = f"DHAN_SECURITY_ID_{normalized}"
#         env_value = os.getenv(env_key)
#         if env_value and not env_value.startswith("YOUR_"):
#             return env_value.strip()

#         if normalized in self._discovered_security_ids:
#             return self._discovered_security_ids[normalized]

#         if not self._discovery_attempted:
#             self._discover_security_ids()
#             if normalized in self._discovered_security_ids:
#                 return self._discovered_security_ids[normalized]

#         return DEFAULT_SECURITY_IDS.get(normalized, f"YOUR_DHAN_SECURITY_ID_{normalized}")

#     def resolve_exchange_segment(self, symbol: str) -> str:
#         normalized = _clean_symbol(symbol)
#         return DEFAULT_SEGMENTS.get(normalized, "IDX_I")

#     def resolve_historical_context(self, symbol: str) -> tuple[str, str, str]:
#         normalized = _clean_symbol(symbol)
#         if normalized in HISTORICAL_CONTEXT:
#             return HISTORICAL_CONTEXT[normalized]
#         security_id = self.resolve_security_id(normalized)
#         exchange_segment = self.resolve_exchange_segment(normalized)
#         instrument_type = "INDEX" if exchange_segment in {"IDX_I", "NSE_IDX", "BSE_IDX"} else "EQ"
#         return security_id, exchange_segment, instrument_type

#     def resolve_subscription_type(self, mode: str | None) -> str:
#         if not mode:
#             return "Ticker"
#         return DEFAULT_MODES.get(mode.lower(), "Ticker")

#     def build_instrument(self, symbol: str, mode: str = "quote") -> StreamInstrument:
#         normalized = _clean_symbol(symbol)
#         instrument = StreamInstrument(
#             symbol=normalized,
#             exchange_segment=self.resolve_exchange_segment(normalized),
#             security_id=self.resolve_security_id(normalized),
#             subscription_type=self.resolve_subscription_type(mode),
#         )
#         self._symbol_by_security_id[instrument.security_id] = normalized
#         return instrument

#     def build_instruments(self, symbols: Iterable[str], mode: str = "quote") -> list[tuple[str, str, str]]:
#         instruments: list[tuple[str, str, str]] = []
#         for symbol in symbols:
#             instrument = self.build_instrument(symbol, mode)
#             if instrument.security_id.startswith("YOUR_"):
#                 continue
#             instruments.append(
#                 (
#                     instrument.exchange_segment,
#                     instrument.security_id,
#                     instrument.subscription_type,
#                 )
#             )
#             self._instrument_cache[instrument.symbol] = instrument
#         return instruments

#     def _normalize_packet(self, payload: Any) -> LivePacket | None:
#         if payload is None:
#             return None

#         root = payload.get("Data") if isinstance(payload, dict) and "Data" in payload else payload
#         if isinstance(root, dict) and "data" in root and isinstance(root["data"], dict):
#             root = root["data"]

#         symbol = _clean_symbol(
#             _first_text(
#                 (
#                     _payload_field(root, "symbol", "Symbol", "tradingSymbol", "securitySymbol", "instrument"),
#                     _payload_field(payload, "symbol", "Symbol", "tradingSymbol", "securitySymbol"),
#                 )
#             )
#             or _payload_field(root, "securityId", "security_id", "SecurityId", "securityID")
#             or "UNKNOWN"
#         )

#         security_id = str(
#             _payload_field(root, "securityId", "security_id", "SecurityId", "securityID")
#             or _payload_field(payload, "securityId", "security_id", "SecurityId", "securityID")
#             or ""
#         ).strip()
#         if symbol in {"UNKNOWN", "", security_id} and security_id:
#             symbol = self._symbol_by_security_id.get(security_id, symbol)

#         symbol_aliases = {
#             "NIFTY": "NIFTY50",
#             "NIFTY_50": "NIFTY50",
#             "BANK_NIFTY": "BANKNIFTY",
#             "BANK NIFTY": "BANKNIFTY",
#         }
#         symbol = symbol_aliases.get(symbol, symbol)

#         timestamp = _safe_timestamp(
#             _payload_field(root, "timestamp", "Timestamp", "time", "Time", "exchange_time", "lastTradeTime")
#         )
#         close = _numeric(_payload_field(root, "lastPrice", "ltp", "close", "price", "closePrice", "last_traded_price"))
#         open_price = _numeric(_payload_field(root, "open", "openPrice", "dayOpen"))
#         high = _numeric(_payload_field(root, "high", "dayHigh", "highPrice"))
#         low = _numeric(_payload_field(root, "low", "dayLow", "lowPrice"))
#         volume = _numeric(_payload_field(root, "volume", "totalVolume", "tradedQty", "quantity"))
#         oi = _numeric(_payload_field(root, "openInterest", "oi", "totalOI"))

#         depth = _payload_field(root, "depth", "marketDepth", "depthData", "bidAsk")
#         mode = str(_payload_field(payload, "Type", "type", "mode") or _payload_field(root, "mode") or "quote").lower()

#         ticker = symbol or "UNKNOWN"
#         if ticker == "UNKNOWN":
#             ticker = _clean_symbol(str(_payload_field(root, "securityId", "SecurityId", "security_id") or "UNKNOWN"))

#         return LivePacket(
#             symbol=ticker,
#             ticker=ticker,
#             mode=mode,
#             timestamp=timestamp,
#             close=close,
#             open=open_price,
#             high=high,
#             low=low,
#             volume=volume,
#             open_interest=oi,
#             depth=depth if isinstance(depth, dict) else None,
#             source="dhan",
#             raw=payload,
#         )

#     def _fallback_packet(self, symbol: str) -> dict[str, Any] | None:
#         normalized = _clean_symbol(symbol)
#         latest = self._latest_packets.get(normalized)
#         if latest is not None:
#             return latest
#         return None

#     async def register_client(self) -> asyncio.Queue[dict[str, Any]]:
#         queue_: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=500)
#         self._client_queues.add(queue_)
#         return queue_

#     async def unregister_client(self, queue_: asyncio.Queue[dict[str, Any]]) -> None:
#         self._client_queues.discard(queue_)

#     async def publish(self, packet: dict[str, Any]) -> None:
#         symbol = _clean_symbol(str(packet.get("symbol") or packet.get("ticker") or ""))
#         if symbol:
#             self._latest_packets[symbol] = packet
#         if not self._client_queues:
#             return
#         for client_queue in list(self._client_queues):
#             try:
#                 client_queue.put_nowait(packet)
#             except asyncio.QueueFull:
#                 try:
#                     _ = client_queue.get_nowait()
#                     client_queue.put_nowait(packet)
#                 except Exception:
#                     continue

#     def publish_threadsafe(self, packet: dict[str, Any]) -> None:
#         symbol = _clean_symbol(str(packet.get("symbol") or packet.get("ticker") or ""))
#         if symbol:
#             self._latest_packets[symbol] = packet
#         if self._loop is None:
#             return
#         for client_queue in list(self._client_queues):
#             try:
#                 asyncio.run_coroutine_threadsafe(client_queue.put(packet), self._loop)
#             except Exception:
#                 continue

#     async def start(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
#         if self._started:
#             return
#         self._started = True
#         self._loop = loop or asyncio.get_running_loop()
#         self._stop_event.clear()
#         self._restart_event.clear()

#         self._market_thread = threading.Thread(target=self._market_worker, name="dhan-market-feed", daemon=True)
#         self._market_thread.start()

#         if self.enable_order_stream:
#             self._order_thread = threading.Thread(target=self._order_worker, name="dhan-order-feed", daemon=True)
#             self._order_thread.start()
#         else:
#             logger.info("Dhan order websocket is disabled; set ENABLE_DHAN_ORDER_STREAM=true to enable it")

#         self._gift_thread = threading.Thread(target=self._gift_nifty_worker, name="gift-nifty-feed", daemon=True)
#         self._gift_thread.start()

#     async def stop(self) -> None:
#         self._stop_event.set()
#         self._restart_event.set()
#         self._started = False

#     async def subscribe_symbols(self, symbols: Iterable[str], mode: str = "quote") -> None:
#         self._desired_symbols = {_clean_symbol(symbol): mode for symbol in symbols}
#         await self._bootstrap_live_snapshot(self._desired_symbols.keys())
#         self._restart_event.set()

#     async def set_symbol(self, symbol: str, mode: str = "quote") -> None:
#         await self.subscribe_symbols([symbol], mode=mode)

#     def _build_market_feed(self) -> Any | None:
#         if not self.is_ready or dhanhq is None or DhanContext is None:
#             return None

#         feed_module = marketfeed
#         if feed_module is None:
#             return None

#         idx_i = getattr(feed_module, "IDX_I", getattr(feed_module, "NSE", "IDX_I"))
#         bse_idx = getattr(feed_module, "BSE_IDX", getattr(feed_module, "BSE", "BSE_IDX"))
#         ticker_mode = getattr(feed_module, "Ticker", "Ticker")

#         instruments: list[tuple[Any, str, Any]] = [
#             (idx_i, "13", ticker_mode),   # NIFTY 50
#             (idx_i, "25", ticker_mode),   # BANKNIFTY
#             (bse_idx, "51", ticker_mode), # SENSEX
#         ]

#         # Add any user watchlist symbols, but keep the exact hardcoded test instruments first.
#         for symbol in self._desired_symbols.keys():
#             normalized = _clean_symbol(symbol)
#             if normalized in {"NIFTY50", "NIFTY", "BANKNIFTY", "BANK_NIFTY", "SENSEX"}:
#                 continue
#             instrument = self.build_instrument(normalized, mode="quote")
#             if instrument.security_id.startswith("YOUR_"):
#                 continue
#             instruments.append((instrument.exchange_segment, instrument.security_id, instrument.subscription_type))

#         feed_cls = getattr(feed_module, "MarketFeed", None) or MarketFeed
#         subscription_code = getattr(feed_module, "Ticker", "Ticker")
#         feed_signature_names = _callable_signature_names(feed_cls)
#         logger.info("Detected market feed signature parameters: %s", feed_signature_names)

#         context = self._build_dhan_context()

#         feed_signature_set = set(feed_signature_names)
#         if {"client_id", "access_token"}.issubset(feed_signature_set) and (
#             "instruments" in feed_signature_set or "instrument" in feed_signature_set
#         ):
#             return feed_cls(
#                 client_id=self.client_id,
#                 access_token=self.access_token,
#                 instruments=instruments,
#                 subscription_code=subscription_code,
#             )
#         if _callable_accepts_positional_count(feed_cls, 3):
#             try:
#                 return feed_cls(context, instruments, "v2")
#             except TypeError:
#                 pass
#         if _callable_accepts_positional_count(feed_cls, 4):
#             try:
#                 return feed_cls(self.client_id, self.access_token, instruments, subscription_code)
#             except TypeError:
#                 pass
#         if "context" in feed_signature_set:
#             return feed_cls(context=context, instruments=instruments, subscription_code=subscription_code)
#         if "dhan_context" in feed_signature_set:
#             return feed_cls(dhan_context=context, instruments=instruments, subscription_code=subscription_code)
#         if _callable_accepts_positional_count(feed_cls, 1):
#             return feed_cls(context)
#         raise TypeError(f"Unable to determine a valid MarketFeed constructor signature: {feed_signature_names}")

#     def _market_worker(self) -> None:
#         backoff = 2.0
#         while not self._stop_event.is_set():
#             try:
#                 if not self.is_ready or dhanhq is None or DhanContext is None:
#                     time.sleep(1)
#                     continue

#                 feed = self._build_market_feed()
#                 if feed is None:
#                     time.sleep(1)
#                     continue

#                 self._market_feed = feed
#                 try:
#                     feed.run_forever()
#                 except Exception:
#                     traceback.print_exc()
#                     # Some SDK versions start the socket internally and return immediately.
#                     pass

#                 while not self._stop_event.is_set():
#                     if self._restart_event.is_set():
#                         self._restart_event.clear()
#                         break

#                     try:
#                         payload = feed.get_data()
#                     except Exception as exc:
#                         message = str(exc).strip().lower()
#                         if "connection closed" in message or "no close frame received or sent" in message or "extra data" in message:
#                             logger.info("Dhan market feed disconnected; waiting to reconnect quietly")
#                         else:
#                             logger.debug("Dhan market feed read failed: %s", exc)
#                         break

#                     if not payload:
#                         time.sleep(0.05)
#                         continue

#                     packet = self._normalize_packet(payload)
#                     if packet is None:
#                         continue
#                     self.publish_threadsafe(packet.as_dict())
#                     time.sleep(0.01)

#                 try:
#                     feed.close_connection()
#                 except Exception:
#                     pass
#                 self._market_feed = None
#                 backoff = 2.0
#             except Exception as exc:  # pragma: no cover - network dependent
#                 traceback.print_exc()
#                 message = str(exc).strip().lower()
#                 if "connection closed" in message or "no close frame received or sent" in message or "extra data" in message:
#                     logger.info("Dhan market worker reconnecting quietly after disconnect")
#                 else:
#                     logger.warning("Dhan market worker reconnecting after disconnect: %s", exc)
#                 time.sleep(max(5.0, backoff))
#                 backoff = min(30.0, backoff * 1.5)

#     def get_latest_packet(self, symbol: str) -> dict[str, Any] | None:
#         normalized = _clean_symbol(symbol)
#         packet = self._latest_packets.get(normalized)
#         if packet is not None:
#             return packet
#         if normalized == "NIFTY50":
#             return self._latest_packets.get("NIFTY") or self._latest_packets.get("NIFTY50")
#         return None

#     def get_market_summary(self, symbols: Iterable[str]) -> list[dict[str, Any]]:
#         summary: list[dict[str, Any]] = []
#         for symbol in symbols:
#             normalized = _clean_symbol(symbol)
#             packet = self.get_latest_packet(normalized)
#             if packet is None:
#                 summary.append(
#                     {
#                         "symbol": normalized,
#                         "ticker": normalized,
#                         "close": None,
#                         "open": None,
#                         "dayLow": None,
#                         "dayHigh": None,
#                         "percentageChange": None,
#                         "timestamp": None,
#                         "status": "loading",
#                         "source": "dhan",
#                     }
#                 )
#                 continue

#             open_price = _numeric(packet.get("open"))
#             close_price = _numeric(packet.get("close"))
#             low = _numeric(packet.get("low"))
#             high = _numeric(packet.get("high"))
#             pct = None
#             if open_price not in (None, 0) and close_price is not None:
#                 pct = round(((close_price - float(open_price)) / float(open_price)) * 100.0, 4)

#             summary.append(
#                 {
#                     "symbol": normalized,
#                     "ticker": packet.get("ticker") or normalized,
#                     "close": round(float(close_price), 2) if close_price is not None else None,
#                     "open": round(float(open_price), 2) if open_price is not None else None,
#                     "dayLow": round(float(low), 2) if low is not None else None,
#                     "dayHigh": round(float(high), 2) if high is not None else None,
#                     "percentageChange": pct,
#                     "timestamp": packet.get("timestamp"),
#                     "status": str(packet.get("source") or "live"),
#                     "source": str(packet.get("source") or "dhan"),
#                 }
#             )
#         return summary

#     def _parse_historical_rows(self, payload: Any) -> list[dict[str, Any]]:
#         if payload is None:
#             return []

#         if hasattr(payload, "to_dict") and hasattr(payload, "iterrows"):
#             rows: list[dict[str, Any]] = []
#             for index, row in payload.iterrows():
#                 rows.append(
#                     {
#                         "time": index,
#                         "open": _numeric(row.get("Open")),
#                         "high": _numeric(row.get("High")),
#                         "low": _numeric(row.get("Low")),
#                         "close": _numeric(row.get("Close")),
#                         "volume": _numeric(row.get("Volume")) or 0.0,
#                     }
#                 )
#             return rows

#         if isinstance(payload, dict):
#             timestamps = payload.get("timestamp") or payload.get("timestamps") or payload.get("date") or payload.get("datetime")
#             opens = payload.get("open") or payload.get("Open")
#             highs = payload.get("high") or payload.get("High")
#             lows = payload.get("low") or payload.get("Low")
#             closes = payload.get("close") or payload.get("Close")
#             volumes = payload.get("volume") or payload.get("Volume")

#             if isinstance(timestamps, list) and isinstance(opens, list) and isinstance(highs, list) and isinstance(lows, list) and isinstance(closes, list):
#                 rows: list[dict[str, Any]] = []
#                 for idx, raw_time in enumerate(timestamps):
#                     try:
#                         rows.append(
#                             {
#                                 "time": raw_time,
#                                 "open": opens[idx] if idx < len(opens) else None,
#                                 "high": highs[idx] if idx < len(highs) else None,
#                                 "low": lows[idx] if idx < len(lows) else None,
#                                 "close": closes[idx] if idx < len(closes) else None,
#                                 "volume": (volumes[idx] if isinstance(volumes, list) and idx < len(volumes) else 0.0),
#                             }
#                         )
#                     except Exception:
#                         continue
#                 if rows:
#                     return rows

#             for key in ("candles", "data", "result", "rows"):
#                 if key in payload and isinstance(payload[key], list):
#                     return self._parse_historical_rows(payload[key])
#             if {"open", "high", "low", "close"}.issubset(payload):
#                 return [payload]

#         if isinstance(payload, list):
#             rows: list[dict[str, Any]] = []
#             for item in payload:
#                 if isinstance(item, dict):
#                     rows.append(item)
#             return rows

#         return []

#     def _parse_dt(self, value: Any) -> datetime | None:
#         if value is None:
#             return None
#         if isinstance(value, datetime):
#             return value if value.tzinfo else value.replace(tzinfo=UTC)
#         if isinstance(value, (int, float)):
#             seconds = float(value)
#             if seconds > 1_000_000_000_000:
#                 seconds /= 1000.0
#             return datetime.fromtimestamp(seconds, tz=UTC)
#         if isinstance(value, str):
#             text = value.strip()
#             if not text:
#                 return None
#             try:
#                 return datetime.fromisoformat(text.replace("Z", "+00:00"))
#             except Exception:
#                 try:
#                     return datetime.fromtimestamp(float(text), tz=UTC)
#                 except Exception:
#                     return None
#         return None

#     def _period_window(self, period: str) -> tuple[datetime, datetime]:
#         normalized = (period or "3d").strip().lower()
#         now = datetime.now(tz=UTC)
#         mapping = {
#             "1d": 1,
#             "3d": 3,
#             "5d": 5,
#             "1mo": 30,
#             "1m": 30,
#             "2mo": 60,
#             "3mo": 90,
#             "6mo": 180,
#             "1y": 365,
#             "2y": 730,
#         }
#         days = mapping.get(normalized, 3)
#         return now - timedelta(days=days), now

#     def _interval_to_bucket_minutes(self, interval: str) -> int | None:
#         normalized = (interval or "1m").strip().lower()
#         mapping = {
#             "1m": 1,
#             "2m": 2,
#             "3m": 3,
#             "5m": 5,
#             "1h": 60,
#             "60m": 60,
#             "1d": None,
#             "1w": None,
#             "1wk": None,
#         }
#         return mapping.get(normalized, 1)

#     def _interval_to_dhan_api_interval(self, interval: str) -> str:
#         normalized = (interval or "1m").strip().lower()
#         mapping = {
#             "1m": "1",
#             "2m": "1",
#             "3m": "1",
#             "5m": "5",
#             "1h": "60",
#             "60m": "60",
#             "1d": "D",
#             "1wk": "D",
#             "1w": "D",
#         }
#         return mapping.get(normalized, "1")

#     def _aggregate_candles(self, rows: list[dict[str, Any]], bucket_minutes: int) -> list[dict[str, Any]]:
#         if bucket_minutes <= 1:
#             return rows

#         bucket_seconds = bucket_minutes * 60
#         aggregated: list[dict[str, Any]] = []
#         current_bucket: dict[str, Any] | None = None
#         current_key: int | None = None

#         for row in rows:
#             raw_time = self._parse_dt(row.get("time"))
#             if raw_time is None:
#                 continue
#             bucket_key = int(raw_time.timestamp() // bucket_seconds) * bucket_seconds
#             candle_time = datetime.fromtimestamp(bucket_key, tz=UTC)

#             if current_bucket is None or current_key != bucket_key:
#                 if current_bucket is not None:
#                     aggregated.append(current_bucket)
#                 current_key = bucket_key
#                 current_bucket = {
#                     "time": candle_time,
#                     "open": _numeric(row.get("open")),
#                     "high": _numeric(row.get("high")),
#                     "low": _numeric(row.get("low")),
#                     "close": _numeric(row.get("close")),
#                     "volume": _numeric(row.get("volume")) or 0.0,
#                 }
#                 continue

#             high = _numeric(row.get("high"))
#             low = _numeric(row.get("low"))
#             close = _numeric(row.get("close"))
#             volume = _numeric(row.get("volume")) or 0.0

#             if current_bucket.get("high") is None or (high is not None and high > current_bucket["high"]):
#                 current_bucket["high"] = high
#             if current_bucket.get("low") is None or (low is not None and low < current_bucket["low"]):
#                 current_bucket["low"] = low
#             if close is not None:
#                 current_bucket["close"] = close
#             current_bucket["volume"] = float(current_bucket.get("volume") or 0.0) + float(volume)

#         if current_bucket is not None:
#             aggregated.append(current_bucket)

#         return aggregated

#     def _reduce_rows(self, rows: list[dict[str, Any]], interval: str) -> list[dict[str, Any]]:
#         normalized = (interval or "1m").strip().lower()
#         if normalized in {"3m"}:
#             return self._aggregate_candles(rows, 3)
#         if normalized in {"1h", "60m"}:
#             return self._aggregate_candles(rows, 60)
#         if normalized in {"1wk", "1w"}:
#             daily_rows = self._aggregate_candles(rows, 24 * 60)
#             weekly: list[dict[str, Any]] = []
#             bucket: dict[str, Any] | None = None
#             bucket_key: tuple[int, int] | None = None
#             for row in daily_rows:
#                 raw_time = self._parse_dt(row.get("time"))
#                 if raw_time is None:
#                     continue
#                 iso_year, iso_week, _ = raw_time.isocalendar()
#                 if bucket is None or bucket_key != (iso_year, iso_week):
#                     if bucket is not None:
#                         weekly.append(bucket)
#                     bucket_key = (iso_year, iso_week)
#                     bucket = {
#                         "time": raw_time,
#                         "open": row.get("open"),
#                         "high": row.get("high"),
#                         "low": row.get("low"),
#                         "close": row.get("close"),
#                         "volume": row.get("volume") or 0.0,
#                     }
#                     continue
#                 if row.get("high") is not None and (bucket.get("high") is None or row["high"] > bucket["high"]):
#                     bucket["high"] = row["high"]
#                 if row.get("low") is not None and (bucket.get("low") is None or row["low"] < bucket["low"]):
#                     bucket["low"] = row["low"]
#                 if row.get("close") is not None:
#                     bucket["close"] = row["close"]
#                 bucket["volume"] = float(bucket.get("volume") or 0.0) + float(row.get("volume") or 0.0)
#             if bucket is not None:
#                 weekly.append(bucket)
#             return weekly
#         return rows

#     def _resolve_yfinance_symbol(self, symbol: str) -> str:
#         normalized = _clean_symbol(symbol)
#         mapping = {
#             "NIFTY50": "^NSEI",
#             "NIFTY": "^NSEI",
#             "BANKNIFTY": "^NSEBANK",
#             "BANK_NIFTY": "^NSEBANK",
#             "SENSEX": "^BSESN",
#             "NIFTYMIDCAP": "^CNXMIDCAP",
#             "GIFTNIFTY": "NIFTY_50_FUT.NS",
#         }
#         return mapping.get(normalized, normalized)

#     def _resolve_yfinance_interval(self, interval: str) -> str:
#         normalized = (interval or "1m").strip().lower()
#         mapping = {
#             "1m": "1m",
#             "2m": "2m",
#             "3m": "1m",
#             "5m": "5m",
#             "1h": "60m",
#             "60m": "60m",
#             "1d": "1d",
#             "1wk": "1d",
#             "1w": "1d",
#         }
#         return mapping.get(normalized, "1m")

#     def _download_yfinance_history(self, symbol: str, interval: str, period: str) -> Any:
#         ticker = self._resolve_yfinance_symbol(symbol)
#         requested_interval = self._resolve_yfinance_interval(interval)
#         normalized = _clean_symbol(symbol)
#         for candidate in (ticker,):
#             try:
#                 print(
#                     f"[yfinance-historical] download symbol={normalized} ticker={candidate} period={period} interval={requested_interval}",
#                     flush=True,
#                 )
#                 frame = yf.download(
#                     candidate,
#                     period=period,
#                     interval=requested_interval,
#                     auto_adjust=False,
#                     progress=False,
#                     threads=False,
#                 )
#                 if frame is not None and not frame.empty:
#                     try:
#                         if hasattr(frame.columns, "nlevels") and getattr(frame.columns, "nlevels", 1) > 1:
#                             frame.columns = [col[0] if isinstance(col, tuple) else col for col in frame.columns]
#                     except Exception:
#                         pass
#                     return frame
#                 print(f"[yfinance-historical] empty frame for ticker={candidate}", flush=True)
#             except Exception as exc:
#                 print(f"[yfinance-historical] failed ticker={candidate} error={exc}", flush=True)
#         return None

#     def _request_historical_payload(self, broker: Any, symbol: str, interval: str, period: str) -> Any:
#         if _clean_symbol(symbol) in {"GIFTNIFTY", "NSEIX:GIFTNIFTY", "NSEIX_GIFTNIFTY", "NIFTY1!"}:
#             try:
#                 from tvDatafeed import Interval, TvDatafeed

#                 username = os.getenv("TV_USERNAME")
#                 password = os.getenv("TV_PASSWORD")
#                 tv = TvDatafeed(username=username, password=password) if username and password else TvDatafeed()
#                 frame = tv.get_hist(symbol="NIFTY1!", exchange="NSEIX", interval=Interval.in_1_minute, n_bars=500)
#                 if frame is not None and not frame.empty:
#                     return frame
#             except Exception as exc:
#                 logger.debug("GIFTNIFTY tvDatafeed historical fallback failed: %s", exc)
#         return self._download_yfinance_history(symbol, interval, period)

#     async def _bootstrap_live_snapshot(self, symbols: Iterable[str]) -> None:
#         for symbol in symbols:
#             normalized = _clean_symbol(symbol)
#             if normalized.startswith("YOUR_"):
#                 continue
#             try:
#                 packet = self.get_latest_packet(normalized)
#                 if packet is None:
#                     continue
#                 await self.publish(packet)
#             except Exception as exc:
#                 logger.debug("Bootstrap snapshot failed for %s: %s", normalized, exc)

#     def fetch_historical_candles(self, symbol: str, interval: str = "1m", period: str = "3d") -> list[dict[str, Any]]:
#         normalized = _clean_symbol(symbol)
#         payload = self._request_historical_payload(None, normalized, interval, period)
#         rows = self._parse_historical_rows(payload)
#         if not rows:
#             logger.warning("Historical candles unavailable for %s", symbol)
#             return []

#         rows = self._reduce_rows(rows, interval)
#         cleaned_rows: list[dict[str, Any]] = []
#         for row in rows:
#             raw_time = self._parse_dt(row.get("time"))
#             open_price = _numeric(row.get("open"))
#             high_price = _numeric(row.get("high"))
#             low_price = _numeric(row.get("low"))
#             close_price = _numeric(row.get("close"))
#             volume = _numeric(row.get("volume")) or 0.0
#             if raw_time is None or None in (open_price, high_price, low_price, close_price):
#                 continue
#             cleaned_rows.append(
#                 {
#                     "time": raw_time,
#                     "open": float(open_price),
#                     "high": float(high_price),
#                     "low": float(low_price),
#                     "close": float(close_price),
#                     "volume": float(volume),
#                 }
#             )

#         return cleaned_rows

#     def _order_worker(self) -> None:
#         if OrderUpdate is None or not self.is_ready:
#             return

#         while not self._stop_event.is_set():
#             try:
#                 broker_context = self._build_dhan_context()
#                 updater = OrderUpdate(broker_context)

#                 def on_update(order_data: dict[str, Any]) -> None:
#                     packet = {
#                         "type": "order_update",
#                         "timestamp": _utcnow().isoformat(),
#                         "payload": order_data,
#                     }
#                     self.publish_threadsafe(packet)

#                 updater.on_update = on_update
#                 updater.connect_to_dhan_websocket_sync()
#             except Exception as exc:  # pragma: no cover - network dependent
#                 logger.warning("Order feed disconnected: %s", exc)
#                 time.sleep(5)

#     def _gift_nifty_worker(self) -> None:
#         backoff = 5.0
#         while not self._stop_event.is_set():
#             if "GIFTNIFTY" not in self._desired_symbols:
#                 time.sleep(2)
#                 continue

#             try:
#                 try:
#                     from tvDatafeed import Interval, TvDatafeed
#                 except Exception as exc:
#                     logger.debug("tvDatafeed unavailable for GIFTNIFTY bridge: %s", exc)
#                     time.sleep(10)
#                     continue

#                 username = os.getenv("TV_USERNAME")
#                 password = os.getenv("TV_PASSWORD")
#                 tv = TvDatafeed(username=username, password=password) if username and password else TvDatafeed()

#                 while not self._stop_event.is_set() and "GIFTNIFTY" in self._desired_symbols:
#                     try:
#                         frame = tv.get_hist(symbol="NIFTY1!", exchange="NSEIX", interval=Interval.in_1_minute, n_bars=1)
#                         if frame is not None and not frame.empty:
#                             last = frame.iloc[-1]
#                             packet = {
#                                 "symbol": "GIFTNIFTY",
#                                 "ticker": "NIFTY1!",
#                                 "mode": "Quote",
#                                 "timestamp": _safe_timestamp(frame.index[-1]),
#                                 "close": _numeric(last.get("close") or last.get("Close")),
#                                 "open": _numeric(last.get("open") or last.get("Open")),
#                                 "high": _numeric(last.get("high") or last.get("High")),
#                                 "low": _numeric(last.get("low") or last.get("Low")),
#                                 "volume": _numeric(last.get("volume") or last.get("Volume")),
#                                 "open_interest": None,
#                                 "source": "tvDatafeed",
#                             }
#                             self.publish_threadsafe(packet)
#                     except Exception as exc:
#                         logger.debug("GIFTNIFTY bridge update failed: %s", exc)
#                     time.sleep(1)

#                 backoff = 5.0
#             except Exception as exc:
#                 logger.warning("GIFTNIFTY bridge failed: %s", exc)
#                 time.sleep(backoff)
#                 backoff = min(60.0, backoff * 1.5)

#     @staticmethod
#     def packet_matches_symbol(packet: dict[str, Any], symbol: str) -> bool:
#         normalized = _clean_symbol(symbol)
#         packet_symbol = _clean_symbol(
#             str(
#                 packet.get("symbol")
#                 or packet.get("ticker")
#                 or _payload_field(packet, "symbol", "Symbol", "ticker", "securityId", "security_id")
#                 or ""
#             )
#         )
#         if not packet_symbol:
#             return True
#         if packet_symbol == normalized:
#             return True
#         if normalized == "NIFTY50" and packet_symbol in {"NIFTY", "^NSEI"}:
#             return True
#         return False


# dhan_stream_manager = DhanStreamManager()
