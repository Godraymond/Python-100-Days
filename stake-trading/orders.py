"""
Stake Order Management
Place market/limit orders, cancel orders, and list open orders.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any

from auth import STAKE_API_BASE, StakeAuth


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Order:
    order_id: str
    symbol: str
    side: str
    quantity: float
    limit_price: float | None   # None for market orders
    filled_qty: float
    filled_price: float | None
    status: str
    created_at: str


class OrderManager:
    def __init__(self, auth: StakeAuth):
        self._auth = auth

    def market_buy(self, symbol: str, quantity: float) -> Order:
        """
        Place a market buy order.

        Args:
            symbol:   Ticker symbol, e.g. 'AAPL'
            quantity: Number of shares (fractional shares supported by Stake)
        """
        return self._place_market_order(OrderSide.BUY, symbol, quantity)

    def market_sell(self, symbol: str, quantity: float) -> Order:
        """Place a market sell order."""
        return self._place_market_order(OrderSide.SELL, symbol, quantity)

    def limit_buy(self, symbol: str, quantity: float, limit_price: float) -> Order:
        """
        Place a limit buy order.

        Args:
            symbol:      Ticker symbol
            quantity:    Number of shares
            limit_price: Maximum price you're willing to pay
        """
        return self._place_limit_order(OrderSide.BUY, symbol, quantity, limit_price)

    def limit_sell(self, symbol: str, quantity: float, limit_price: float) -> Order:
        """Place a limit sell order."""
        return self._place_limit_order(OrderSide.SELL, symbol, quantity, limit_price)

    def cancel_order(self, order_id: str) -> bool:
        """Cancel an open order. Returns True on success."""
        resp = self._auth.http.delete(
            f"{STAKE_API_BASE}/orders/{order_id}",
            timeout=10,
        )
        return resp.status_code in (200, 204)

    def get_order(self, order_id: str) -> Order:
        """Fetch the current state of a single order."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/orders/{order_id}",
            timeout=10,
        )
        resp.raise_for_status()
        return self._parse_order(resp.json())

    def list_open_orders(self) -> list[Order]:
        """Return all currently open/pending orders."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/orders",
            params={"status": "open"},
            timeout=10,
        )
        resp.raise_for_status()
        return [self._parse_order(d) for d in resp.json()]

    def list_order_history(self, limit: int = 50) -> list[Order]:
        """Return recent order history (filled + cancelled)."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/orders",
            params={"limit": limit},
            timeout=10,
        )
        resp.raise_for_status()
        return [self._parse_order(d) for d in resp.json()]

    # ------------------------------------------------------------------ helpers

    def _place_market_order(
        self, side: OrderSide, symbol: str, quantity: float
    ) -> Order:
        payload = {
            "symbol": symbol.upper(),
            "orderType": "market",
            "side": side.value,
            "quantity": quantity,
        }
        resp = self._auth.http.post(
            f"{STAKE_API_BASE}/orders/market",
            json=payload,
            timeout=15,
        )
        resp.raise_for_status()
        return self._parse_order(resp.json())

    def _place_limit_order(
        self, side: OrderSide, symbol: str, quantity: float, price: float
    ) -> Order:
        payload = {
            "symbol": symbol.upper(),
            "orderType": "limit",
            "side": side.value,
            "quantity": quantity,
            "limitPrice": price,
        }
        resp = self._auth.http.post(
            f"{STAKE_API_BASE}/orders/limit",
            json=payload,
            timeout=15,
        )
        resp.raise_for_status()
        return self._parse_order(resp.json())

    @staticmethod
    def _parse_order(d: dict[str, Any]) -> Order:
        return Order(
            order_id=str(d.get("id", d.get("orderId", ""))),
            symbol=d.get("symbol", d.get("instrumentSymbol", "")),
            side=d.get("side", ""),
            quantity=float(d.get("quantity", d.get("qty", 0))),
            limit_price=float(d["limitPrice"]) if d.get("limitPrice") else None,
            filled_qty=float(d.get("filledQty", d.get("executedQty", 0))),
            filled_price=float(d["filledPrice"]) if d.get("filledPrice") else None,
            status=d.get("status", ""),
            created_at=d.get("createdAt", d.get("created", "")),
        )
