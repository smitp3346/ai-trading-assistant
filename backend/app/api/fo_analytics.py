from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.dependencies import get_current_user

router = APIRouter(tags=["fno"])


@router.get("/api/fno-analytics/{symbol}")
async def fno_analytics(symbol: str, _current_user: dict[str, Any] = Depends(get_current_user)):
    """Stable fallback while no non-broker option-chain provider is configured."""
    normalized = symbol.strip().upper()
    return {
        "symbol": normalized,
        "underlying": normalized,
        "option_chain": {"calls": [], "puts": []},
        "call_oi": None,
        "put_oi": None,
        "pcr": None,
        "status": "unavailable",
        "error": "Broker option-chain feed is disabled in Yahoo polling mode.",
    }
