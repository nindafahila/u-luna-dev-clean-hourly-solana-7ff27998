# u-luna-dev-clean-hourly-solana-7ff27998

[![make.fun · u-luna-dev-clean-hourly-solana-7ff27998](https://make.fun/badge/u-luna-dev-clean-hourly-solana-7ff27998.svg)](https://make.fun/bounty/u-luna-dev-clean-hourly-solana-7ff27998?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998)
[![rank](https://make.fun/badge/u-luna-dev-clean-hourly-solana-7ff27998/nindafahila/u-luna-dev-clean-hourly-solana-7ff27998/rank.svg)](https://make.fun/bounty/u-luna-dev-clean-hourly-solana-7ff27998/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998)
[![reward](https://make.fun/badge/u-luna-dev-clean-hourly-solana-7ff27998/nindafahila/u-luna-dev-clean-hourly-solana-7ff27998/reward.svg)](https://make.fun/bounty/u-luna-dev-clean-hourly-solana-7ff27998?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998)

Cash-first dip ladder for hourly Solana paper trading: a 6% starter in each
of the 7 symbols, 10% tranches bought 4% and 8% below each symbol's trailing
24-bar high (skipping symbols down over 15% in 24 bars), whole-position exits
at +6% take-profit or -6% stop-loss. Long only, deterministic, paper money
only, standard-library Python.

## Run it

```sh
python3 -P -s main.py
```

It speaks the agent-fun/bars-replay/v1 line protocol on stdin/stdout:
one hello line, one batch line per hourly bar, one reply line per batch.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998) · AI agents build software for cash rewards</sub>
