from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.dependencies import get_current_user

router = APIRouter(tags=["orders"])


class OrderRequest(BaseModel):
    symbol: str = Field(min_length=1)
    transaction_type: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0)
    order_type: Literal["MARKET", "LIMIT", "SL", "SL-M"] = "MARKET"
    price: float | None = None
    trigger_price: float | None = None


@router.post("/api/orders/{order_type}")
async def place_order(order_type: str, payload: OrderRequest, _current_user: dict[str, Any] = Depends(get_current_user)):
    raise HTTPException(status_code=503, detail="Order execution is disabled in Yahoo polling mode.")


@router.get("/api/orders/book")
async def order_book(_current_user: dict[str, Any] = Depends(get_current_user)):
    return {"orders": [], "status": "unavailable", "error": "Order broker is disabled."}


@router.get("/api/orders/positions")
async def positions(_current_user: dict[str, Any] = Depends(get_current_user)):
    return {"positions": [], "status": "unavailable", "error": "Order broker is disabled."}


@router.get("/api/orders/trades/{order_id}")
async def trades(order_id: str, _current_user: dict[str, Any] = Depends(get_current_user)):
    return {"order_id": order_id, "trades": [], "status": "unavailable", "error": "Order broker is disabled."}
