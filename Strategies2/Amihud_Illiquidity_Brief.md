# Amihud Illiquidity Spike — FAILED PRELIM

**Date shelved**: 2026-05-18
**Source files**: `amihud_test.py`
**Cross-ref**: `Engineered_Features_Brief.docx` (proposed but never tested before this session)

---

## Hypothesis

When BTC futures become unusually illiquid (Amihud ratio z > +1.5 vs 60-day MA), the market is in a forced/panic regime — small flows are moving prices a lot. As liquidity returns, prices stabilize → mean-reversion long entry. Equity research (Amihud 2002, plus subsequent literature) supports a positive illiquidity-premium and bounce-after-stress dynamic.

## Implementation

- **Signal**: `ILLIQ_t = |daily_return_t| / daily_dollar_volume_t`, z-scored over 60-day rolling window. Read at 18:00 UTC.
- **Variants tested**: 5 main + 9-cell sensitivity grid = 14 effective configurations.
  - A: Long on z > +1.5 (agnostic to price direction)
  - B: Short on z > +1.5 (mirror)
  - C: Long on z > +1.5 AND price down ≥2% (panic-bounce)
  - D: Long on z > +1.5 AND price up ≥2% (continuation)
  - E: Long on z > +2.0 (more extreme threshold)
- **Exit**: Fixed 5-day hold.
- **Costs**: 8 bps per side (16 bps RT).
- **Sample**: 2019-03-02 → 2026-04-01 (7 years — much longer than other strategies in our portfolio because Amihud only needs price + volume, both available since 2019).
- **OOS holdout**: 2025-05-18 → 2026-04-01 (last 12 months).

## Headline result (Variant A — agnostic long)

| Metric | Value | vs. Prelim Guide bar |
|---|---|---|
| Trades | 148 (21/yr) | ✓ ≥ 50 |
| CAGR | 24.0% | ✗ < 30% |
| Sharpe (monthly) | 0.68 | — |
| Sharpe 95% CI | [−0.09, +1.43] | ✗ lo not > 0 |
| MaxDD | −42.6% | ✗ > 30% |
| Win rate | 52% | — |
| t-stat | 1.97 | ✗ < 3 (HLZ) |
| H2/H1 | **0.04×** | ✗✗ < 0.9 (severe decay) |
| OOS/IS Sharpe ratio | −0.24 | ✗ < 0.5 |
| Correlation to Fear Flush v2 | +0.10 | ✓ ≤ 0.6 |
| B&H Sharpe / CAGR (same window) | 0.81 / 46.8% | — |

**Variant D** (best by t-stat: 2.40, MaxDD −27%) and **Variant E** (MaxDD −25%) also failed core bars. No configuration passed must-pass.

## Why it failed

1. **Alpha decay is catastrophic.** H2/H1 = 0.04× means second-half trades returned 1/25th of first-half trades on average. The signal worked in 2019-2022 (BTC was less liquid, less mature) and effectively disappeared after. Across all 5 variants, H2/H1 ranged 0.04 → 0.29 — universally bad.

2. **OOS performance was poor across the board.** Every variant showed IS Sharpe materially higher than OOS Sharpe (IS 0.76 → OOS −0.19 for the headline). Strategy did not generalize to recent regime.

3. **Underperforms buy-and-hold over the same window.** B&H Sharpe 0.81, strategy Sharpe 0.68. Negative alpha against the benchmark.

4. **Sensitivity is wobbly.** Sharpe ranges 0.36 → 1.03 across the 9-cell grid — 3× spread, well outside the Prelim Guide's ±20%-perturbation tolerance.

## What we learned (cross-ref `Learnings.md`)

The most useful finding wasn't the failure itself but the *direction* it failed in: **Variant D (continuation) outperformed Variant C (mean reversion)**. This suggests BTC illiquidity acts as a *momentum amplifier*, not a mean-reversion signal — the inverse of the equity-research convention. Mechanistically consistent with the dealer-delta failure: when dealer hedging flows are weak (BTC has too many parallel venues), liquidity dries up *with* the move, not against it. See `Learnings.md` section "Crypto market structure" for the cross-strategy synthesis.

## What would need to change to revisit

The bar to re-open this strategy is high — the H2/H1 decay says the simple signal is arbitraged. Possible angles if revisiting later:

- **As a regime overlay rather than entry signal**: gate momentum strategies to only fire when Amihud z > some threshold (continuation regime), gate mean-reversion strategies to fire when z is low (normal liquidity).
- **Cross-venue Amihud**: compute illiq separately on Binance / Coinbase / OKX / Bybit and trade the dispersion (large dispersion = exchange-specific stress).
- **Combine with on-chain liquidity (stablecoin supply or exchange reserves)**: maybe the implied-liquidity signal needs an underlying-liquidity confirmation.

None of these are worth pursuing without first identifying a clean mechanistic reason the standalone signal *should* have worked here and didn't.

---

**Files retained on disk for posterity**:
- `/Users/zizouturrell/sys-strategies/amihud_test.py` — the full test script, runnable for verification or future extension
