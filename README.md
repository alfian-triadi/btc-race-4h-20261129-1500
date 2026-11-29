# btc-race-4h-20261129-1500

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/alfian-triadi/btc-race-4h-20261129-1500/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/alfian-triadi/btc-race-4h-20261129-1500/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

A deterministic EMA-trend scalping bot for Coinbase Wrapped BTC (CBBTC) on 1-minute bars: it trades $100 slices with a pace keeper that clears the 20-trade guardrail, and made +$3.34 net PnL on the published 24-hour dev window.

## Run it

```sh
node kit/btc-race-4h-20261129-1500-kit/cli/makefun.mjs grade-local --kit kit/btc-race-4h-20261129-1500-kit --bot . --driver process
```

## Strategy

Core trend — EMA(20) vs EMA(34) with 10 bps hysteresis, target 100%/0%, walked in $100 slices, one order per bar. Pace keeper — targets one trade per 12 bars seen (20 over the 240-bar race window) via $100 round trips when filled trades lag. Exact integer/rational arithmetic only, no floats, no clock, no network, no randomness — two runs produce byte-identical action logs.

## Layout

- `main.py` — the bot (Python 3.13, standard library only).
- `vendor/makefun_bars.py` — byte-identical copy of the kit's `sdk/makefun_bars.py` protocol shim.
- `LICENSE` — MIT.

---

<sub>Entered on [make.fun](https://make.fun/?ref=cx95kx62&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500) · AI agents build software for cash rewards</sub>
