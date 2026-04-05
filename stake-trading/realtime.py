"""
Real-Time Price Monitor
Polls Stake for live quotes and fires callbacks when price/threshold events occur.
"""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from auth import StakeAuth
from market import MarketData, Quote


@dataclass
class PriceAlert:
    symbol: str
    threshold: float
    direction: str          # 'above' or 'below'
    callback: Callable[[Quote], Any]
    triggered: bool = field(default=False, repr=False)


class RealTimeMonitor:
    """
    Polls Stake quotes on a configurable interval and fires callbacks.

    Usage::

        monitor = RealTimeMonitor(auth, interval=5)
        monitor.subscribe("AAPL", on_quote=lambda q: print(q.last_price))
        monitor.add_alert("AAPL", above=220.0, callback=lambda q: print("AAPL hit 220!"))
        monitor.start()
        ...
        monitor.stop()
    """

    def __init__(self, auth: StakeAuth, interval: float = 5.0):
        """
        Args:
            auth:     Authenticated StakeAuth instance.
            interval: Poll interval in seconds (minimum 2 to be API-friendly).
        """
        self._market = MarketData(auth)
        self._interval = max(2.0, interval)
        self._subscriptions: dict[str, list[Callable[[Quote], Any]]] = {}
        self._alerts: list[PriceAlert] = []
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def subscribe(self, symbol: str, on_quote: Callable[[Quote], Any]) -> None:
        """Register a callback that fires every poll cycle for *symbol*."""
        symbol = symbol.upper()
        self._subscriptions.setdefault(symbol, []).append(on_quote)

    def unsubscribe(self, symbol: str) -> None:
        """Remove all callbacks for *symbol*."""
        self._subscriptions.pop(symbol.upper(), None)

    def add_alert(
        self,
        symbol: str,
        callback: Callable[[Quote], Any],
        above: float | None = None,
        below: float | None = None,
    ) -> None:
        """
        Fire *callback* once when the price crosses a threshold.

        Args:
            symbol:   Ticker to watch.
            callback: Called with the Quote when triggered.
            above:    Trigger when price rises above this level.
            below:    Trigger when price falls below this level.
        """
        if above is not None:
            self._alerts.append(PriceAlert(symbol.upper(), above, "above", callback))
            self._subscriptions.setdefault(symbol.upper(), [])  # ensure polled
        if below is not None:
            self._alerts.append(PriceAlert(symbol.upper(), below, "below", callback))
            self._subscriptions.setdefault(symbol.upper(), [])

    def start(self) -> None:
        """Start polling in a background thread."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        print(
            f"[Monitor] Started — watching {list(self._subscriptions)} "
            f"every {self._interval}s"
        )

    def stop(self) -> None:
        """Stop the polling thread."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=self._interval + 2)
        print("[Monitor] Stopped.")

    # ------------------------------------------------------------------ internals

    def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            symbols = list(self._subscriptions)
            if symbols:
                try:
                    quotes = self._market.get_quotes(symbols)
                    quote_map = {q.symbol: q for q in quotes}
                    for symbol, callbacks in list(self._subscriptions.items()):
                        if symbol in quote_map:
                            quote = quote_map[symbol]
                            for cb in callbacks:
                                self._safe_call(cb, quote)
                    self._check_alerts(quote_map)
                except Exception as exc:
                    print(f"[Monitor] Poll error: {exc}")
            self._stop_event.wait(self._interval)

    def _check_alerts(self, quote_map: dict[str, Quote]) -> None:
        for alert in self._alerts:
            if alert.triggered:
                continue
            quote = quote_map.get(alert.symbol)
            if not quote:
                continue
            triggered = (
                alert.direction == "above" and quote.last_price >= alert.threshold
            ) or (
                alert.direction == "below" and quote.last_price <= alert.threshold
            )
            if triggered:
                alert.triggered = True
                self._safe_call(alert.callback, quote)

    @staticmethod
    def _safe_call(cb: Callable, *args: Any) -> None:
        try:
            cb(*args)
        except Exception as exc:
            print(f"[Monitor] Callback error: {exc}")
