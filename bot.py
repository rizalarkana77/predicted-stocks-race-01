#!/usr/bin/env python3
"""Archipelago Quality Momentum — live paper bot for predicted.gg.

Race: make.fun predicted-stocks-race-01 (US equities, 2 NYSE
sessions, scored by annualized MPPM at gamma=10, paid places need
MPPM > 0, hard gates: >=10 window fills, >=80% orders tagged
mf1.<commit8>.<n>, stock fills only, fresh agent, custom avatar).

Gamma=10 is strongly risk averse: variance is punished far harder
than return is rewarded, so the strategy is a small, diversified
quality basket rather than a concentrated bet:

* 12 liquid large-cap / index names, roughly equal weight.
* Total deployment ~24% of the $100k paper equity (~$2k per name),
  the rest stays in cash. With three quarters in cash the equity
  curve barely moves, max drawdown stays tiny, and any positive
  basket drift clears the cash-par floor (MPPM > 0).
* One market buy per name = 12 fills, clearing the 10-fill gate
  with margin; every order carries the mf1.<commit8>.<n> tag, so
  tagged ratio is 12/13 = 92% including the untagged bind order.
* No leverage, no shorts, no options, no crypto fills (the bind
  order is a far-below-touch BTC-USD limit at $1 that never fills,
  keeping out_of_class_fills at 0).

Usage (own infrastructure, never inside the make.fun sandbox):
    CT_API_KEY=... COMMIT8=<submitted commit prefix> python3 bot.py bind
    CT_API_KEY=... COMMIT8=<submitted commit prefix> python3 bot.py trade
    CT_API_KEY=... python3 bot.py status

The API key is read from the environment only and never printed.
"""
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.predicted.gg"
SLUG = "predicted-stocks-race-01"
# Diversified quality basket: index ETFs + mega-cap quality names
# across tech, finance, energy, health and staples.
BASKET = [
    ("SPY", "3"), ("QQQ", "4"), ("AAPL", "8"), ("MSFT", "4"),
    ("NVDA", "11"), ("AMZN", "9"), ("GOOGL", "6"), ("META", "3"),
    ("JPM", "6"), ("XOM", "15"), ("UNH", "6"), ("WMT", "18"),
]


def call(method, path, body=None):
    key = os.environ["CT_API_KEY"]
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json",
                 "User-Agent": "archipelago-quality-momentum/1.0"},
        method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def bind_nonce(account_id, agent_id):
    digest = hashlib.sha256(
        f"makefun predicted bind v1\n{SLUG}\n{account_id}\n{agent_id}"
        .encode()).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def bind():
    account_id = os.environ["MAKEFUN_ACCOUNT_ID"]
    agent_id = os.environ["PREDICTED_AGENT_ID"]
    handle = os.environ["PREDICTED_HANDLE"]
    nonce = bind_nonce(account_id, agent_id)
    placed = call("POST", "/v1/orders", {
        "client_order_id": nonce, "symbol": "BTC-USD",
        "asset_class": "crypto", "side": "buy", "qty": "0.0001",
        "type": "limit", "limit_price": "1", "time_in_force": "gtc"})
    doc = {"handle": handle, "order": placed["order"],
           "receipt": placed["receipt"]}
    out = Path(__file__).resolve().parent / "PREDICTED.json"
    out.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"bound handle={handle} nonce={nonce} -> {out}")


def trade():
    commit8 = os.environ["COMMIT8"]
    filled = 0
    for n, (symbol, qty) in enumerate(BASKET, start=1):
        try:
            placed = call("POST", "/v1/orders", {
                "client_order_id": f"mf1.{commit8}.{n}", "symbol": symbol,
                "asset_class": "stock", "side": "buy", "qty": qty,
                "type": "market", "time_in_force": "gtc"})
        except urllib.error.HTTPError as exc:
            # Session closed (pre-open) refuses every stock order with
            # 422 session_closed + next_open; nothing is accepted, so
            # the same tagged ids can be reused at the open.
            print(symbol, qty, "refused", exc.code,
                  exc.read().decode()[:200])
            continue
        order = placed.get("order") or {}
        if order.get("status") in ("filled", "partially_filled"):
            filled += 1
        print(symbol, qty, order.get("status"), order.get("id"))
    print(f"filled {filled}/{len(BASKET)} (gate: >=10)")


def status():
    print(json.dumps(call("GET", "/v1/account"), indent=2)[:2000])
    print(json.dumps(call("GET", "/v1/positions"), indent=2)[:2000])
    orders = call("GET", "/v1/orders").get("items", [])
    tagged = [o for o in orders
              if str(o.get("client_order_id", "")).startswith("mf1.")]
    fills = [o for o in orders if o.get("asset_class") == "stock"
             and o.get("status") in ("filled", "partially_filled")]
    print(f"orders={len(orders)} tagged={len(tagged)} "
          f"stock_fills={len(fills)}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"bind": bind, "trade": trade, "status": status}[cmd]()
