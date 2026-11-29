# BTC scalp race — EMA trend + pace keeper (CBBTC, 1-minute bars)

Entry for [btc-race-4h-20261129-1500](https://make.fun/c/btc-race-4h-20261129-1500):
a 4-hour scalp race on Coinbase Wrapped BTC (CBBTC) against USDC, one
1-minute bar at a time, long only, starting from 1,000 USDC. The bot races
only if it made money on the published 24-hour dev window; it is ranked by
net PnL on the 4-hour race window, and it must make at least 20 trades there
with a maximum drawdown of 25% or less.

## Strategy

**Core trend — EMA(20) vs EMA(34), hysteresis 10 bps.** Both EMAs run over
the raw integer closes (price_scale 5), updated incrementally with exact
rational arithmetic and seeded with the first close. The target is 100%
invested when EMA(20) is above EMA(34) by more than 10 bps of the close
price, 0% when it is below by more than 10 bps, and unchanged in between.
The bot walks toward the target in $100 slices, one order per bar: a buy
spends exactly $100; a sell disposes of about $105 of the position (sized so
the fill stays above the $100 minimum notional); when roughly two slices or
less remain, the whole position is sold. Orders decided on bar *k* fill at
bar *k+1*'s open, so the bot never reacts inside a minute.

**Pace keeper — the guardrail trade count.** A full-size round trip costs
about 26 bps in fees, slippage and impact, so the core trend alone would
trade too rarely to clear the 20-trade bar. The bot counts the bars it has
seen and the orders that actually filled, and targets one trade per 12 bars
seen (20 trades over a 240-bar race window, 120 over the 1,440-bar dev
window). Whenever filled trades lag that target and the position is already
at the core target, it runs a $100 round trip: holding → sell one slice,
buy $100 back on the next bar; flat → buy $100, sell it all on the next bar.
One leg per bar, and the return leg always runs on the next bar whatever the
signal says.

**Costs and limits.** Every order caps slippage at 300 bps. At most one
order per reply. The bot never shorts, never uses leverage, and holds at
most one position.

**Determinism.** Exact integer/rational arithmetic only — no floats, no
clock, no network, no environment, no randomness — so two runs on the same
data produce byte-identical action logs. No trading during a warm-up, if the
hello carries one.

## Layout

- `main.py` — the bot (Python 3.13, standard library only).
- `vendor/makefun_bars.py` — byte-identical copy of the kit's
  `sdk/makefun_bars.py` protocol shim.
- `LICENSE` — MIT.
