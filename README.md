[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/Kodoku05/btc-race-4h-20261129-1500/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/Kodoku05/btc-race-4h-20261129-1500/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

# BTC dip and churn

A deterministic, long-only cbBTC strategy. It buys dips of at least 20 bps below SMA(12) only while price is above SMA(120), then exits at a 200 bps gain or loss from the entry decision close. When no core order is due and 20 bars have passed since the last fill, it cycles roughly 110 USDC to maintain activity. All decisions use integer prices and confirmed fills.

## Local dev grade

Process-driver dev grade: net PnL **+$6.339540 USDC**, 138 filled trades, max drawdown **1.4971227%**, fees **$6.779168 USDC**, and net PnL at 2× fees **−$0.519519 USDC**. Result SHA-256: `eddd3d702a1ac7a6013233f6718d41f44a3641c2e083ef7ac4b3df71ad8e103d`. Two executions matched byte for byte.

## Layout

- `main.py` — strategy and bars-replay protocol entrypoint.
- `vendor/makefun_bars.py` — byte-identical make.fun Python protocol shim.
- `LICENSE` — MIT.

## Run

The grader runs `python3 -P -s /bot/main.py` and supplies newline-delimited `hello`, `batch`, and `done` messages on stdin.
