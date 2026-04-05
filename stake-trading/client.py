"""
Stake Trading Client — unified entry point.

Usage::

    from client import StakeClient

    client = StakeClient()
    client.login("you@example.com", "yourpassword")

    # Quote
    q = client.market.get_quote("AAPL")
    print(q.last_price, q.change_pct)

    # Portfolio
    eq = client.portfolio.get_equity()
    print(f"Cash: ${eq.cash:,.2f}  Portfolio: ${eq.portfolio_value:,.2f}")

    # Orders
    order = client.orders.market_buy("AAPL", quantity=1)
    print(order)

    # Real-time monitor (polls every 5 s)
    client.monitor.subscribe("AAPL", on_quote=lambda q: print(q))
    client.monitor.add_alert("AAPL", above=230.0, callback=lambda q: print("Alert!"))
    client.monitor.start()
"""

from auth import StakeAuth
from market import MarketData
from orders import OrderManager
from portfolio import Portfolio
from realtime import RealTimeMonitor


class StakeClient:
    """High-level client bundling auth, market data, orders, and monitoring."""

    def __init__(self, poll_interval: float = 5.0):
        self.auth = StakeAuth()
        self.market = MarketData(self.auth)
        self.orders = OrderManager(self.auth)
        self.portfolio = Portfolio(self.auth)
        self.monitor = RealTimeMonitor(self.auth, interval=poll_interval)

    def login(
        self,
        email: str | None = None,
        password: str | None = None,
        otp: str | None = None,
    ) -> None:
        """
        Authenticate with Stake.
        If a saved session exists it is loaded automatically (no credentials needed).
        """
        if self.auth.load_saved_session():
            print("[StakeClient] Loaded saved session.")
            return

        if not email or not password:
            raise ValueError("No saved session found — email and password are required.")

        self.auth.login(email, password, otp)
        print("[StakeClient] Login successful.")

    def logout(self) -> None:
        self.monitor.stop()
        self.auth.logout()
        print("[StakeClient] Logged out.")
