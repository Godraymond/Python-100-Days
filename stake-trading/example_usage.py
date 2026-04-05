"""
Example: Stake real-time trading
Run: python example_usage.py
"""

import os
import time

from client import StakeClient

EMAIL = os.getenv("STAKE_EMAIL", "you@example.com")
PASSWORD = os.getenv("STAKE_PASSWORD", "yourpassword")
# Only needed if 2FA is enabled:
OTP = os.getenv("STAKE_OTP")


def main():
    client = StakeClient(poll_interval=5)

    # ── 1. Authenticate ──────────────────────────────────────────────────────
    client.login(EMAIL, PASSWORD, OTP)

    # ── 2. Portfolio snapshot ────────────────────────────────────────────────
    eq = client.portfolio.get_equity()
    print(f"\n=== Equity ===")
    print(f"  Cash:      ${eq.cash:>12,.2f}")
    print(f"  Portfolio: ${eq.portfolio_value:>12,.2f}")
    print(f"  Total:     ${eq.total_equity:>12,.2f}")
    print(f"  Day P&L:   ${eq.day_pnl:>+12,.2f}")

    print("\n=== Positions ===")
    for pos in client.portfolio.get_positions():
        print(
            f"  {pos.symbol:<6} {pos.quantity:>8.4f} shares  "
            f"avg ${pos.avg_buy_price:.2f}  "
            f"now ${pos.current_price:.2f}  "
            f"P&L {pos.unrealised_pnl_pct:+.2f}%"
        )

    # ── 3. Live quote ────────────────────────────────────────────────────────
    q = client.market.get_quote("AAPL")
    print(f"\n=== AAPL Quote ===")
    print(f"  Last:   ${q.last_price:.2f}  ({q.change_pct:+.2f}%)")
    print(f"  High:   ${q.high:.2f}   Low: ${q.low:.2f}   Vol: {q.volume:,}")

    # ── 4. Real-time monitor (non-blocking) ──────────────────────────────────
    def on_quote(quote):
        print(f"  [live] {quote.symbol} ${quote.last_price:.2f} ({quote.change_pct:+.2f}%)")

    client.monitor.subscribe("AAPL", on_quote=on_quote)
    client.monitor.subscribe("TSLA", on_quote=on_quote)

    # Fire once if AAPL crosses $250
    client.monitor.add_alert(
        "AAPL",
        above=250.0,
        callback=lambda q: print(f"  *** AAPL ALERT: touched ${q.last_price:.2f} ***"),
    )

    client.monitor.start()
    print("\nMonitoring for 30 s — Ctrl+C to exit early...")

    try:
        time.sleep(30)
    except KeyboardInterrupt:
        pass

    # ── 5. Place a small market order (COMMENTED OUT — uncomment to trade) ───
    # order = client.orders.market_buy("AAPL", quantity=1)
    # print(f"\nOrder placed: {order}")

    # ── 6. Limit order example ───────────────────────────────────────────────
    # order = client.orders.limit_buy("AAPL", quantity=1, limit_price=180.00)
    # print(f"Limit order: {order}")

    client.logout()


if __name__ == "__main__":
    main()
