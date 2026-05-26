# BTC Pure Momentum — FAILED PRELIM

**Date shelved**: 2026-05-18
**Source files**: `momentum_test.py`
**Cross-ref**: `Compendium_BTC_Backtest_Results.docx` (52-week high proximity, Tier 2)

---

## Hypothesis

First non-contrarian test in this session. After multiple contrarian z-extreme failures, try the opposite paradigm: pure price momentum. Three mechanism classes:

- **52-week high proximity** — BTC continuation when near psychological highs
- **MA crossover** — golden cross (50d/200d) and faster (20d/50d)
- **TSMOM (Moskowitz et al. 2012)** — long while signed N-day return > 0

## Implementation

- Price-only signals from BTC futures minute data (no IV, FR, dealer data)
- Sample: 2019-07-19 → 2026-04-01 (~7 years, longest of any session test)
- Costs: 8 bps/side
- Two exit types: trigger-then-N-day-hold (proximity) and regime-while-true (crossover/TSMOM)
- 6 main variants + 12-cell V1 sensitivity = 18 effective configs

## Results

| Variant | Trades | CAGR | Sharpe | MaxDD | t | H2/H1 | Notes |
|---|---|---|---|---|---|---|---|
| V1 prox≥0.95, hold 21d | 25 | 18.8% | 0.55 | −24.5% | 1.43 | 2.33× | Trade count too low |
| V1 prox≥0.98, hold 21d | 26 | **36.2%** | **0.81** | **−24.9%** | 1.96 | 0.14× | Best by Sharpe; trades too few |
| V2a golden cross 50/200 | 8 | 30.7% | 0.43 | −35.0% | 1.07 | 0.38× | Sample too small |
| V2b fast cross 20/50 | 28 | 32.8% | 0.42 | −44.5% | 1.10 | 0.29× | |
| V3a TSMOM 30d > 0 | 98 | **53.4%** | 0.62 | −34.8% | 1.65 | 0.30× | Highest CAGR; MaxDD fails |
| V3b TSMOM 90d > 0 | 40 | 39.9% | 0.47 | −45.9% | 1.13 | 0.48× | |

Benchmarks:
- B&H over same window: Sharpe 0.68, CAGR 32.3%
- Fear Flush v2 (this engine, same window): Sharpe 0.74, CAGR 27%

## Why it failed

1. **No variant clears HLZ.** Best t-stat = 1.96 (V1 prox≥0.98), well below 3.0.
2. **B&H dominates most variants.** B&H Sharpe (0.68) beats every momentum variant except V1 prox≥0.98 (0.81). For CAGR, only V3a TSMOM beats B&H — but at the cost of −35% drawdown vs B&H's worse one. Risk-adjusted, none are clearly better.
3. **OOS is brutal.** V3a TSMOM 30d: IS Sharpe 0.70 → OOS Sharpe **−2.55**. V1 prox≥0.98: IS 0.88 → OOS −0.05. The last 12 months were specifically hostile to trend signals (BTC chop punishes trend-followers).
4. **MaxDD bar fails universally** for regime-style trend strategies. MA crossovers and TSMOM ride down trends to the reversal cross, producing −35% to −46% drawdowns by construction.
5. **Trade count fails for trigger-style variants.** The 21-day hold concentrates trades and produces only ~25 entries over 7 years — not enough for stable t-stat estimation.

## What we learned

Pure momentum on BTC mostly *is* buy-and-hold with extra steps. Trend filters reduce time-in-market (good for Sharpe per unit risk) but introduce timing-error losses on entry/exit (bad). Net result is approximately a wash with B&H. **None of the variants offered a clean way to systematically beat B&H on a risk-adjusted basis.**

The compendium's prior Tier-2 result for 52-week high proximity (Sharpe 0.82-0.87) replicated cleanly here (V1 prox≥0.98: Sharpe 0.81) — but neither clears the Prelim Guide threshold because the trade count is too low and t-stat too weak.

See `Learnings.md` for the cross-strategy synthesis.

## What would need to change to revisit

- **Multi-asset momentum portfolio** (BTC + ETH + alts, vol-scaled) — Moskowitz academic version. May produce better risk-adjusted performance via diversification.
- **Regime-conditional momentum** (only enter when realized vol is in a specific bucket) — would address the MaxDD weakness.
- **Combine with another signal as a filter** rather than as a standalone — e.g., momentum + funding > 0, momentum + skew not extreme.

None pursued in this session.

---

**Files retained**: `momentum_test.py`
