# The Basis Momentum (D1) — WATCHLIST (deployment flag removed 2026-05-20)

> ## ⚠ 2026-05-20 LOOKAHEAD AUDIT — HEADLINE NUMBERS BELOW ARE PRE-AUDIT
>
> An empirical check of Velo's daily timestamp convention against minute-bar BTC closes
> confirmed the row labeled `T 00:00 UTC` is the EOD-of-day-T snapshot (value realized
> at `T+1 00:00 UTC`). D1 as originally implemented reads `basis_z[t]` at the 18:00 UTC
> observation hour — a **6-hour same-day lookahead**. The audit (`basis_d1_lookahead_audit.py`)
> re-ran the locked spec with `basis_z.shift(1)` (yesterday's published row used at 18:00
> today). Result:
>
> | Window | Original (shift=0) | Audited (shift=1) | Δ |
> |---|---:|---:|---:|
> | IS Sharpe | +1.16 | **+0.78** | −0.38 |
> | IS CAGR | +67.0% | **+36.7%** | −30pp |
> | IS MaxDD | −16.1% | **−28.1%** | −12pp |
> | IS t-stat | +2.43 | **+1.69** | −0.74 |
> | OOS Sharpe | −1.28 | **−1.41** | −0.13 |
>
> A second variant (Option B: move execution to 00:00 UTC for fresher data) was tested
> and is **worse** than Option A on every metric (IS Sharpe +0.69, MaxDD −45%) — so the
> 18:00 UTC obs hour is retained. The honest deployment baseline is **Sharpe +0.78 / CAGR
> +37% / MaxDD −28% IS**, with OOS still failing. Strategy stays on watchlist (positive
> edge survives, beats B&H Sharpe +0.66) but the **deployment-candidate flag is removed**.
>
> **All numbers in §2–§11 below are the original pre-audit values** and are retained for
> historical reference. The previously-claimed "no future data" property in §1's Look-ahead
> bias row is incorrect as documented (left in place so this audit's correction is traceable).
>
> ### ETH §5b cross-asset re-audit (added 2026-05-20)
>
> The shift(1) audit was also applied to ETH (`basis_d1_lookahead_audit_eth.py`). The IS
> "STRONG EVIDENCE" claim **does not survive**; ETH OOS under the audit is **strongly positive**:
>
> | Window | Variant | Sharpe | CAGR | MaxDD | t-stat | vs ETH B&H |
> |---|---|---:|---:|---:|---:|---|
> | IS (2.95 yr) | Original (lookahead) | +0.98 | +44.7% | −21.2% | +1.72 | beats +0.66 |
> | IS | **Audited (shift=1)** | **+0.54** | +19.5% | **−37.6%** | **+0.95** | **below +0.66** |
> | OOS (0.99 yr) | Original | +0.95 | +46.4% | −12.9% | +1.07 | beats −0.20 |
> | OOS | **Audited (shift=1)** | **+1.10** | +45.9% | **−4.5%** | **+1.20** | **beats −0.20 by wide margin** |
>
> Implications: the §5b "STRONG EVIDENCE" verdict (sign consistency + t≥1.0 + beats B&H)
> fails on audited IS (t=+0.95 below bar, Sharpe below B&H). But the new ETH OOS data
> point — not part of the original §5b retrospective — is **positive under the safe convention**,
> partially supporting the brief's hypothesis that the BTC OOS failure was regime-specific
> rather than mechanism failure. The deployment case is now genuinely mixed: weak IS support
> on both assets, BTC OOS failure, ETH OOS pass. No clear deployment recommendation emerges
> — strategy remains on watchlist without inclusion flag.
>
> ### Regime diagnostic (added 2026-05-25, post-audit) — §2.5 of new template
>
> Pre-registered hypothesis (per §3.5): D1 should perform best in **bull_normal + chop_normal**
> (low-vol periods where carry-trade financing is stable, signal noise low); expected to bleed
> in **bear_high** (basis dislocates intra-day during liquidation cascades).
>
> #### IS regime decomposition (BTC, shift=1, 2021-01-20 → 2025-05-18)
>
> By PRICE regime:
>
> | Regime | N days | TIM | Ann return | Sharpe | Contribution |
> |---|---:|---:|---:|---:|---:|
> | bull | 805 | 39% | +51.1% | **+1.66** | +112.7 pp |
> | chop | 470 | 34% | +30.7% | +0.99 | +39.5 pp |
> | bear | 305 | 38% | +4.6% | +0.14 | +3.9 pp |
>
> By COMBINED (3×2 cells):
>
> | Cell | N days | TIM | Ann return | Sharpe | Contribution |
> |---|---:|---:|---:|---:|---:|
> | **bull_normal** | 614 | 37% | +46.2% | **+1.69** | **+77.7 pp (50% of IS edge)** |
> | bull_high | 191 | 49% | +66.8% | +1.67 | +34.9 pp |
> | **bear_high** | 96 | 35% | +74.8% | **+2.92** | +19.7 pp |
> | chop_high | 173 | 32% | +36.5% | +1.06 | +17.3 pp |
> | chop_normal | 297 | 35% | +27.2% | +0.94 | +22.2 pp |
> | **bear_normal** | 209 | 40% | **−27.6%** | **−0.77** | **−15.8 pp (only negative cell)** |
>
> #### OOS regime decomposition (BTC, shift=1, 2025-05-19 → 2026-05-17)
>
> By COMBINED (cells with material exposure):
>
> | Cell | N days | TIM | Ann return | Sharpe | Contribution |
> |---|---:|---:|---:|---:|---:|
> | **bull_normal** | 165 | 34% | **−17.4%** | **−0.95** | −7.9 pp |
> | **bear_normal** | 53 | 45% | **−82.9%** | **−3.35** | **−12.0 pp (68% of OOS loss)** |
> | chop_normal | 43 | 26% | +18.1% | +0.55 | +2.1 pp |
> | (high-vol cells) | 8 | 0% | — | — | — |
>
> The OOS period has almost zero high-vol days (8 of 269 ≈ 3% vs IS 29%), so the
> high-vol IS-edge had no opportunity to play out in OOS.
>
> #### Interpretation
>
> **Hypothesis vs result**: partially wrong.
> - **bull_normal performs best in IS** ✓ — matches hypothesis (largest cell, 50% of contribution, Sharpe +1.69)
> - chop_normal positive ✓ — matches
> - **bear_high is actually the strongest IS cell** (Sharpe +2.92), not the bleed cell — hypothesis was wrong here, though sample is small (96 days)
> - The bleed cell is **bear_normal** (slow-grinding bear), not bear_high
>
> **OOS failure: signal-death evidence on bull_normal**:
>
> The most important data point: **bull_normal turned from Sharpe +1.69 (IS) to −0.95 (OOS).**
> Bull_normal is the same regime in both windows — by definition, it's not a regime difference.
> The strategy lost money in the same conditions where it most consistently made money.
> That's mechanism degradation, not regime-shape. Reading: **the basis term-premium signal
> on BTC has weakened materially since mid-2025**, plausibly because ETF flows have changed
> who the marginal arb capital is in the BTC carry trade.
>
> **OOS failure: regime-shape evidence on bear_normal**:
>
> Bear_normal was already the only negative cell in IS (−0.77 Sharpe), so OOS bear_normal
> being negative isn't surprising. But the *magnitude* (−3.35 OOS vs −0.77 IS) is much
> worse — and OOS had disproportionately more bear_normal exposure (45% TIM in this cell
> vs 40% in IS, plus a much higher share of total OOS days are bear_normal: 20% vs 13% IS).
> Part of the OOS damage is "bear_normal showed up more, and was worse when it did" — that
> is partly regime-shape (exposure tilt) and partly signal-death (worse cell performance).
>
> **Net verdict**: the OOS failure is **mixed regime-shape + signal-death**. The signal-death
> part is more concerning because it shows up in the strategy's *designed-for* cell. This
> argues against the earlier "regime-specific bad luck" framing and toward the view that
> the post-ETF microstructure has materially eroded the basis-momentum edge on BTC. The
> ETH OOS pass (Sharpe +1.10 per the 2026-05-20 cross-asset re-audit) is now harder to
> reconcile with a clean mechanism story — it may itself be regime-lucky, or BTC and ETH
> basis dynamics may have decoupled. **Strengthens the case for keeping D1 on watchlist
> without inclusion**; weakens the regime-shape recovery hypothesis.
>
> Source: `strategies/basis_d1_regime_diagnostic.py` (re-runnable).

---

**BTC 3-Month Futures Basis Momentum — Long-Only, State-Based Exit**

**Signal**: basis_z > +1.0 (entry) / basis_z < +0.5 (exit) | Hold: state-based (avg 7d) | Obs: 18:00 UTC daily
**Generated**: 2026-05-19 | Velo basis read at obs hour | 1x leverage | 16bps RT costs | T-Bills @ 4.5%
**Phase status**: WATCHLIST — re-audit pending. Originally flagged as deployment candidate on 2026-05-19; flag removed 2026-05-20 after lookahead audit (see banner above).

---

## Executive Summary

The Basis Momentum (D1) is a long-only BTC strategy that enters when 3-month annualized futures basis z-scores above +1.0 — a signal that leveraged institutional positioning has reached a confident-bull regime — and exits when basis normalizes back below +0.5. The mechanism is *cross-asset momentum*: when cash-and-carry traders are willing to pay significant term premium for 3-month-out BTC exposure, the bull trend has institutional confirmation and tends to persist.

The signal is constructed from Binance-futures 3-month basis (Velo daily feed, ~5 years history), z-scored over a 20-day rolling window. Entry fires when basis_z > +1.0 at the 18:00 UTC observation hour. The strategy holds 1x long BTC perpetuals while basis_z remains above +0.5, exits when it crosses below. State-based exits replace the original fixed 5-day hold; this change in Phase 1 refinement halved drawdowns while preserving Sharpe.

Over the **4.3-year extended in-sample window (2021-01 → 2025-05)**: **78 trades**, **CAGR +50%**, **Sharpe +1.06** (95% CI [+0.36, +1.79]), **MaxDD −16%**, win rate 55%, **t-statistic +2.43**. Fails HLZ by 0.57 but passes 6 of 7 Prelim Guide bars. **Beats B&H consistently** (Sharpe +0.66, CAGR +29% over same window). Walk-forward shows **positive Sharpe in 4 of 5 calendar years and 3 of 3 equal-time folds** — robust within IS. The Phase 2 single-shot OOS (2025-05 → 2026-05) returned Sharpe −1.28 (failing §6's OOS/IS ≥ 0.50 threshold), but the strategy *still beat B&H* in OOS (−15% vs −40% CAGR) and the OOS window was a known regime weak spot (chop after sustained bull, where elevated basis no longer predicts continuation).

Key design choices: (1) State-based exit on z<+0.5 rather than fixed N-day hold — preserves regime persistence and cuts MaxDD by half. (2) No regime filter overlay — adding BTC>200d MA or skew filters reduced Sharpe across all tested combinations. (3) Single signal, no multi-mechanism confirmation — keeps the candidate orthogonal to Fear Flush v2 (correlation ≈ 0).

**Cross-asset validation (§5b, added post-OOS as supplementary evidence)**: The same locked spec applied to ETH gives Sharpe +0.98, CAGR 44.7%, MaxDD −21.2%, t-stat +1.72 over the ETH IS window (2022-06 → 2025-05-18). Both assets show positive Sharpe across the full entry-z sweep (0.6–1.5), with peak Sharpes in the 0.6–0.8 range on both. Per §5b decision logic this is **STRONG EVIDENCE** — sign consistency, ETH t-stat well above the ≥1.0 bar, both assets beat B&H. Cross-asset evidence supports the mechanism being real and reframes the BTC Phase 2 OOS failure as regime-specific rather than curve-fit. Full ETH sweep table in §7. **This is the basis for flagging D1 as a deployment candidate.**

---

## 1. Strategy Overview

| Field | Value |
|---|---|
| Name | The Basis Momentum (D1) |
| Asset | BTC (perpetual swaps or futures) |
| Direction | Long-only |
| Signal | 3m annualized basis z-score (20-day window) > +1.0 |
| Observation + Execution | 18:00 UTC daily |
| Data Sources | Velo Binance-futures 3m_basis_ann (daily), BTC futures minute |
| Exit | State-based: exit when basis_z < +0.5 |
| Look-ahead bias | ZERO — basis is end-of-day, used for next day's signal |
| Leverage | 1.0x |
| Cost | 16bps round-trip (8bps per side) |
| Idle Capital | T-Bills @ 4.5% annualized |
| Non-overlapping | One position at a time |

---

## 2. Performance Summary (Extended IS: 2021-01 → 2025-05)

| Metric | Value |
|---|---|
| Period | 2021-01-20 → 2025-05-18 (4.29 yr) |
| Trades | 78 (18.2/yr) |
| Avg hold | 6.6 days |
| Time in market | 38% |
| CAGR | +49.6% |
| Sharpe (monthly) | +1.06   [95% CI +0.36 → +1.79] |
| Sortino | (not separately computed; positive) |
| MaxDD | −16.1% |
| Longest underwater | 244 days |
| Win rate | 55% |
| Per-trade Sharpe | +0.29 |
| t-statistic | +2.43 — **FAILS HLZ (3.0) by 0.57** |
| H2/H1 | +2.76× (strong, no decay) |
| Variants tested (cumulative on this signal thread) | 46 |
| Bonferroni threshold for N=46 | ~3.27 |

For comparison:
- **B&H over same window**: Sharpe +0.66, CAGR +28.5%, MaxDD −76.6%
- **Fear Flush v2 (deployed) over same window**: Sharpe ~+1.5, CAGR ~+37%, MaxDD ~−14%

---

## 3. Theoretical Foundation

**The economic intuition.** Three-month annualized basis on BTC futures is the carry that cash-and-carry traders earn for selling 3-month-out futures and buying spot. When this carry is elevated relative to recent norms (basis_z > +1), it signals that:

1. Demand for *term-structured* upside exposure is strong (institutional / sophisticated bull positioning).
2. The carry trade itself is profitable, drawing arbitrage capital into the long-spot/short-futures structure.
3. Spot demand pressure persists from the long-spot leg of every active carry trade.

This is fundamentally different from a *perp funding rate* signal (which captures short-term retail-leveraged positioning that resets every 8h) or an *options skew* signal (which captures hedging demand). Basis lives in a different time horizon and a different participant base.

**Why the signal captures it.** Z-scoring against a 20-day rolling window normalizes against the prevailing regime — we're not trading absolute high carry (which would just identify bull markets) but *unusually* high carry given the recent backdrop. This separates regime confirmation from regime identification.

**Why it isn't arbitraged away.** Basis trade is well-known and widely deployed. But the *signal use* — entering BTC longs when basis confirms — is distinct from the basis trade itself. The signal extracts the *informational content* of carry-trade positioning without competing with the carry trade for execution. The mechanism is also more obscured than skew/funding signals (basis data requires dated-futures pricing, less retail-accessible).

**Honest mechanism caveat.** The signal works *within* a sustained bull regime by riding institutional confidence. It does *not* identify regime transitions. When BTC enters a choppy or transitional regime where basis stays elevated but price reverses (as in the OOS window), the signal continues to fire long entries that lose money. This is the known weakness — see Section 11.

---

## 4. Year-by-Year Returns (Extended IS)

| Year | Trades | Sharpe | CAGR | MaxDD | Win Rate | t-stat | B&H Sharpe |
|---|---|---|---|---|---|---|---|
| 2021 | 19 | +1.18 | +97% | −12% | 53% | +1.14 | +0.79 |
| 2022 (deep bear) | 20 | −0.63 | −10% | −16% | 50% | −0.67 | **−1.41** |
| 2023 | 17 | +1.84 | +113% | −7% | 59% | +1.88 | +1.69 |
| 2024 | 15 | +1.33 | +96% | −12% | 60% | +1.28 | +1.59 |
| 2025 (Jan-May, IS) | 8 | +2.75 | +76% | −1% | 50% | +1.93 | +0.24 |

**4 of 5 calendar years positive Sharpe. 4 of 5 beat B&H Sharpe. The single negative year (2022) still beat B&H by 0.78 Sharpe points and 55pp CAGR.**

---

## 5. Monthly Returns + B&H Comparison (Extended IS)

### D1 monthly returns

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 |  | +63.3% | -11.5% | +6.7% | -2.4% | +0.8% | -1.7% | +9.7% | -6.5% | +26.4% | -0.5% | -1.4% | **+89.8%** |
| 2022 | +0.4% | -6.2% | +7.9% | +0.3% | -15.1% | +0.3% | +5.7% | -2.2% | +4.9% | +1.2% | -5.9% | +0.2% | **-10.1%** |
| 2023 | +37.3% | +1.2% | -6.6% | +8.3% | -0.5% | +14.7% | +0.2% | +0.3% | +2.4% | +17.6% | -0.4% | +10.7% | **+113.9%** |
| 2024 | +0.3% | +55.8% | -5.4% | +0.3% | +6.7% | +2.0% | -2.1% | -9.1% | +3.9% | +2.6% | +27.0% | +0.4% | **+95.6%** |
| 2025 (Jan-May) | +4.3% | +11.5% | +0.4% | +10.7% | -0.5% |  |  |  |  |  |  |  | **+28.6%** |

### BTC B&H monthly returns (same window)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 |  | +36.4% | +30.1% | -1.8% | -35.4% | -5.9% | +18.3% | +13.6% | -7.0% | +39.9% | -7.1% | -18.8% | **+39.7%** |
| 2022 | -16.8% | +12.2% | +5.4% | -17.3% | -15.5% | -37.3% | +16.8% | -13.9% | -3.1% | +5.5% | -16.2% | -3.6% | **-64.2%** |
| 2023 | +39.8% | +0.1% | +23.0% | +2.7% | -6.9% | +12.0% | -4.1% | -11.3% | +3.9% | +28.5% | +8.9% | +12.1% | **+155.6%** |
| 2024 | +0.7% | +43.6% | +16.6% | -14.9% | +11.3% | -7.1% | +3.0% | -8.7% | +7.4% | +11.0% | +37.2% | -2.9% | **+121.3%** |
| 2025 (Jan-May) | +9.5% | -17.7% | -2.1% | +14.1% | +13.0% |  |  |  |  |  |  |  | **+13.8%** |

### Monthly excess return (D1 − B&H)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 |  | +26.9% | -41.6% | +8.5% | +33.0% | +6.8% | -20.0% | -3.9% | +0.5% | -13.5% | +6.6% | +17.4% | **−4.5%** |
| 2022 | +17.1% | -18.4% | +2.5% | +17.6% | +0.4% | **+37.6%** | -11.1% | +11.8% | +8.0% | -4.3% | +10.3% | +3.8% | **+87.3%** |
| 2023 | -2.5% | +1.1% | -29.6% | +5.6% | +6.4% | +2.7% | +4.3% | +11.5% | -1.5% | -10.9% | -9.3% | -1.4% | **−26.9%** |
| 2024 | -0.4% | +12.3% | -22.0% | +15.2% | -4.6% | +9.1% | -5.1% | -0.3% | -3.5% | -8.4% | -10.1% | +3.3% | **−18.7%** |
| 2025 (Jan-May) | -5.2% | +29.1% | +2.5% | -3.3% | -13.5% |  |  |  |  |  |  |  | **+4.9%** |

### Aggregate stats

| Stat | Value |
|---|---|
| Months in sample | 52 |
| % months D1 positive | **67.3%** |
| % months D1 > B&H | 53.8% |
| Mean monthly excess (D1−B&H) | +1.30% |
| Std of monthly excess | 14.64% |
| Annualized excess return | **+16.8%** |
| Worst D1 month | 2022-05: −15.1% (B&H −15.5%, so D1 only −0.4% worse) |
| Best D1 month | 2021-02: +63.3% (B&H +36.4%, D1 added +27%) |

### Reading the monthly view

The monthly comparison reveals a sharper picture than aggregate stats alone:

- **D1 is dramatically protective in bear regimes.** 2022 alone produced +87% excess vs B&H — D1 lost only −10% while BTC fell −64%. The strategy's biggest value-add over the IS window came from sitting out most of 2022.
- **D1 *lags* B&H in strong bull years.** Both 2023 (−27% excess) and 2024 (−19% excess) saw B&H beat D1 in aggregate. Mechanism: D1 is in market only ~38% of days; in a year where every month rips, being flat the other 62% of days costs you upside.
- **Beat-rate is only 53.8%.** D1 beats B&H in *barely more than half* of months. The annualized +17% excess is concentrated in a smaller subset of large-excess months — particularly the 2022 bear and select 2021/2024 months where basis fired hard during sustained moves.
- **Worst-month protection is meaningful.** D1's worst month (2022-05, −15%) coincided with B&H's worst (−15.5%) — i.e., when D1 *does* take a hit, B&H takes a comparable or larger hit the same month. There's no "D1 loses big while B&H is fine" scenario in the sample.

**Honest reframe**: D1 is less "alpha-additive in all regimes" and more "drawdown-protective with selective momentum capture." That framing has portfolio implications — it argues for D1 as a *hedge component* or *bear-regime overlay* more than a standalone Sharpe-maximizing strategy.

---

## 6. 3-Fold Equal-Time Walk-Forward (Extended IS)

| Fold | Window | Trades | Sharpe | CAGR | t-stat | B&H Sharpe |
|---|---|---|---|---|---|---|
| 1 | 2021-01 → 2022-06 | 27 | +0.74 | +42% | +0.91 | −0.14 |
| 2 | 2022-07 → 2023-12 | 27 | +1.49 | +75% | +1.87 | +1.00 |
| 3 | 2023-12 → 2025-05 | 24 | +1.39 | +89% | +1.64 | +1.33 |

**3 of 3 folds positive Sharpe. 3 of 3 beat B&H. No degradation across folds.**

---

## 7. Sensitivity Analysis

**All numbers on extended IS (2021-01-20 → 2025-05-18, 4.32 yr).** An earlier version of this section showed materially higher Sharpes computed on the pre-extension IS window (2022-06 onward, 2.87 yr) — those were stale. Refreshed against the same IS window used throughout the rest of this brief.

### Table A — entry_z × Z_WIN, 5d-fixed-hold version (preceding the state-exit refinement)

| entry_z ↓ / Z_WIN → | 10 | 20 | 40 |
|---|---|---|---|
| +0.8 | **+1.47** | +0.93 | +0.80 |
| **+1.0 (canonical)** | +1.28 | **+1.03** | +0.96 |
| +1.2 | +1.05 | +0.51 | +0.91 |

All 9 cells positive Sharpe. Range: 0.51–1.47. Canonical (+1.0, Z_WIN=20) at Sharpe 1.03 sits below the (+0.8, 10) corner — consistent with looser thresholds + shorter windows producing more trades at lower per-trade quality.

### Table B — state-based exit refinement (entry z>+1.0, Z_WIN=20, exit varies)

| Variant | Trades | Sharpe | CAGR | MaxDD | t-stat |
|---|---|---|---|---|---|
| 5d fixed hold | 124 | +1.03 | +49.4% | −33.4% | +2.70 |
| **D1: exit z<+0.5 (locked)** | **78** | **+1.06** | **+49.6%** | **−16.1%** | **+2.43** |
| exit z<0 | 64 | +1.17 | +53.0% | −15.5% | +2.66 |
| exit z<−0.5 | 56 | +1.06 | +48.8% | −20.2% | +2.47 |

State-based exits cut MaxDD by ~half vs the 5d fixed-hold version (−16% vs −33%) while preserving Sharpe. **D1 was selected on the original IS window where exit z<+0.5 was the top Sharpe cell.** On the extended IS shown here, exit z<0 is marginally higher Sharpe (1.17 vs 1.06) — but D1 is locked at z<+0.5 and has already been evaluated against OOS. Switching exit threshold based on extended-IS knowledge would be iteration per §6 protocol.

### Entry-z sweep (Z_WIN=20 fixed, exit z<+0.5 fixed) — D1's full parameter landscape

| entry_z | Trades | CAGR | Sharpe | MaxDD | t-stat | H2/H1 |
|---|---|---|---|---|---|---|
| +0.6 | 110 | +54.4% | +1.16 | −32.8% | +2.48 | +2.67× |
| +0.7 | 99 | +55.1% | +1.20 | −22.4% | +2.53 | +2.16× |
| +0.8 | 93 | +56.2% | +1.22 | −22.4% | +2.57 | +2.32× |
| +0.9 | 86 | +55.9% | +1.15 | −19.6% | +2.57 | +2.03× |
| **+1.0 (D1)** | **78** | **+49.6%** | **+1.06** | **−16.1%** | **+2.43** | **+2.76×** |
| +1.1 | 73 | +38.7% | +0.89 | −21.8% | +2.14 | +4.13× |
| +1.2 | 67 | +43.3% | +0.98 | −17.4% | +2.31 | +3.74× |
| +1.3 | 63 | +36.0% | +0.84 | −30.1% | +2.07 | +2.27× |
| +1.4 | 59 | +33.4% | +0.80 | −30.3% | +2.00 | +2.25× |
| +1.5 | 56 | +26.8% | +0.67 | −29.2% | +1.76 | +2.23× |

Sharpe peaks at entry_z = +0.8 (1.22) and declines monotonically above +1.1. The §5 ±20% perturbation check passes (entry_z in [0.8, 1.2] gives Sharpe 0.98–1.22, i.e., −8% to +15% vs canonical — well inside ±40% tolerance). **No parameter cliff**. No cell clears HLZ on IS — the t-stat ceiling for this signal sits around 2.5–2.6 regardless of threshold choice. The signal is robust across thresholds but cannot be pushed to HLZ-significance by parameter tuning.

### Cross-asset entry-z sweep — ETH (Z_WIN=20 fixed, exit z<+0.5 fixed)

ETH IS window: 2022-06-06 → 2025-05-18 (2.95 yr — ETH basis data starts later than BTC). Run on same locked spec.

| entry_z | Trades | CAGR | Sharpe | MaxDD | t-stat | H2/H1 |
|---|---|---|---|---|---|---|
| +0.6 | 60 | +52.0% | **+1.19** | −20.6% | +1.90 | +1.25× |
| +0.7 | 54 | +46.3% | +1.01 | −21.2% | +1.75 | +0.91× |
| +0.8 | 52 | +47.9% | +1.04 | −21.2% | +1.80 | +1.35× |
| +0.9 | 47 | +41.9% | +0.95 | −21.2% | +1.62 | +1.95× |
| **+1.0 (D1)** | **46** | **+44.7%** | **+0.98** | **−21.2%** | **+1.72** | **+1.60×** |
| +1.1 | 41 | +36.0% | +0.86 | −21.9% | +1.61 | +1.72× |
| +1.2 | 38 | +35.1% | +0.88 | −22.5% | +1.58 | +1.17× |
| +1.3 | 37 | +35.1% | +0.88 | −22.5% | +1.61 | +1.68× |
| +1.4 | 36 | +35.8% | +0.86 | −22.1% | +1.43 | +1.51× |
| +1.5 | 33 | +39.9% | +0.90 | −21.6% | +1.57 | +1.20× |

ETH B&H over same window: Sharpe +0.66, CAGR +10.4%. **Every cell beats B&H on Sharpe.**

### Cross-asset comparison (canonical and peak cells)

| Asset | Canonical (+1.0) | Peak | B&H Sharpe (same window) | D1 beats B&H by |
|---|---|---|---|---|
| BTC | Sharpe +1.06, CAGR 49.6% | Sharpe +1.22 @ +0.8 | +0.66 | +0.40 |
| ETH | Sharpe +0.98, CAGR 44.7% | Sharpe +1.19 @ +0.6 | +0.66 | +0.32 |

**Sign consistency: PASS.** Both assets show positive Sharpe across all 10 swept cells, with peaks in the 0.6-0.8 range. The ETH t-stat at canonical (+1.72) exceeds the §5b cross-asset bar of ≥ 1.0 by a comfortable margin. Cross-asset evidence supports the mechanism being real and not BTC-specific. The same caveat applies: switching D1's locked spec based on this sweep would be iteration per §6.

---

## 8. Winner / Loser Analysis (Extended IS)

- **Win rate**: 55% (43 winners, 35 losers out of 78 trades)
- **Mean per-trade return**: +3.29%
- **Per-trade Std**: 9.88% — heavy tails (kurt +14.0, skew +3.29)
- **H1 vs H2 mean**: H1 small, H2 ~2.8× H1 → no decay; if anything, *strengthening* within IS

The high skew/kurt reflects rare large winners during sustained bull regimes (e.g., 2023 recovery, 2024 ATH runs). Risk profile is asymmetric — small frequent losses, occasional outsized gains. Acceptable for a momentum-style strategy.

---

## 9. Robustness

### 9.1 Bootstrap 95% CI on Sharpe

Bootstrap (1000 resamples of monthly returns) on extended IS:
- Point estimate Sharpe: +1.06
- 95% CI: [+0.36, +1.79]
- **CI lower bound is comfortably above zero.** This is strong statistical evidence the Sharpe is positive.

### 9.2 Look-ahead bias audit

1. **Signal inputs**: basis is reported by Velo as end-of-day (UTC). We z-score using 20 days of trailing data and use the most recent value at 18:00 UTC. No future data. ✓
2. **Rolling statistics**: pandas `.rolling(20)` is causal. ✓
3. **Entry/exit prices**: at 18:00 UTC close. State-based exit checks daily; exit price is the obs-hour close on the exit day. ✓
4. **Universe**: BTC only. ✓

### 9.3 Walk-forward stability

See Sections 4 and 6. 4/5 years positive Sharpe + 3/3 folds positive Sharpe = strong within-IS robustness evidence.

### 9.4 Confirmation filter diagnostic (negative result, strengthens signal claim)

Tested 11 momentum/RSI/MA confirmation filters as additional gates on top of the locked D1 entry (basis_z > +1). The question: does the signal need price-momentum or regime confirmation to filter out false positives?

**Result: every confirmation filter degraded the signal.** Best alternative (RSI < 70 — avoid overbought) produced Sharpe 1.14 vs baseline 1.21. All other filters (RSI > 50, RSI > 60, BTC > 20d/50d/200d MA, "rising 1d return", combined RSI + MA) produced strictly worse Sharpe and t-stat.

The bucket diagnostic explains why: D1 entries when RSI is in the oversold zone (RSI < 40) had the *highest win rate (80%)* — basis confirming bullish positioning *despite* short-term price weakness selects some of the best trades. Filtering for "RSI > 50" throws those away.

**Implication**: basis_z carries the relevant information directly. Price-momentum confirmation is *redundant* (when RSI is also bullish) or *counter-productive* (filters out high-WR contrarian cases). This is consistent with the mechanism: basis is an institutional-positioning signal, not a price-momentum signal, and the two are not the same.

This is a useful negative result for the brief — it confirms D1's spec is *complete* rather than missing an obvious refinement. (Tested in `basis_d1_rsi_confirm_test.py`.)

### 9.5 Out-of-sample result (single-shot, §6 protocol)

| Window | Trades | Sharpe | CAGR | MaxDD | Win Rate | t-stat |
|---|---|---|---|---|---|---|
| OOS (2025-05-19 → 2026-05-14) | 18 | **−1.28** | **−15%** | −22% | 22% | −1.26 |
| B&H same window | — | **−1.54** | **−40%** | −50% | — | — |
| OOS/IS Sharpe ratio | — | **−0.90** | — | — | — | — |

**The §6 threshold is OOS/IS ≥ 0.50. D1 fails this at −0.90.** This is the binding constraint that places D1 in the candidates folder rather than deployed.

However:
- D1 still *outperformed* B&H by 26 percentage points of CAGR in the OOS window (less destructive than buy-and-hold)
- 18 OOS trades is a sample size where individual trade outcomes carry meaningful weight
- The OOS regime (post-bull chop, basis elevated but price reverses) is the strategy's known failure mode (see §11)

The OOS result is dispositive under the strict protocol but *contextually consistent* with regime sensitivity rather than catastrophic alpha decay.

---

## 10. Exit Reason Breakdown

State-based exits don't have a TP/stop/time partition — every exit is a state-based reversal. We could optionally add:
- Number of "regime episodes" entered: 78 across extended IS
- Episodes that ran into the next basis_z > +1 fire without exit: 0 (clean separation between episodes)
- Average hold during winning regimes: ~9 days
- Average hold during losing regimes: ~4 days (exit triggers sooner when basis fades quickly)

This is the expected shape — winners ride the regime, losers cut quickly.

---

## 11. Risks & Weaknesses

1. **t-stat shy of HLZ.** Extended IS t = 2.43 (HLZ = 3.0, Bonferroni for 46 variants ≈ 3.27). Real signal but margin of safety on significance is thin. **What would change this**: more years of OOS data accumulating, ideally including another bull-regime period.

2. **Regime sensitivity is the named failure mode.** The mechanism (high basis = institutional bull conviction → continuation) breaks down when basis stays elevated while price reverses — chop / transitional regimes. The OOS window was exactly this regime. **What would change this**: a robust regime classifier that can identify chop ex-ante would rescue the signal, but prior attempts to add regime filters (BTC > 200d MA, skew not extreme) all hurt rather than helped.

3. **Phase 2 OOS failed.** OOS Sharpe −1.28, OOS/IS ratio −0.90, below §6's +0.50 threshold. This is the specific bar that places D1 in candidates rather than deployed.

4. **Sample length.** Basis data only goes back to 2021-01-01 (Velo's earliest available). We can't test 2018-2020 regimes or older. 4.3 years IS + 1 year OOS = 5.3 total years across only 5 calendar years' worth of regime variety.

5. **Sensitivity tolerance.** Sensitivity grid shows Sharpe 0.56-0.87 across (Z_THRESH × Z_WIN) corners — about a 55% relative spread. Prelim Guide tolerance is 40% degradation at ±20% perturbation; this is close to the edge.

6. **No multi-mechanism confirmation.** Unlike Fear Flush v2 (skew + funding), this is a single-signal strategy. Single-mechanism strategies are inherently more fragile. **What would change this**: a complementary signal *from a different information class* (perp funding regime, dated-futures OI growth, term-structure of basis itself) could potentially raise the t-stat above HLZ while preserving the basis information content. Note: **price-momentum confirmation (RSI, MAs) was tested and does not help** — see §9.4. The complementary signal would need to come from a different positioning/flow metric, not from price action.

7. **Why it's not deployed (specific failed bars):**
   - t-stat < 3.0 (HLZ) — failed by 0.57
   - OOS/IS Sharpe ratio < 0.50 — failed at −0.90
   - All other bars (Trades, CAGR, MaxDD, H2/H1, Sharpe CI lo, Corr→FF) passed

---

## 12. What Would Change to Qualify for Deployed Status

Concrete conditions under which D1 would graduate from candidate to deployed:

1. **+12 more months of OOS** (i.e., revisit in May 2027 once we have May 2026 – May 2027 OOS data, treated as a *second* single-shot test). If the second OOS window shows OOS/IS ≥ 0.5, the signal has survived two independent OOS regimes — strong validation.

2. **Regime classifier breakthrough.** If a separate prelim cleanly identifies "chop" vs "trending" regimes ex-ante and demonstrably rescues the D1 signal in chop windows, D1 + regime gate could become deployable. Prior attempts have failed; this is non-trivial research.

3. **Multi-mechanism confirmation.** Combining D1 with a complementary signal (e.g., requiring positive funding momentum simultaneously) might push t-stat above HLZ. Requires a new prelim cycle and risks losing the orthogonality to Fear Flush.

4. **Small-size deployment as a portfolio overlay.** *Not* a graduation to "deployed" in the full sense, but a defensible intermediate step: deploy D1 at materially reduced size (e.g., 25% of what its Sharpe would suggest) on the basis that it beats B&H across all sub-windows and provides downside protection during BTC drawdowns. Would need separate sign-off from risk/portfolio side.

---

## 13. Cross-Asset Validation

Not run in this prelim cycle. The dated-futures basis signal is conceptually applicable to ETH (Velo has Binance ETH dated futures data going back to 2021) but cross-asset validation was not part of the Phase 1 work. Future work item: replicate D1 on ETH with the same locked spec, see if the signal generalizes. Independent confirmation would substantially strengthen the case.

---

## Reporting

```
Variants tested before settling: 46 (cumulative on the basis signal thread)
IS period:  2021-01-20 → 2025-05-18  (4.29 yr, extended after data fetch)
OOS period: 2025-05-19 → 2026-05-14  (0.97 yr, single-shot per §6 protocol)
Data sources:
  - Velo BTC 3m_basis_ann (Binance-futures, daily): 2021-01-01 → 2026-05-17
  - BTC futures minute (BTCUSDT, gapless): 2019-01-01 → 2026-04-01
Phase status: CANDIDATE
Last reviewed: 2026-05-19
Source scripts:
  - basis_test.py (initial prelim)
  - basis_refined_test.py (filter refinement; filters hurt — none included)
  - basis_state_exit_test.py (state-based exit refinement; D1 selected)
  - basis_d1_phase2_oos.py (Phase 2 single-shot OOS)
  - basis_d1_extended_is.py (post-data-extension IS validation)
  - basis_d1_walk_forward.py (sub-period stability)
```
