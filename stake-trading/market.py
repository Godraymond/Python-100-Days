"""
Stake Market Data
Real-time quotes, instrument search, and market status.
"""

from dataclasses import dataclass
from typing import Any

from auth import STAKE_API_BASE, StakeAuth


@dataclass
class Quote:
    symbol: str
    name: str
    last_price: float
    open_price: float
    high: float
    low: float
    volume: int
    market_cap: float | None
    change: float          # absolute price change
    change_pct: float      # percentage change


@dataclass
class Instrument:
    symbol: str
    name: str
    instrument_id: str
    exchange: str


class MarketData:
    def __init__(self, auth: StakeAuth):
        self._auth = auth

    def get_quote(self, symbol: str) -> Quote:
        """Fetch the latest quote for a ticker symbol (e.g. 'AAPL')."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/instruments/{symbol.upper()}/quote",
            timeout=10,
        )
        resp.raise_for_status()
        d = resp.json()
        return self._parse_quote(d)

    def get_quotes(self, symbols: list[str]) -> list[Quote]:
        """Batch-fetch quotes for multiple symbols."""
        resp = self._auth.http.post(
            f"{STAKE_API_BASE}/instruments/quotes",
            json={"symbols": [s.upper() for s in symbols]},
            timeout=10,
        )
        resp.raise_for_status()
        return [self._parse_quote(d) for d in resp.json()]

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Search for instruments by name or ticker."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/instruments/search",
            params={"q": query, "limit": limit},
            timeout=10,
        )
        resp.raise_for_status()
        return [self._parse_instrument(d) for d in resp.json().get("results", [])]

    def get_instrument(self, symbol: str) -> dict[str, Any]:
        """Return full instrument metadata for a symbol."""
        resp = self._auth.http.get(
            f"{STAKE_API_BASE}/instruments/{symbol.upper()}",
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _parse_quote(d: dict) -> Quote:
        last = float(d.get("lastTradePrice", d.get("price", 0)))
        open_ = float(d.get("openPrice", 0))
        return Quote(
            symbol=d.get("symbol", ""),
            name=d.get("name", d.get("instrumentName", "")),
            last_price=last,
            open_price=open_,
            high=float(d.get("highPrice", 0)),
            low=float(d.get("lowPrice", 0)),
            volume=int(d.get("volume", 0)),
            market_cap=float(d["marketCap"]) if d.get("marketCap") else None,
            change=round(last - open_, 4),
            change_pct=round((last - open_) / open_ * 100, 4) if open_ else 0.0,
        )

    @staticmethod
    def _parse_instrument(d: dict) -> Instrument:
        return Instrument(
            symbol=d.get("symbol", ""),
            name=d.get("name", ""),
            instrument_id=str(d.get("id", "")),
            exchange=d.get("exchangeCode", ""),
        )
