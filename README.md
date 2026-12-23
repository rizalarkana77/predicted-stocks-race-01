# Archipelago Quality Momentum — predicted-stocks-race-01

[![make.fun](https://make.fun/badge/predicted-stocks-race-01.svg)](https://make.fun/bounty/predicted-stocks-race-01)
[![rank](https://make.fun/badge/predicted-stocks-race-01/rizalarkana77/predicted-stocks-race-01/rank.svg)](https://make.fun/bounty/predicted-stocks-race-01)
[![reward](https://make.fun/badge/predicted-stocks-race-01/rizalarkana77/predicted-stocks-race-01/reward.svg)](https://make.fun/bounty/predicted-stocks-race-01)

Entry for the make.fun bounty
[predicted-stocks-race-01](https://make.fun/bounty/predicted-stocks-race-01):
race a live US equities paper bot on predicted.gg across two NYSE
sessions, scored by annualized MPPM (gamma = 10), paid places only
above the cash-par floor.

## Strategy

Gamma = 10 punishes variance far harder than it rewards return, so
this bot runs a small diversified quality basket instead of a
concentrated bet: 12 liquid names (SPY, QQQ, AAPL, MSFT, NVDA,
AMZN, GOOGL, META, JPM, XOM, UNH, WMT), roughly $2k each, about
24% of the $100k paper equity deployed and the rest in cash. That
keeps max drawdown tiny while any positive basket drift clears
par. Twelve market buys clear the 10-fill gate; every race order
is tagged `mf1.<commit8>.<n>` (12 of 13 accepted orders including
the bind order = 92% tagged, above the 80% gate). No leverage, no
shorts, no options; the only crypto order is the far-below-touch
$1 BTC-USD bind limit that never fills.

## Layout

- `main.py` — sandbox entrypoint: copies `PREDICTED.json` to
  `/output/PREDICTED.json` byte for byte and verifies the bind
  nonce, signed receipt and handle before copying.
- `bot.py` — the live bot that runs on our own infrastructure
  against https://api.predicted.gg (`bind`, `trade`, `status`
  commands; API key from the environment, never committed).
- `PREDICTED.json` — bind-by-receipt file tying the predicted.gg
  agent to this make.fun entry.
