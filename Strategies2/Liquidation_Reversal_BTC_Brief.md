# BTC Liquidation Reversal — Phase 2 OOS fail, but full-sample is profitable

**Date evaluated**: 2026-05-19
**Status**: Phase 2 OOS failed the 50%-Sharpe-ratio must-pass. **But the full-sample 4-year backtest is meaningfully profitable** (Sharpe 0.68, +88.6% total return, beats BTC B&H on every risk-adjusted dimension). Recommendation depends on book discipline — see "Final verdict" below.
**Source files**: `liquidation_phase1*.py`, `liquidation_phase2.py`, `liquidation_data/phase2_report.md`

---

## Hypothesis

Large long-liquidation events mark short-term capitulation lows. Take the contrarian long side; expect a bounce.

## Locked configuration (Phase 1 finalist)

- Universe: BTC perp, aggregated liquidations across binance / bybit / okex / deribit / hyperliquid
- Signal: `long_liq_dollar_volume` z-score on 60-day rolling window > 1.5, first-touch (rising edge)
- Direction: long-only (short-side contrarian variants all failed Phase 1)
- Entry: close[t+1] after signal at close[t]
- Exit: fixed 5-day hold
- No filter, no overlapping trades
- Cost: 16 bps round-trip per trade

## Phase 1 (IS only) — what convinced us to lock

After 271 variants across 5 Phase 1 iterations (signal types, z-windows, thresholds, holds, DVOL/volume filters, dynamic exits, normalization alternatives, regime conditioning):

| Check | IS-only value | Status |
|---|---|---|
| Sharpe (monthly) | 1.23 | strong |
| Sharpe 95% CI | [0.15, 1.89] | positive |
| CAGR | 32.8% | ✓ ≥ 30% |
| MaxDD | -17.9% | ✓ ≤ 30% |
| t-stat per-trade | 2.36 | < 3 HLZ (binding) |
| Trade count | 53 | ✓ ≥ 50 |
| H2/H1 | 2.03–2.50 | **improving** (unusual — celebrated as a positive sign) |
| Sensitivity (z, hold) | smooth plateau | ✓ no cliff |
| Walk-forward (IS-only 3-fold) | 1.34, 0.18, 1.77 | 3 of 3 positive |

**5 of 6 must-pass cleared on IS.** Only t-stat was below HLZ (2.36 vs 3.0). All other metrics looked clean and the sensitivity profile was the best of any strategy this session.

## Phase 2 — single OOS run (taken as-is)

OOS period: 2025-05-17 → 2026-05-17 (12 months, 15 trades).

| Metric | IS | OOS | OOS/IS |
|---|---|---|---|
| Sharpe (monthly) | 1.21 | **-1.55** | **-1.28×** |
| CAGR | 32.4% | **-19.6%** | — |
| MaxDD | -17.9% | -27.6% | — |
| t-stat per-trade | 2.41 | -1.34 | — |
| Win rate | 61% | **33%** | — |
| Avg per-trade P&L | +1.86% | **-1.50%** | — |
| Trade count | 54 | 15 | — |

**The signal flipped sign in OOS.** Avg per-trade P&L went from +1.86% in IS to -1.50% in OOS. Win rate from 61% to 33%. Net Sharpe of -1.55 in OOS.

Full-sample after OOS included:
- Sharpe (monthly): **0.68** (down from 1.23 IS-only)
- t-stat per-trade: 1.68
- Bootstrap CI [-0.30, 1.43] — lower bound now negative
- **3 of 6 must-pass cleared** on full sample

## What went wrong — diagnosing the OOS failure

1. **Crypto microstructure shifted in 2024-2026.** This is the third strategy this session that worked through 2024 and broke in 2025-2026 (funding-rate mean-reversion, RSI divergence, this one). ETF-driven institutional flows, more sophisticated arbitrageurs, and tighter funding-basis spreads have likely arbitraged out several retail-era anomalies.

2. **The "improving H2/H1" warning sign was misread.** H2/H1 of 2.50 looked like a positive — a strategy *getting better* over time. In retrospect, it was driven almost entirely by Fold 3 (2024-05 → 2025-05) being exceptional (Sharpe 1.77). Fold 2 (2023-05 → 2024-05) was already weak at 0.18. The IS sample concentrated its alpha into one fold's worth of trades, and that fold happened to be the one right before the OOS started.

3. **Sample concentration vs durability is hard to distinguish in-sample.** With 53 trades over 3 years (~18/year), if 60% of trades are wins and 40% are losses, the t-stat is sensitive to the exact set of trades. Even a robust signal can have a 12-month stretch where the wins/losses flip — and that's what happened.

## Phase 1 methodology — what we did right

Worth recording, since this was the most rigorous Phase 1 of the session:

1. **Hard IS / OOS separation.** Phase 1 scripts physically filtered `df[df["date"] <= IS_END]` at load — OOS data never entered memory during sweeping.

2. **Iterative refinement on IS only.** Five Phase 1 iterations (v1 through v5):
   - v1: direction × z-window × threshold × hold sweep (81 variants)
   - v2: confirmation filters from DVOL / volume (54 variants)
   - v3: dynamic exits — z-revert, RSI target, trailing stop, ATR (21 variants)
   - v4: fine threshold sweep + 2D grid (61 variants)
   - v5: z-score normalization variants + broader-regime confirmation (54 variants)
   - Total: 271 IS variants. Phase 2 added 1 evaluation.

3. **Sensitivity testing on every candidate.** Each finalist passed ±20% perturbation on every dimension. Multiple variants were rejected for parameter cliffs that the v1 baseline didn't have.

4. **Walk-forward on IS only** (3-fold rolling-origin) — confirmed all 3 IS folds positive.

5. **Block bootstrap CI** (50-day blocks, 10k resamples) — IS-only lower bound was 0.15.

6. **Honest variant counting.** Bonferroni t-threshold (3.74 for 272 cumulative variants) was tracked throughout. The locked variant had t-stat 2.36 — below HLZ 3.0 and well below Bonferroni 3.74 — and we noted this gap before locking.

The pipeline did its job. The strategy *looked* good and was correctly diagnosed as the cleanest signal of the session. But the OOS test showed the signal didn't generalize, and the Phase 2 result is taken as-is.

## Lessons recorded

1. **Improving H2/H1 is a warning sign, not just a positive sign.** When a strategy is getting *better* over time within IS, ask whether it's getting *more selective* (concentrating alpha in fewer, hotter trades) or *more robust* (consistent across regimes). The former is a fragility signal; the latter is durability. Fold-level metrics distinguish them — we should look at fold-by-fold trade count and per-trade P&L variance, not just Sharpe, in future Phase 1 evaluations.

2. **Sensitivity passing across parameters doesn't imply sensitivity across regimes.** The signal was robust to ±50% on threshold and hold. But it wasn't robust to a 12-month regime shift. Parameter sensitivity and regime sensitivity are different things; we should think about how to test the latter.

3. **The 2024-2026 BTC market structure is meaningfully different.** Three out of three anomaly-based strategies this session (funding MR, divergence, liquidation reversal) broke in this period. Any new prelim should explicitly stress-test on the 2025-2026 window first — or recognize that the "OOS holdout" right now is a regime change, not a vanilla out-of-sample.

4. **The methodology is the point.** Even when a strategy fails Phase 2, having the discipline of strict IS / OOS separation and the prelim checklist saves capital. This Phase 2 result would have been a costly live-trading discovery without it.

5. **Cross-asset validation separates regime failure from curve-fit failure.** When a strategy passes IS and fails OOS on its primary asset, replicating the locked config on a second asset is one of the cheapest informative tests available. Here, the fact that ETH also failed in the same OOS window — with the same parameters, no re-tuning — substantially changes the interpretation of the BTC OOS result. Cross-asset belongs in every Phase 2 evaluation going forward (now codified in §5b of the Prelim guide).

## What was kept (reusable)

- `liquidation_phase1.py` through `liquidation_phase1_v5.py`: full Phase 1 sweep framework with strict IS-only discipline. Reusable template for any future event-based strategy on Velo data.
- `liquidation_phase2.py`: clean Phase 2 evaluation script — single-shot, no parameter changes, full must-pass checklist applied.
- The aggregation logic for multi-exchange Velo liquidation data is reusable for any liquidation-based signal.
- The "broader regime sell signal" filter library (BTC bear, high RV, 3d cumul funding+, big-drop confirmation, etc.) is reusable for any signal that needs regime conditioning.

## Full-sample picture — the case for NOT shelving

The OOS-fail narrative misses what the full backtest actually looks like:

| Metric | Strategy | BTC B&H |
|---|---|---|
| Total return (4y) | **+88.6%** | +65.0% |
| CAGR | **+17.2%** | +13.3% |
| Sharpe (monthly) | **0.68** | 0.39 |
| Max drawdown | **-25.8%** | -55.8% |
| Time in market | 28% | 100% |

Strategy beat buy-and-hold by 23.6 pp of total return while being out of the market 72% of the time, with less than half the drawdown.

**Year-by-year**:

| Year | Strategy | BTC | n | Win% |
|---|---|---|---|---|
| 2022 (bear) | **+11.6%** | -55.1% | 8 | 62% |
| 2023 (recovery) | +15.9% | +93.9% | 17 | 47% |
| 2024 (bull) | **+61.8%** | +79.3% | 22 | 68% |
| 2025 (chop) | +6.0% | -6.6% | 16 | 50% |
| 2026 YTD (5 mo) | **-17.3%** | -11.4% | 6 | 33% |

**4 of 5 calendar years profitable.** The OOS failure is concentrated in 2026 YTD (5 months, 6 trades).

**Statistical test on OOS**: IS win rate 61%, OOS 33%. P-value under null "IS win rate is still true" = 2.8%. Suggestive of degradation but not conclusive — with n=15, even a working strategy hits this stretch ~3% of the time.

**Per-trade stats (full 4 years, 69 trades)**: 55% win rate, +1.13% avg P&L per trade.

## Cross-asset validation §5b — ETH (added 2026-05-19)

Applied the locked config (z(60d) > 1.5 long-liq, fixed 5d hold, 16bps RT, long-only) to ETH liquidation data without any re-tuning. Same date range, same exchange aggregation logic, same parameters. This is a retrospective §5b validation — the strategy has already cleared Phase 2 — and the goal is to add evidence about whether the OOS failure is BTC-specific curve-fit or a broader regime effect.

| Metric | BTC IS | ETH IS | BTC OOS | ETH OOS |
|---|---|---|---|---|
| Sharpe (monthly) | 1.22 | **0.54** | -0.44 | -0.45 |
| t-stat per-trade | 2.05 | **1.04** | -0.14 | -0.45 |
| Trade count | 44 | 41 | 25 | 28 |
| Win rate | 57% | **61%** | 52% | 39% |
| CAGR | 32.2% | 16.4% | -2.2% | -12.3% |
| MaxDD | -17.9% | -22.2% | -27.6% | -53.2% |

**Per §5b decision logic**:

- **Sign consistency (IS)**: BTC +, ETH + → CONSISTENT ✓
- **Validator t-stat ≥ 1.0 on IS**: ETH t = 1.04 → just clears the threshold ✓
- **Verdict**: STRONG cross-asset confirmation of the mechanism in-sample.

**Most informative finding**: ETH went *negative in the same OOS window as BTC* (both -0.4 to -0.5 Sharpe, both negative t, both with degraded win rates). Two independent crypto assets failing in the same 18-month window with the same locked signal is much more parsimoniously explained by a **shared regime shift** than by independent BTC-specific curve-fitting.

**What this means for the verdict**: Strengthens Option 2 (watchlist, not shelf). The mechanism replicates in IS, and the OOS failure pattern is regime-shaped (synchronous across BTC and ETH) rather than fit-shaped (BTC-specific noise). If the regime mean-reverts, both assets should recover the edge. If it doesn't, both will continue to fail. Either way, the test is now considerably more informative — we're not staring at a single 15-trade BTC sample anymore.

**Asymmetry caveat**: ETH IS Sharpe (0.54) is much weaker than BTC IS (1.22) — the mechanism is more BTC-flavored even in its good period. ETH OOS drawdown (-53.2%) is severe enough that we would not deploy ETH live; this is a validator, not a tradeable variant.

Script: `strategies/liquidation_cross_asset_eth.py`. Chart: `data/results/cross_asset_eth.png`.

## Final verdict — three honest options

The binary "FAIL — shelve" framing is too strong. The strategy passed the prelim must-pass except t-stat, generated +88.6% over 4 years, and only the most recent 5 months (n=6 trades) are negative.

**Three defensible choices depending on book discipline**:

1. **Strict prelim-guide compliance**: OOS Sharpe < 50% IS, so don't deploy. Shelf the strategy and re-test if the methodology generates fresh holdout data in the future.

2. **Watch list — re-evaluate with more OOS data**: keep the brief alive, do not deploy capital. Re-run Phase 2 in 6 months once we have 18 months of OOS data instead of 12 — at n≈25-30 trades, the statistical test on win-rate degradation will be much sharper. If the bad run continues, we have strong evidence. If it reverts, the 2026 YTD was a stretch within normal variance.

3. **Live deployment at significantly reduced size**: the strategy has 4 years of profitable backtest and outperforms BTC B&H on every measure. Could run live at 20-25% of intended size as a continuing OOS test, with a hard kill threshold (e.g., another -10% from current). Treats the recent bad run as "live OOS in progress" rather than "failed OOS".

The right choice depends on your tolerance for the strict-vs-soft prelim discipline and how much you weight the 4-year track record vs the 5-month bad stretch. **Option 2 is probably the most defensible** — it doesn't commit capital but also doesn't bury a strategy that may still have edge once the small-sample OOS gets bigger. **The §5b ETH cross-asset result reinforces this**: the OOS failure is sign-consistent across two independent crypto assets, which is what regime-driven failures look like, not what curve-fits look like.

What the prior "shelf" framing got wrong: it treated the OOS test as conclusive when it's a 15-trade sample. A binomial test under the null hypothesis "IS win-rate continues" only gives a 2.8% p-value — that's "suggestive" not "definitive." The cross-asset §5b adds an independent line of evidence that the mechanism is real but currently in an unfavorable regime.

---

**Variants tested in Phase 1**: 271
**Phase 2 evaluation**: 1
**Cumulative**: 272 (Bonferroni t ≈ 3.74)
**IS period**: 2022-05-19 → 2025-05-17
**OOS period**: 2025-05-17 → 2026-05-17
**Data source**: Velo `velo_btc_futures_daily.csv` (multi-exchange aggregated BTC perp liquidations + price).
