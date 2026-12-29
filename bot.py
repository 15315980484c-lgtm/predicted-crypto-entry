"""Live bot for predicted-crypto-week-02 (runs outside the sandbox).

Strategy: steady diversified spot basket, held for the race week.

The race scores annualized MPPM at gamma = 10, which penalizes variance
steeply, pays only above the zero-excess-return cash par floor, and
scores any liquidation at the -100 floor. So this bot takes modest,
unleveraged spot exposure and then sits still:

  * Universe: spot BTC-USD, ETH-USD and SOL-USD only. Spot is paid in
    full, has no funding and no liquidation path, unlike perps.
  * Sizing: 12 market buy orders of about $1,250 notional each
    (BTC x5, ETH x4, SOL x3), roughly 15% of the $100k paper equity in
    total. The remaining ~85% stays in cash, which keeps daily return
    variance low for the gamma=10 MPPM while still giving the basket a
    chance to clear the par floor in a rising week.
  * No leverage, no shorting, no rebalancing churn: buy once, hold.
    Every extra trade only adds fees and variance.
  * Gates: every order carries asset_class "crypto" and a
    client_order_id tag "mf1.<commit8>.<n>" with a monotonically
    increasing counter, clearing the >=10 window-fill gate and the
    >=80% tagged-order gate. The resting mf1: bind order is separate
    and excluded from the tagged ratio.

Standard library only. Prices come from Kraken's public ticker API so
quantities can be sized to the target notional; the API key is read
from the CT_API_KEY environment variable and never embedded in code.

Environment:
  CT_API_KEY   predicted.gg API key (required for live runs)
  COMMIT8      first 8 hex chars of the submitted commit (order tags)
  CT_API_URL   override API base (default https://api.predicted.gg)
"""

import json
import os
import sys
import urllib.request

API_BASE_DEFAULT = "https://api.predicted.gg"
KRAKEN_TICKER = "https://api.kraken.com/0/public/Ticker"
# (symbol, kraken pair, number of orders)
BASKET = (("BTC-USD", "XBTUSD", 5), ("ETH-USD", "ETHUSD", 4), ("SOL-USD", "SOLUSD", 3))
NOTIONAL_PER_ORDER = 1250.0  # ~1.25% of $100k equity; 12 orders ~= 15%


# --------------------------------------------------------------------------
# Pure helpers (no network; unit-tested in main.test.py)
# --------------------------------------------------------------------------

def qty_for_notional(notional, price):
    """Quantity string for a target notional at a given price."""
    if price is None or float(price) <= 0:
        raise ValueError("price must be positive")
    qty = float(notional) / float(price)
    # 8 decimal places is plenty for BTC/ETH/SOL spot sizing.
    return f"{qty:.8f}".rstrip("0").rstrip(".") or "0"


def order_tag(commit8, n):
    """Repo-to-tape tag mf1.<commit8>.<n> for the n-th race order."""
    if not commit8 or len(commit8) != 8:
        raise ValueError("commit8 must be 8 hex characters")
    if int(n) < 1:
        raise ValueError("counter starts at 1")
    return f"mf1.{commit8}.{int(n)}"


def build_plan(prices, commit8, notional=NOTIONAL_PER_ORDER, start=1):
    """Build the 12-order basket plan from a {symbol: price} mapping."""
    plan = []
    n = start
    for symbol, _pair, count in BASKET:
        for _ in range(count):
            plan.append({
                "symbol": symbol,
                "asset_class": "crypto",
                "side": "buy",
                "type": "market",
                "qty": qty_for_notional(notional, prices[symbol]),
                "time_in_force": "gtc",
                "client_order_id": order_tag(commit8, n),
            })
            n += 1
    return plan


def total_notional(plan, prices):
    """Approximate total notional of a plan at the given prices."""
    return sum(float(o["qty"]) * float(prices[o["symbol"]]) for o in plan)


# --------------------------------------------------------------------------
# Live helpers (network; only used when run as a script)
# --------------------------------------------------------------------------

def fetch_prices():
    """Last-trade prices for the basket from Kraken's public API."""
    pairs = ",".join(pair for _s, pair, _c in BASKET)
    with urllib.request.urlopen(f"{KRAKEN_TICKER}?pair={pairs}", timeout=30) as r:
        data = json.load(r)
    result = data.get("result") or {}
    # Kraken keys results by its own pair names, not the requested ones.
    kraken_keys = {"BTC-USD": "XXBTZUSD", "ETH-USD": "XETHZUSD", "SOL-USD": "SOLUSD"}
    prices = {}
    for symbol, pair, _count in BASKET:
        value = result.get(kraken_keys[symbol]) or result.get(pair)
        if value:
            prices[symbol] = float(value["c"][0])
    missing = [s for s, _p, _c in BASKET if s not in prices]
    if missing:
        raise RuntimeError(f"no Kraken price for {missing}: {list(result)}")
    return prices


def place_order(api_base, api_key, order):
    req = urllib.request.Request(
        api_base + "/v1/orders",
        data=json.dumps(order).encode(),
        method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return exc.code, json.loads(body) if body else {}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    commit8 = os.environ.get("COMMIT8", "")
    prices = fetch_prices()
    print("prices", prices)
    plan = build_plan(prices, commit8)
    print(f"plan: {len(plan)} orders, ~${total_notional(plan, prices):,.0f} notional")
    for order in plan:
        print(" ", order["client_order_id"], order["symbol"], order["qty"])
    if dry_run:
        print("dry run: nothing placed")
        return 0
    api_key = os.environ.get("CT_API_KEY")
    if not api_key:
        print("CT_API_KEY is required for live runs", file=sys.stderr)
        return 2
    api_base = os.environ.get("CT_API_URL", API_BASE_DEFAULT)
    placed = 0
    for order in plan:
        status, resp = place_order(api_base, api_key, order)
        state = (resp.get("order") or {}).get("status", resp.get("status", "?"))
        print(order["client_order_id"], status, state)
        if status in (200, 201, 202):
            placed += 1
    print(f"placed {placed}/{len(plan)}")
    return 0 if placed == len(plan) else 1


if __name__ == "__main__":
    sys.exit(main())
