"""Clean hourly Solana paper bot: a cash-first dip ladder (bars-replay/v1).

Paper money only, long only, fully deterministic (no clock, environment or
randomness). The 72-hour final window is short and hourly crypto bars mean
-revert more often than they trend cleanly, so this bot keeps most of its
powder dry and buys weakness in tranches instead of chasing strength:

- First tradable bar: a 6%-of-equity starter in every priced symbol (about
  42% invested over the 7-symbol universe), so a straight-up window is not
  missed entirely while the rest stays in cash for dips.
- Dip ladder: when a symbol's close sits 4% below its trailing 24-bar high,
  buy a 10%-of-equity tranche; at 8% below, buy a second tranche. Each
  level fires once until the ladder resets, buys of one symbol are at
  least 4 bars apart, no symbol passes a 24% target weight (under the
  harness 25% cap), and a symbol down more than 15% over 24 bars is left
  alone (a falling knife, not a dip).
- Exits: sell the whole position at +6% over cost (take the bounce) or
  -6% under cost (the dip thesis failed). A 3% rise over 6 bars resets
  the ladder so a later pullback can be bought again.

Orders decided on bar k fill at bar k+1's open with the harness fee,
slippage and pool-impact model, so churn is kept low: at most two ladder
tranches per symbol per dip, and exits are whole-position.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

STARTER_WEIGHT = 0.06      # first bar, per symbol
TRANCHE_WEIGHT = 0.10      # each dip-ladder tranche, of equity
MAX_WEIGHT = 0.24          # per-symbol ceiling, under the 25% harness cap
DIP_LEVELS = (-0.04, -0.08)  # drawdown from the 24-bar high for tranche 1 / 2
LOOKBACK = 24              # bars for the trailing high and the trend guard
TREND_FLOOR = -0.15        # skip a symbol down more than this over LOOKBACK
TAKE_PROFIT = 1.06         # sell all at +6% over cost
STOP_LOSS = 0.94           # sell all at -6% under cost
RESET_RISE = 0.03          # a 3% rise over 6 bars re-arms the ladder
BUY_GAP_BARS = 4           # minimum bars between ladder buys of one symbol
MIN_TRADE_USD = 80         # ignore dust-sized tranches (fee drag)
BUY_SLIPPAGE_BPS = 300
SELL_SLIPPAGE_BPS = 500    # exits matter more than entries


class DipLadder:
    def __init__(self):
        self.closes = {}     # symbol -> [close, ...] in batch order
        self.ladder = {}     # symbol -> highest dip level already bought
        self.last_buy = {}   # symbol -> seq of its last ladder buy
        self.started = False

    def on_batch(self, state, batch):
        symbols = [entry["symbol"] for entry in state.hello["symbols"]]
        for symbol in symbols:
            close = state.close(symbol)
            if close is not None:
                self.closes.setdefault(symbol, []).append(close)
        if state.warming_up:
            return []

        equity = state.equity
        if equity <= 0:
            return []
        quote_scale = 10 ** state.hello["capital"]["quote_scale"]
        min_notional = max(int(state.hello["fees"]["min_notional_quote_units"]),
                           MIN_TRADE_USD * quote_scale)
        orders = []
        cash_left = state.cash

        if not self.started:
            self.started = True
            for symbol in symbols:
                if state.close(symbol) is None:
                    continue
                spend = min(int(STARTER_WEIGHT * equity), cash_left,
                            state.weight_room(symbol))
                if spend >= min_notional:
                    orders.append({"side": "buy", "symbol": symbol,
                                   "notional_quote_units": spend,
                                   "max_slippage_bps": BUY_SLIPPAGE_BPS})
                    cash_left -= spend
            return orders[:state.hello["caps"]["max_orders_per_bar"]]

        for symbol in symbols:
            held = state.positions.get(symbol)
            value = state.value(symbol, held.qty) if held and held.qty > 0 else 0
            if held and held.qty > 0 and held.cost > 0:
                if value >= TAKE_PROFIT * held.cost or value <= STOP_LOSS * held.cost:
                    orders.append({"side": "sell", "symbol": symbol, "qty": held.qty,
                                   "max_slippage_bps": SELL_SLIPPAGE_BPS})
                    self.ladder[symbol] = 0
                    continue

            history = self.closes.get(symbol, [])
            if len(history) >= LOOKBACK + 1 and history[-1] > 0:
                close = history[-1]
                trailing_high = max(history[-LOOKBACK - 1:-1])
                if trailing_high <= 0 or history[-LOOKBACK - 1] <= 0:
                    continue
                drawdown = close / trailing_high - 1.0
                trend = close / history[-LOOKBACK - 1] - 1.0
                level = 0
                for index, threshold in enumerate(DIP_LEVELS, start=1):
                    if drawdown <= threshold:
                        level = index
                gap_ok = state.seq - self.last_buy.get(symbol, -10 ** 9) >= BUY_GAP_BARS
                if (level > self.ladder.get(symbol, 0) and gap_ok
                        and trend > TREND_FLOOR and value < MAX_WEIGHT * equity):
                    spend = min(int(TRANCHE_WEIGHT * equity), cash_left,
                                int(MAX_WEIGHT * equity) - value,
                                state.weight_room(symbol))
                    if spend >= min_notional:
                        orders.append({"side": "buy", "symbol": symbol,
                                       "notional_quote_units": spend,
                                       "max_slippage_bps": BUY_SLIPPAGE_BPS})
                        cash_left -= spend
                        self.last_buy[symbol] = state.seq
                        self.ladder[symbol] = level

            if len(history) >= 7 and history[-1] / history[-7] - 1.0 > RESET_RISE:
                self.ladder[symbol] = 0

        return orders[:state.hello["caps"]["max_orders_per_bar"]]


_strategy = DipLadder()


def on_batch(state, batch):
    return _strategy.on_batch(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
