"""
Stake Portfolio
View equity balance, positions, and transaction history.
"""

from dataclasses import dataclass

from auth import STAKE_API_BASE, StakeAuth


@dataclass
class Position:
    symbol: str
    name: str
    quantity: float
    avg_buy_price: float
    current_price: float
    market_value: float
    unrealised_pnl: float
    unrealised_pnl_pct: float


@dataclass
class Equity:
    cash: float
    portfolio_value: float
    total_equity: float
    day_pnl: float
    total_pnl: float


class Portfolio:
    def __init__(self, auth: StakeAuth):
        self._auth = auth

    def get_equity(self) -> Equity:
        """Return cash balance and overall portfolio value."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/users/equity",
            timeout=10,
        )
        resp.raise_for_status()
        d = resp.json()

        cash = float(d.get("cash", d.get("cashBalance", 0)))
        portfolio = float(d.get("portfolioValue", d.get("equityValue", 0)))
        return Equity(
            cash=cash,
            portfolio_value=portfolio,
            total_equity=cash + portfolio,
            day_pnl=float(d.get("dayPnl", 0)),
            total_pnl=float(d.get("totalPnl", 0)),
        )

    def get_positions(self) -> list[Position]:
        """Return all open stock positions."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/users/accounts/positions",
            timeout=10,
        )
        resp.raise_for_status()
        return [self._parse_position(d) for d in resp.json()]

    def get_position(self, symbol: str) -> Position | None:
        """Return the position for a specific symbol, or None if not held."""
        positions = self.get_positions()
        symbol = symbol.upper()
        return next((p for p in positions if p.symbol == symbol), None)

    def get_transactions(self, limit: int = 100) -> list[dict]:
        """Return recent cash transactions (deposits, withdrawals, dividends)."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/users/accounts/transactions",
            params={"limit": limit},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _parse_position(d: dict) -> Position:
        qty = float(d.get("quantity", d.get("qty", 0)))
        avg = float(d.get("averagePrice", d.get("avgBuyPrice", 0)))
        current = float(d.get("lastTradePrice", d.get("currentPrice", 0)))
        market_val = qty * current
        cost = qty * avg
        pnl = market_val - cost
        pnl_pct = (pnl / cost * 100) if cost else 0.0
        return Position(
            symbol=d.get("symbol", d.get("instrumentSymbol", "")),
            name=d.get("name", d.get("instrumentName", "")),
            quantity=qty,
            avg_buy_price=avg,
            current_price=current,
            market_value=round(market_val, 4),
            unrealised_pnl=round(pnl, 4),
            unrealised_pnl_pct=round(pnl_pct, 4),
        )
