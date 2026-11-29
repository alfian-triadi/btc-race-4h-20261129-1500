"""BTC scalp race bot: EMA(20)/EMA(34) trend + pace keeper, CBBTC long only.

Protocol: agent-fun/bars-replay/v1, via the vendored shim (sdk/makefun_bars.py,
byte-identical copy under vendor/). Python 3.13 stdlib only.

Strategy
--------
* One asset, CBBTC. Start 1,000 USDC, long only, at most one position.
* Core trend: EMA(20) vs EMA(34) over the raw integer closes (price_scale 5),
  computed incrementally with exact rational arithmetic (fractions.Fraction),
  seeded with the first close. Hysteresis of 10 bps of the close price:
  target 100% when EMA20 > EMA34 + 10 bps, target 0% when EMA20 < EMA34
  - 10 bps, otherwise the previous target is kept.
* The bot moves toward the target in $100 slices, one order per bar:
  a buy spends exactly 100,000,000 quote units ($100); a sell disposes of
  ~$105 of the position (qty = 105,000,000 * 10**7 // close_raw, so the fill
  stays above the $100 minimum notional even if the next open dips a bit).
  When what is left is worth about two slices or less, the whole position
  is sold instead.
* Pace keeper: the bot counts the bars it has seen and the orders that have
  actually filled (from each batch's fills). Its trade target is
  bars_seen // 12, which is 20 trades over a 240-bar race window and 120
  over the 1,440-bar dev window -- the guardrail needs at least 20 trades.
  When filled trades lag the target and the position is already at the core
  target, the bot does a $100 round trip: if it holds, it sells one slice
  and buys $100 back on the next bar; if it is flat, it buys $100 and sells
  it all on the next bar. One leg per bar; the return leg runs on the next
  bar whatever the signal says.
* max_slippage_bps is 300 on every order. At most one order per reply.
* Fully deterministic: exact integer/rational arithmetic only, no clock,
  no network, no environment, no randomness. Orders decided on bar k fill
  at bar k+1's open. No trading during a warm-up, if the hello carries one.
"""

import os
import sys
from fractions import Fraction

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
BUY_NOTIONAL = 100_000_000    # $100, in quote units (USDC, 6 decimals)
SELL_NOTIONAL = 105_000_000   # ~$105 target value for a sell slice
SELL_ALL_BELOW = 2 * SELL_NOTIONAL  # sell everything when <= ~2 slices remain
MAX_SLIPPAGE_BPS = 300
FAST_SPAN = 20
SLOW_SPAN = 34
HYST_BPS = 10
PACE_BARS = 12  # one target trade per 12 bars seen


class Bot:
    def __init__(self):
        self.ema_fast = None  # Fraction, seeded with the first close
        self.ema_slow = None
        self.target = 0       # 0 = flat, 1 = fully invested
        self.bars_seen = 0
        self.filled = 0       # orders filled so far (from batch fills)
        self.pending_leg = None  # "buy" | "sell": return leg of a pace round trip

    def _step_ema(self, ema, span, close):
        if ema is None:
            return Fraction(close)
        return ema + Fraction(2, span + 1) * (close - ema)

    def _sell_slice_qty(self, state, close):
        """Qty worth ~$105 at the close, capped at the held quantity."""
        held = state.positions.get(SYMBOL)
        if held is None or held.qty <= 0:
            return 0
        qty = SELL_NOTIONAL * 10**7 // close
        if qty <= 0:
            return held.qty
        return qty if qty < held.qty else held.qty

    def _buy(self):
        return {"side": "buy", "symbol": SYMBOL,
                "notional_quote_units": BUY_NOTIONAL,
                "max_slippage_bps": MAX_SLIPPAGE_BPS}

    def _sell(self, qty):
        return {"side": "sell", "symbol": SYMBOL, "qty": qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS}

    def on_batch(self, state, batch):
        for fill in batch.get("fills", []):
            if fill.get("status") == "filled":
                self.filled += 1

        bar = None
        for b in batch.get("bars", []):
            if b.get("symbol") == SYMBOL:
                bar = b
                break
        if bar is None:
            return []
        self.bars_seen += 1
        close = int(bar["c"])

        self.ema_fast = self._step_ema(self.ema_fast, FAST_SPAN, close)
        self.ema_slow = self._step_ema(self.ema_slow, SLOW_SPAN, close)

        if state.warming_up:
            return []

        # Return leg of a pace round trip: runs on the next bar, whatever
        # the signal says.
        if self.pending_leg == "buy":
            self.pending_leg = None
            if state.cash >= BUY_NOTIONAL:
                return [self._buy()]
            return []
        if self.pending_leg == "sell":
            self.pending_leg = None
            held = state.positions.get(SYMBOL)
            if held is not None and held.qty > 0:
                return [self._sell(held.qty)]
            return []

        # Core trend target, with 10 bps hysteresis on the close price.
        gap = self.ema_fast - self.ema_slow
        thresh = Fraction(close * HYST_BPS, 10_000)
        if gap > thresh:
            self.target = 1
        elif gap < -thresh:
            self.target = 0

        held = state.positions.get(SYMBOL)
        held_qty = held.qty if held is not None else 0

        # Core move toward the target, one $100 slice per bar.
        if self.target == 1:
            if state.cash >= BUY_NOTIONAL:
                return [self._buy()]
        else:
            if held_qty > 0:
                value = state.value(SYMBOL, held_qty)
                if value <= SELL_ALL_BELOW:
                    return [self._sell(held_qty)]
                qty = self._sell_slice_qty(state, close)
                if qty > 0:
                    return [self._sell(qty)]

        # Pace keeper: only when the core sent nothing, i.e. the position
        # is already at the core target.
        if self.filled < self.bars_seen // PACE_BARS:
            if held_qty > 0:
                value = state.value(SYMBOL, held_qty)
                if value <= SELL_ALL_BELOW:
                    self.pending_leg = "buy"
                    return [self._sell(held_qty)]
                qty = self._sell_slice_qty(state, close)
                if qty > 0:
                    self.pending_leg = "buy"
                    return [self._sell(qty)]
            elif state.cash >= BUY_NOTIONAL:
                self.pending_leg = "sell"
                return [self._buy()]

        return []


makefun_bars.run(Bot().on_batch)
