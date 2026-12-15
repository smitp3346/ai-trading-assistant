from __future__ import annotations

from collections import deque
from datetime import UTC, datetime
import json
import logging
from pathlib import Path
from threading import Lock
from typing import Any

import pytz

from app.services.FinancialNewsPipeline import news_pipeline
from app.services.yahoo_stream import yahoo_stream_manager


logger = logging.getLogger(__name__)


_price_history: dict[str, deque[float]] = {}
_history_lock = Lock()
_gap_state_lock = Lock()
_gap_state: dict[str, dict[str, Any]] | None = None
_IST = pytz.timezone("Asia/Kolkata")
_PREMARKET_START_HOUR = 9
_PREMARKET_START_MINUTE = 7
_MARKET_OPEN_HOUR = 9
_MARKET_OPEN_MINUTE = 15
_GAP_STATE_FILE = Path(__file__).resolve().parents[2] / "data" / "premarket_gap_predictions.json"


def _number(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
        return result if result == result else default
    except (TypeError, ValueError):
        return default


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _market_score(ltp: float, open_price: float, change: float, percentage_change: float) -> float:
    """Calculate normalized NIFTY momentum where 0.5 is neutral."""
    open_signal = _clamp(((ltp - open_price) / abs(open_price)) * 100.0 / 2.0, -1.0, 1.0) if open_price else 0.0
    percentage_signal = _clamp(percentage_change / 2.0, -1.0, 1.0)
    change_signal = _clamp((change / abs(open_price)) * 100.0 / 2.0, -1.0, 1.0) if open_price else 0.0
    directional_signal = (open_signal * 0.50) + (percentage_signal * 0.30) + (change_signal * 0.20)
    return round(_clamp(0.5 + directional_signal * 0.5, 0.0, 1.0), 4)


def _forex_score() -> float:
    """Invert USD/INR movement into an Indian-equity-friendly score."""
    try:
        packet = yahoo_stream_manager.get_latest_packet("USDINR")
        if not packet:
            return 0.5

        percentage_change = _number(packet.get("percentageChange"))
        change = _number(packet.get("change"))
        movement = percentage_change if percentage_change != 0.0 else change

        if movement > 0.0:
            return round(_clamp(0.4 - min(abs(movement) / 2.0, 0.2), 0.2, 0.4), 4)
        if movement < 0.0:
            return round(_clamp(0.6 + min(abs(movement) / 2.0, 0.2), 0.6, 0.8), 4)
        return 0.6
    except Exception:
        return 0.5


def _commodity_score() -> float:
    """Return an inverse commodity-pressure score in the range 0..1."""
    try:
        changes: list[float] = []
        for symbol in ("GOLD", "CRUDEOIL"):
            packet = yahoo_stream_manager.get_latest_packet(symbol)
            if not packet:
                continue
            percentage_change = _number(packet.get("percentageChange"))
            change = _number(packet.get("change"))
            changes.append(percentage_change if percentage_change != 0.0 else change)
        if not changes:
            return 0.5
        average_change = sum(changes) / len(changes)
        # Rising commodities can add inflation pressure, so their score is
        # intentionally inverse to the equity-friendly score.
        return round(_clamp(0.5 - (average_change / 4.0), 0.2, 0.8), 4)
    except Exception:
        return 0.5


def _load_gap_state() -> dict[str, dict[str, Any]]:
    global _gap_state
    if _gap_state is not None:
        return _gap_state
    try:
        if _GAP_STATE_FILE.exists():
            loaded = json.loads(_GAP_STATE_FILE.read_text(encoding="utf-8"))
            _gap_state = loaded if isinstance(loaded, dict) else {}
        else:
            _gap_state = {}
    except Exception:
        _gap_state = {}
    return _gap_state


def _persist_gap_state(state: dict[str, dict[str, Any]]) -> None:
    try:
        _GAP_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = _GAP_STATE_FILE.with_suffix(".tmp")
        temporary_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temporary_file.replace(_GAP_STATE_FILE)
    except Exception:
        # Prediction must continue even if local persistence is unavailable.
        pass


def _gap_window_status(now: datetime) -> str:
    current_minutes = now.hour * 60 + now.minute
    start_minutes = (_PREMARKET_START_HOUR * 60) + _PREMARKET_START_MINUTE
    open_minutes = (_MARKET_OPEN_HOUR * 60) + _MARKET_OPEN_MINUTE
    if current_minutes < start_minutes:
        return "WAITING"
    if current_minutes < open_minutes:
        return "ACTIVE"
    return "LOCKED"


def _calculate_gap_prediction(
    *,
    gift_spread: float,
    news_score: float,
    forex_score: float,
    commodity_score: float,
) -> tuple[str, float]:
    macro_bias = (
        ((news_score - 0.5) * 2.0 * 0.50)
        + ((forex_score - 0.5) * 2.0 * 0.25)
        + ((commodity_score - 0.5) * 2.0 * 0.25)
    )
    news_multiplier = _clamp(0.75 + macro_bias * 0.35, 0.40, 1.10)
    points = round(gift_spread * news_multiplier, 2)
    if points > 10.0:
        return "GAP UP", points
    if points < -10.0:
        return "GAP DOWN", points
    return "FLAT", points


def _get_time_locked_gap_prediction(
    *,
    gift_spread: float | None,
    news_score: float,
    forex_score: float,
    commodity_score: float,
) -> dict[str, Any]:
    now = datetime.now(tz=_IST)
    today = now.date().isoformat()
    status = _gap_window_status(now)

    with _gap_state_lock:
        state = _load_gap_state()
        saved = state.get(today)

        if status == "ACTIVE" and gift_spread is not None:
            direction, points = _calculate_gap_prediction(
                gift_spread=gift_spread,
                news_score=news_score,
                forex_score=forex_score,
                commodity_score=commodity_score,
            )
            saved = {
                "direction": direction,
                "expected_points": points,
                "locked": False,
                "status": "ACTIVE",
                "calculated_at": now.isoformat(),
            }
            state[today] = saved
            _persist_gap_state(state)
        elif status == "ACTIVE" and not saved:
            # Do not overwrite a valid calculation with a synthetic zero when
            # GIFT Nifty is temporarily unavailable during the pre-open window.
            return {
                "direction": "FLAT",
                "expected_points": 0.0,
                "status": "WAITING_DATA",
                "locked": False,
            }
        elif status == "LOCKED" and saved:
            if not saved.get("locked"):
                saved = {**saved, "locked": True, "status": "LOCKED", "locked_at": now.isoformat()}
                state[today] = saved
                _persist_gap_state(state)
        elif status == "WAITING" and not saved:
            return {"direction": "FLAT", "expected_points": 0.0, "status": "WAITING", "locked": False}

        if saved:
            return {
                "direction": str(saved.get("direction", "FLAT")),
                "expected_points": round(_number(saved.get("expected_points")), 2),
                "status": str(saved.get("status", status)),
                "locked": bool(saved.get("locked", status == "LOCKED")),
            }

        return {"direction": "FLAT", "expected_points": 0.0, "status": "UNAVAILABLE", "locked": False}


def _nifty_previous_close() -> float | None:
    """Read the explicit previous-day NIFTY close used by the gap formula."""
    try:
        nifty_packet = yahoo_stream_manager.get_latest_packet("NIFTY50")
        previous_close = _number(
            (nifty_packet or {}).get("regularMarketPreviousClose")
            or (nifty_packet or {}).get("previousClose"),
            default=0.0,
        )
        if previous_close > 0.0:
            return previous_close
        logger.warning(
            "Gap prediction missing NIFTY50 regularMarketPreviousClose; packet keys=%s",
            sorted((nifty_packet or {}).keys()),
        )
    except Exception:
        logger.exception("Unable to read NIFTY50 previous close for gap prediction")
    return None


def _gift_nifty_spread(nifty_previous_close: float | None) -> tuple[float | None, bool]:
    """Return GIFT Nifty minus NIFTY50's previous-day close.

    The current NIFTY quote must never be used as the baseline here: before
    09:15 IST it can equal the prior close and would incorrectly force zero.
    """
    try:
        gift_packet = yahoo_stream_manager.get_latest_packet("GIFTNIFTY")
        if not gift_packet:
            logger.warning("Gap prediction missing GIFTNIFTY packet")
            return None, False
        if (
            str(gift_packet.get("gift_nifty_source", "")).lower() == "unavailable"
            or str(gift_packet.get("status", "")).lower() == "unavailable"
        ):
            logger.warning(
                "Gap prediction GIFT Nifty source unavailable; ticker=%s error=%s",
                gift_packet.get("ticker"),
                gift_packet.get("error"),
            )
            return None, False
        if nifty_previous_close is None or nifty_previous_close <= 0.0:
            return None, False

        gift_ltp = _number(gift_packet.get("ltp", gift_packet.get("price", gift_packet.get("close"))))
        if gift_ltp <= 0.0:
            logger.warning("Gap prediction GIFTNIFTY packet has no usable LTP; keys=%s", sorted(gift_packet.keys()))
            return None, False
        return round(gift_ltp - nifty_previous_close, 2), True
    except Exception:
        logger.exception("Unable to calculate GIFT Nifty versus previous NIFTY close")
        return None, False


def _news_score_and_snapshot() -> tuple[float, dict[str, Any]]:
    """Read the RSS/FinBERT snapshot and normalize market sentiment to 0..1."""
    neutral_snapshot = {
        "market_sentiment_index": 0.0,
        "global_sentiment_index": 0.0,
        "sector_sentiment_index": 0.0,
        "shock_score": 0.0,
        "headlines": [],
    }
    try:
        snapshot = news_pipeline.get_snapshot()
        if isinstance(snapshot, dict):
            raw_market_score = snapshot.get("market_sentiment_index", 0.0)
        else:
            raw_market_score = snapshot.market_sentiment_index

        raw_market_score = _clamp(_number(raw_market_score), -1.0, 1.0)
        normalized_score = round((raw_market_score + 1.0) / 2.0, 4)

        if hasattr(snapshot, "model_dump"):
            snapshot_payload = snapshot.model_dump(mode="json")
        elif isinstance(snapshot, dict):
            snapshot_payload = snapshot
        else:
            snapshot_payload = neutral_snapshot

        return normalized_score, {
            **neutral_snapshot,
            **snapshot_payload,
        }
    except Exception:
        return 0.5, neutral_snapshot


def generate_live_prediction(market_data: dict) -> dict:
    """Create a deterministic, explainable prediction from the latest quote.

    This is intentionally a lightweight rules engine. It is safe to call for
    every WebSocket tick and can later be replaced by an ML model behind the
    same function contract.
    """
    symbol = str(market_data.get("symbol") or market_data.get("ticker") or "NIFTY50").upper()
    ltp = _number(market_data.get("ltp", market_data.get("price", market_data.get("close"))))
    open_price = _number(market_data.get("open"), ltp)
    high = _number(market_data.get("high"), ltp)
    low = _number(market_data.get("low"), ltp)
    volume = _number(market_data.get("volume"))
    change = _number(market_data.get("change"), ltp - open_price)
    percentage_change = _number(
        market_data.get("percentageChange"),
        ((ltp - open_price) / open_price * 100.0) if open_price else 0.0,
    )

    with _history_lock:
        history = _price_history.setdefault(symbol, deque(maxlen=20))
        previous = history[-1] if history else ltp
        history.append(ltp)

    price_vs_open_pct = ((ltp - open_price) / open_price * 100.0) if open_price else 0.0
    tick_momentum_pct = ((ltp - previous) / previous * 100.0) if previous else 0.0
    range_pct = ((high - low) / ltp * 100.0) if ltp else 0.0
    volume_score = _clamp(volume / 1_000_000.0, 0.0, 1.0)

    market_score = _market_score(ltp, open_price, change, percentage_change)
    forex_score = _forex_score()
    commodity_score = _commodity_score()
    news_score, sentiment_snapshot = _news_score_and_snapshot()
    nifty_previous_close = _nifty_previous_close()
    gift_spread, gift_available = _gift_nifty_spread(nifty_previous_close)
    gift_signal = _clamp((gift_spread or 0.0) / 100.0, -1.0, 1.0)
    market_signal = (market_score - 0.5) * 2.0
    forex_signal = (forex_score - 0.5) * 2.0
    news_signal = (news_score - 0.5) * 2.0
    momentum_score = _clamp(tick_momentum_pct / 0.25, -1.0, 1.0)
    volatility_score = _clamp(range_pct / 2.0, 0.0, 1.0)
    volume_signal = (volume_score * 2.0) - 1.0
    final_score = _clamp(
        (market_signal * 0.55)
        + (momentum_score * 0.25)
        + (news_signal * 0.10)
        + (forex_signal * 0.06)
        + (volume_signal * 0.04),
        -1.0,
        1.0,
    )
    final_score = _clamp(final_score + (gift_signal * 0.20), -1.0, 1.0)

    if final_score > 0.12:
        direction = "BULLISH"
    elif final_score < -0.12:
        direction = "BEARISH"
    else:
        direction = "FLAT"

    confidence = _clamp(52.0 + abs(final_score) * 38.0 - volatility_score * 18.0, 5.0, 97.0)
    confidence = 52.0 + abs(final_score) * 38.0 - volatility_score * 18.0
    if gift_available and abs(gift_spread) >= 20.0:
        confidence += min(abs(gift_spread) / 5.0, 12.0)
    confidence = _clamp(confidence, 5.0, 99.0)
    risk_level = "HIGH" if volatility_score >= 0.7 else "MEDIUM" if volatility_score >= 0.35 else "LOW"
    expected_move_pct = _clamp(final_score * (0.35 + volatility_score * 0.25), -2.0, 2.0)
    baseline_points = abs(ltp) * 0.0015 * (confidence / 100.0)
    expected_move_points = (baseline_points if final_score >= 0 else -baseline_points) + ((gift_spread or 0.0) * 0.75)
    expected_move_points = round(_clamp(expected_move_points, -500.0, 500.0), 2)

    # Gap prediction is independently time-locked. It updates only during
    # 09:07-09:15 IST and is persisted/frozen at the market open.
    gap_prediction = _get_time_locked_gap_prediction(
        gift_spread=gift_spread if gift_available else None,
        news_score=news_score,
        forex_score=forex_score,
        commodity_score=commodity_score,
    )
    gap_direction = str(gap_prediction["direction"])
    gap_points = _number(gap_prediction["expected_points"])

    reasons: list[str] = []
    if price_vs_open_pct > 0.02:
        reasons.append(f"Price is {price_vs_open_pct:.2f}% above the session open")
    elif price_vs_open_pct < -0.02:
        reasons.append(f"Price is {abs(price_vs_open_pct):.2f}% below the session open")
    else:
        reasons.append("Price is trading close to the session open")
    reasons.append("Short-term momentum is positive" if momentum_score > 0 else "Short-term momentum is negative" if momentum_score < 0 else "Short-term momentum is flat")
    if gap_prediction.get("status") == "ACTIVE" and gift_available and gift_spread is not None:
        if gift_spread >= 20.0:
            reasons.append(f"GIFT Nifty is indicating a +{gift_spread:.2f} premium")
        elif gift_spread <= -20.0:
            reasons.append(f"GIFT Nifty is indicating a {gift_spread:.2f} discount")
        else:
            reasons.append(
                f"GIFT Nifty spread is {gift_spread:+.2f} points versus NIFTY50 previous close"
            )
    elif gap_prediction.get("status") == "WAITING_DATA":
        reasons.append("Waiting for GIFT Nifty and NIFTY50 previous-close data; last valid gap is preserved")
    elif gap_prediction.get("status") == "WAITING":
        reasons.append("Pre-market gap calculation starts at 09:07 AM IST")
    elif gap_prediction.get("locked"):
        reasons.append("Pre-market gap prediction is locked from the 09:07-09:15 AM IST window")
    else:
        reasons.append("GIFT Nifty lead is temporarily unavailable")

    what_changed = [
        f"Latest {symbol} quote processed at {datetime.now(tz=UTC).isoformat()}",
        f"Tick momentum changed by {tick_momentum_pct:+.3f}% versus the previous quote",
    ]

    feature_snapshot = {
        "market_score": market_score,
        "global_score": 0.0,
        "news_score": 0.0,
        "news_score": news_score,
        "forex_score": forex_score,
        "commodity_score": 0.0,
        "commodity_score": commodity_score,
        "final_score": round(final_score, 4),
        "gap_pct": round(price_vs_open_pct, 4),
        "volatility_score": round(volatility_score, 4),
        "reason_terms": reasons.copy(),
    }

    return {
        "timestamp": datetime.now(tz=UTC).isoformat(),
        "direction": direction,
        "expected_move_pct": round(expected_move_pct, 4),
        "expected_move_points": expected_move_points,
        "gap_prediction": {
            "direction": gap_direction,
            "expected_points": gap_points,
            "status": gap_prediction.get("status"),
            "locked": gap_prediction.get("locked", False),
        },
        "confidence": round(confidence, 2),
        "risk_level": risk_level,
        "final_score": round(final_score, 4),
        "reasons": reasons,
        "what_changed": what_changed,
        "feature_snapshot": feature_snapshot,
        "sentiment_snapshot": {
            "market_sentiment_index": 0.0,
            "global_sentiment_index": 0.0,
            "sector_sentiment_index": 0.0,
            "shock_score": round(volatility_score, 4),
            "headlines": [],
        },
        "sentiment_snapshot": sentiment_snapshot,
    }
