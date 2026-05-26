# BTC DVOL Term-Structure Calendar — FAILED DEEP-DIVE

**Date shelved**: 2026-05-18
**Status**: Prelim cleared all 6 must-pass on IV-index P&L proxy; Tier-1 deep-dive with real-options simulation showed proxy was structurally misleading. Net real-options Sharpe ≈ 0.
**Source files**: `dvol_term_structure_prelim.py`, `dvol_term_structure_deepdive.py`, `DVOL_Term_Structure_Brief.md` (now superseded by this archive)
**Cross-ref**: New angle vs `Variance_Risk_Premium_Strategy_Brief.docx`, `Fear_Premium_Strategy_Brief.docx`, `Vol_Coil_Strategy_Brief.docx`.

---

## Hypothesis

The BTC IV term-structure slope (`iv_3m − iv_1w`) is mean-reverting (~6-day half-life, lag-1 ACF 0.90). A countercyclical position on the slope — long calendar in backwardation, short calendar in steep contango — captures mean-reversion edge that is structurally different from level-based VRP capture.

Trade construction: vega-neutral 1w / 3m ATM straddle calendar, weekly Monday rebalance, position = −z(slope, 90-day window) clipped to ±1, position-change threshold 0.20, skip BTC regime transitions.

## Prelim result (IV-index P&L proxy)

Proxy P&L computed as `position × Δ(iv_3m − iv_1w)` on the constant-tenor Velo IV indices.

| Metric | Value |
|---|---|
| Sharpe (monthly) | 2.20 |
| Weekly t-stat (per-trade) | 4.45 |
| CAGR | 72.3% |
| MaxDD | -28.7% |
| H2/H1 | 0.95 |
| OOS Sharpe / Walk-forward | All 4 folds positive, mean 2.69 |
| Block bootstrap 95% CI | [0.83, 1.46] daily-annl Sharpe |

**All 6 must-pass cleared.** Cleared HLZ (3.0) and Bonferroni-adjusted threshold (3.28) on weekly per-trade t-stat. Proxy result looked deployable.

## Deep-dive result (real options simulation)

Simulation: BS-priced ATM straddles at 1w and 3m tenors, vega-neutral sizing ($0.10 vega per leg per unit |signal|), delta-hedged daily via spot. Weekly roll of both legs. Cost: 1 vol pt per leg per side + 8 bps round-trip on spot delta hedges.

| Metric | Real options | Proxy |
|---|---|---|
| Sharpe (monthly) | **0.03** | 2.20 |
| Weekly t-stat | 0.60 | 4.45 |
| Annual return | 5.0% of notional | 72.3% |
| MaxDD | -40.4% | -28.7% |
| IS Sharpe | **-0.21** | +1.60 |
| OOS Sharpe | +2.36 | +0.08 (originally) |
| Block bootstrap 95% CI | **[-0.68, +0.86]** | [0.83, 1.46] |

**Sharpe collapses from 2.20 to 0.03.** IS/OOS reverses sign. The proxy was structurally misleading.

## Why the proxy failed — gamma and vol-spot correlation

The proxy captured ONLY vega P&L: `position × Δslope`. Real options trade includes:

| Component | Captured by proxy? | Real options impact |
|---|---|---|
| Vega P&L on slope | ✓ | ~same as proxy when vega-neutral |
| Theta carry (short-front decays faster) | ✗ | +$0.0044/day at $0.10 vega |
| Gamma cost (short-front gamma loss on spot moves) | ✗ | **−$0.0033/day on avg, fat-tailed** |
| Vega convexity (vol of vol) | ✗ | additional noise |
| Delta hedge slippage | ✗ | small (8 bps × daily delta) |
| Option transaction cost | partial (proxy used 2vp) | 4 legs × 1 vp per side, similar |

Greeks math at S=$70k, σ=0.65, $0.10 vega per leg:

| Calendar | Daily theta | Daily expected gamma loss | Theta/gamma |
|---|---|---|---|
| 7d × 90d | +$0.00436 | -$0.00333 | **1.31×** |
| 14d × 90d | +$0.00201 | -$0.00152 | 1.31× |
| 30d × 90d | +$0.00074 | -$0.00056 | 1.32× |
| 7d × 60d | +$0.00417 | -$0.00319 | 1.31× |

**Theta/gamma carry ratio is ~1.31 across all calendar tenors** — the structural carry is nearly the same Sharpe regardless of tenor choice. So tweaking to 14d/90d or 30d/90d doesn't rescue it.

The killer is **vol-spot correlation**: when BTC crashes, IV spikes AND the short-front gamma loses simultaneously. The losses are correlated, not independent. The proxy implicitly assumed pure-vega P&L with independent noise — wrong.

## Walk-forward — the smoking-gun pattern

| Fold | OOS period | Real-options Sharpe | BTC vol regime |
|---|---|---|---|
| 1 | 2021-09 → 2022-10 | +0.44 | mixed |
| 2 | 2022-10 → 2023-12 | **-0.85** | high vol (2022 fallout + 2023 banking) |
| 3 | 2023-12 → 2025-02 | **-0.60** | high vol (ETF + ATH push) |
| 4 | 2025-02 → 2026-04 | **+1.89** | calmer |

Strategy works in calm vol regimes and bleeds in volatile ones — the **opposite** of what a vol-premium harvester should do. The slope-vega alpha is real but gamma-noise dominates risk-adjusted return.

## Regime breakdown (deep-dive)

| Regime | Sharpe | AnnRet | MaxDD | n days |
|---|---|---|---|---|
| bull | -0.11 | 4.4% | -21.8% | 754 |
| bear | -0.15 | 5.3% | -29.8% | 727 |
| transition | -1.39 | 7.7% | -2.5% | 213 |

All regime Sharpes negative or zero. The strategy doesn't have a "preferred regime" where the carry overcomes the gamma drag — even the directional regimes lose.

## Lessons recorded

1. **IV-index proxies are systematically optimistic for calendar trades.** Any future strategy that proxies an options trade via IV-curve P&L should explicitly flag this and run the real-options simulation early — ideally as part of prelim, not deep-dive.

2. **Theta/gamma carry ratio is structurally bounded.** Across calendar tenors from 7d-30d front × 60d-90d back, the ratio is ~1.31×. You can't engineer your way out of gamma cost by adjusting tenor choice alone.

3. **Vol-spot correlation matters more than expected.** Even a "pure" slope-vega trade picks up substantial gamma exposure that correlates negatively with the implied-vol surface. BTC's IV-spot beta makes this worse than equity vol.

4. **Mean-reversion in IV slope is real but not monetizable** via the natural straddle calendar. Half-life 6 days, lag-1 ACF 0.90 — the slope statistic is well-behaved. The trade is what's broken.

## Possible save attempts (NOT pursued)

- **Variance swap calendar** instead of straddle calendar. Variance swaps are gamma-free vega bets — they'd capture the slope-vega alpha without gamma cost. But BTC variance swaps aren't liquid retail products; would need OTC counterparty.
- **Vol-targeted position sizing.** Reduce gross when DVOL is in the top quintile of its distribution. Would help with the high-vol fold underperformance but adds parameters (vol threshold, scaling rule), partially overfits to the four-fold pattern we observed.
- **Risk reversal / wing structure** instead of straddle. Different Greek profile, potentially less gamma. But materially different trade — the slope mean-reversion thesis doesn't map cleanly.

None of these are clean enough to pursue without re-running the prelim from scratch on a different signal premise.

## What was kept (reusable artifacts)

- `dvol_term_structure_deepdive.py` — BS pricing + real-options calendar simulator. Reusable for ANY options strategy on BTC. The BS utilities, vega-neutral sizing, daily delta hedge, and weekly roll logic are all clean infrastructure.
- The theta-vs-gamma decomposition math is in the deepdive script. Quick reference for any future calendar trade.
- `dvol_term_structure_prelim.py` — prelim sweep framework. Reusable for any IV-curve signal.

## Follow-up: DVOL futures workaround also dead (2026-05-18)

Considered re-implementing the slope trade via DVOL futures instead of straddle calendars — DVOL futures are pure vega bets with no gamma. Confirmed via Deribit API that the instrument isn't viable:

- `kind=volatility_index` returns 0 active instruments
- 0 expired instruments match DVOL naming conventions
- The DVOL spot index `btcdvol_usdc` is published but isn't directly tradeable
- Deribit launched DVOL futures in March 2022 but appears to have discontinued them

Variance swap replication (1/K²-weighted option strikes) is mathematically equivalent but operationally requires illiquid far-out strikes + daily delta hedging; cost model would dominate. Not retail-viable on Deribit.

Conclusion: the term-structure thesis is sound on paper but not tradeable cleanly in the current crypto vol market. Re-visit if/when DVOL futures (or a similar vega-only product) is relisted.

## Final verdict

Term-structure slope-vega alpha is real (proxy showed it). Real options can't capture it cleanly because the gamma cost from short-front exposure dominates the risk profile, especially in BTC's high-vol regimes. **Strategy SHELVED**. The prelim work was rigorous and the prelim guide's must-pass cleared; the deep-dive caught the proxy bug and saved capital from a Sharpe-2-looking-Sharpe-0 trade. That's the prelim → deep-dive pipeline working as intended.

---

**Variants tested before settling**: 49 (prelim sweep + 11 adjustment variants + 1 finalist + 1 deep-dive sim)
**Sample**: 2021-09-01 → 2026-04-21 (4.6 years)
**Data source**: Velo `btc_options_velo.csv` (Deribit-derived BTC IV at 1w/1m/3m/6m + index spot).
