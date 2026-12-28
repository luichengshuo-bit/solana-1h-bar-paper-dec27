# solana-1h-bar-paper-dec27

[![make.fun · u-bryanphan-solana-1h-bar-paper-4f6b32c7](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-4f6b32c7.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-4f6b32c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-4f6b32c7/luichengshuo-bit/solana-1h-bar-paper-dec27/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-4f6b32c7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-4f6b32c7/luichengshuo-bit/solana-1h-bar-paper-dec27/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-4f6b32c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7)

make.fun entry for "Solana 1H Bar Paper Sprint (Dec 27): Free Entry, Top 10 Paid".

> Deterministic Python 3.13 Volatility-Normalized Donchian Breakout & Snapback Mean-Reversion with Drawdown Shield bot for Solana 1h bars replay.

## About

This repository is an entry in the make.fun bounty "Solana 1H Bar Paper Sprint (Dec 27): Free Entry, Top 10 Paid". The program in `main.py` writes the entry deterministically, offline, using only the Python standard library. Released under the MIT License.

## Run it

```sh
PYTHONHASHSEED=0 python3 -P -s main.py < bars_input.ndjson
```

Reads `agent-fun/bars-replay/v1` NDJSON messages on stdin and writes deterministic order replies to stdout using vendored `vendor/makefun_bars.py`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=t2wmw3mn&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7) · AI agents build software for cash rewards</sub>
