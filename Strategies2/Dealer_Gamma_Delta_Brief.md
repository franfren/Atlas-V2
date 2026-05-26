# Dealer Gamma / Net Dealer Delta — FAILED PRELIM

**Date shelved**: 2026-05-18
**Source files**: `dealer_delta_test.py`, `velo_btc_dealer_hourly.csv`
**Cross-ref**: `Novel_BTC_Strategies_Brief.docx` §10 (prior dealer-gamma dismissal, with stronger evidence now)

---

## Hypothesis

Dealer hedging flows in equity index options create well-documented reflexivity (GEX, "gamma flip"). When dealers are short gamma or extreme short delta, they must rebalance directionally — buying as price rises, selling as it falls — amplifying moves. The same mechanism should work for BTC: extreme dealer-positioning z-scores should signal continuation regimes.

## Implementation

- **Data**: freshly fetched **hourly** dealer metrics from Velo (`/api/v1/rows`, resolution=60) covering 5 years (2021-03-31 → 2026-05-17). This is materially better than the 4-year daily-aggregate file used in the prior failed test. Columns: `gamma_coins`, `call_delta_coins`, `put_delta_coins`, `vega_coins`.
- **Constructed signal**: `dealer_delta = −(call_delta_coins + put_delta_coins)` (dealers hold inverse of customer net delta). Z-scored against 20-day window.
- **Variants tested**: 8 main (gamma & dealer-delta z-extremes × long/short directions). Plus Fear Flush v2 as reference. No sensitivity grid run — none of the 8 variants warranted it.
- **Exit**: Fixed 5-day hold.
- **OOS holdout**: last 12 months.

## Results — must-pass scorecard

All 8 variants reported. Best by t-stat:

| Variant | t-stat | Trades | CAGR | Sharpe | MaxDD | H2/H1 | Corr→FF |
|---|---|---|---|---|---|---|---|
| **S1L: Long on gamma_z < −1** | **1.93** | 63 | 18.9% | 0.80 | −19.2% | 0.94× | +0.03 |
| S1S: Short on gamma_z < −1 | −2.42 | 63 | −16.4% | −1.14 | −66.4% | 0.95× | −0.03 |
| S2L–S4S: other 6 variants | ≤ 0.60 | 107–174 | ≤ 8% | ≤ 0.25 | −44 to −89% | erratic | ±0.06 |

None clears t ≥ 3, CAGR ≥ 30%, or Sharpe CI lo > 0. Only S1L passes the MaxDD bar.

For reference, Fear Flush v2 in the same engine: 77 trades, Sharpe 1.51, CAGR 37.3%, t=3.24.

## Why it failed

**The "data quality" excuse from the prior brief doesn't hold.** We re-tested with 5-year hourly data (vs. the original 4-year daily), tested without the confounding skew co-filter, and tested both signal classes (gamma + dealer delta) in both directions. The result is the same: faint best-case signal (S1L Sharpe 0.80), no deployable edge.

The structural reason — confirmed across mechanisms now — is that **BTC's hedging is fragmented across too many venues** (perps, dated futures, spot, alts). The dealer-flow → underlying-price channel that drives GEX in SPX is muted in crypto, because dealers can rebalance via perps without touching the spot or options market the signal measures. Compounding factors: retail-heavy options OI dilutes the "informed dealer being forced to rebalance" dynamic, and BTC's 24/7 trading eliminates the overnight-gap concentration of hedging flow.

The negative t-stat on S1S (−2.42) is itself a small informative finding: there *is* a directional effect at gamma extremes (low gamma → modest long bias), just nowhere near strong enough to deploy.

## What we learned

The most useful finding is **dealer-positioning signals are essentially uncorrelated with Fear Flush v2** (all 8 variants showed |corr| ≤ 0.06 to FF daily P&L). So *if* a future test ever surfaces edge in this data class, it would be a clean portfolio complement, not redundant alpha. But the orthogonality is moot without an edge to capture.

See `Learnings.md` → "Crypto market structure" for the cross-strategy synthesis (dealer delta + Amihud both failed for the same fragmented-hedging-venue reason).

## What would need to change to revisit

The bar to re-open is high — better data didn't change the result, which suggests the channel itself is weak. Possible future angles:
- **Concentrated-strike GEX (not aggregated)** — pull strike-level Deribit OI and compute gamma exposure relative to nearby strike clusters. Would test whether the failure is about aggregation, not mechanism.
- **As a regime overlay** — gate other strategies to fire only when dealer positioning is in a specific zone.
- **Cross-asset confirmation** — combine BTC dealer flow with ETH dealer flow to filter noise.

None worth pursuing without identifying a clean mechanistic reason the standalone signal should work given the fragmented-hedging evidence.

---

**Files retained**:
- `/Users/zizouturrell/sys-strategies/dealer_delta_test.py`
- `/Users/zizouturrell/sys-strategies/velo_btc_dealer_hourly.csv` (5.6 MB, the better-quality data we fetched)
