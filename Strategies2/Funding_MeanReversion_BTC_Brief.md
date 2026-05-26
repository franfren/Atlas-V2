# BTC Funding-Rate Mean-Reversion — FAILED PRELIM

**Date shelved**: 2026-05-18
**Status**: 1 of 6 must-pass cleared. Strategy was profitable 2020–2024 but decayed into 2025–2026.
**Source files**: `funding_meanrev_prelim.py`, `funding_data/prelim_report.md`
**Cross-ref**: Companion test to the IV × Funding combo in `iv_fr_strategy_*.csv` (which uses funding as an input, not a standalone signal).

---

## Hypothesis

Binance BTC perpetual funding spikes (top/bottom rolling-z-score quantiles) mark crowded positioning that mean-reverts. Take the contrarian directional position via the perp itself — when funding is extremely positive (longs paying shorts), short the perp; when extremely negative, long. Capture two P&L sources together: funding income (collecting what the crowded side pays) plus price mean-reversion (crowded positioning tends to unwind).

## Implementation

- **Signal**: rolling z-score of daily-aggregated funding rate (3× 8h settlements = 1 day).
- **Sweep**: z_window ∈ {30, 60, 90} × mode {binary, continuous} × threshold {1.0, 1.5, 2.0} for binary. 12 variants total.
- **Position**: binary mode → position = −sign(z) when |z| > threshold; continuous mode → position = clip(−z, −1, +1).
- **P&L**: position × (log_return_perp − daily_funding_rate). Long pays positive funding; short collects.
- **Cost**: 5 bps per side (10 bps round-trip) — realistic Binance perp taker fees.
- **Sample**: 2020-04-01 → 2026-03-29 (6 years).
- **OOS holdout**: 2025-03-29 → 2026-03-29 (last 12 months).

## Headline result — Finalist (z90 binary, threshold 1.0)

| Metric | Value |
|---|---|
| Sharpe (monthly) | 0.46 |
| Sharpe 95% CI | [−0.32, +1.15] (50d block bootstrap) |
| CAGR | 15.0% |
| Max drawdown | −37.1% |
| t-stat (per-trade) | 1.54 |
| Trade count | 248 |
| % time in market | 29% |
| α (annl) vs BTC | +19.1% |
| β vs BTC | +0.00 |
| H2/H1 | 0.65 |

## Why this failed — alpha decay

The walk-forward result is the smoking gun:

| Fold | OOS period | Sharpe (mo) | AnnRet | MaxDD |
|---|---|---|---|---|
| 1 | 2020-04 → 2021-09 | 0.44 | 15.6% | −37.1% |
| 2 | 2021-09 → 2023-03 | 0.89 | 24.1% | −20.6% |
| 3 | 2023-03 → 2024-09 | **1.06** | **32.2%** | −25.4% |
| 4 | 2024-09 → 2026-03 | **−0.35** | **−8.1%** | −28.3% |

Strategy compounded cleanly through 2024-09, peaking at Sharpe 1.06 in Fold 3. Fold 4 (2024-09 onward) collapsed to negative Sharpe.

Consistent with the classic story of a well-known anomaly being traded out:
- 2020–2022: retail-heavy crypto perps with sparse institutional arb. Funding spikes were directionally informative.
- 2023–2024: institutional flow expanding (ETFs approved, basis-trade desks). Funding rates still mean-reverted but with reduced predictive power.
- 2024–2026: market matured. Funding-basis spreads tighter, institutional arbitrageurs picking off the same signal we're trading.

## Must-Pass Checklist

| Check | Value | Pass? |
|---|---|---|
| t-stat ≥ 3 (per-trade) | 1.54 | ✗ |
| Trade count ≥ 50 | 248 | ✓ |
| CAGR ≥ 30% | 15.0% | ✗ |
| MaxDD ≤ 30% | −37.1% | ✗ (-7pp over the bar) |
| OOS Sh ≥ 50% IS | OOS 0.02 / IS 0.52 = 0.03× | ✗ (catastrophic) |
| H2/H1 ≥ 0.9 | 0.65 | ✗ |

**1 of 6 must-pass cleared.**

## Other findings worth noting

- **Threshold counterintuitive**: looser threshold (|z|>1.0) outperformed tighter (|z|>2.0). The "meaningfully crowded" signal is in moderate-extreme funding events, not just the tails. Sharpe at t=2.0 is −0.50 across all z-windows.
- **β = 0.00** when it worked: the funding signal is genuinely orthogonal to BTC directional. α was +19% with zero beta — exactly the property that would have made it valuable in a multi-strategy book. Sadly that disappeared in 2025-26.
- **Sensitivity is reasonable**: across ±50% on z_window (45-135 days), Sharpe ranges 0.06-0.46. Not parameter-cliff. The result isn't curve-fit, the underlying signal really did decay.
- **Best in bear regime** (Sharpe 0.65, AnnRet 40%), bad in bull (Sharpe -0.06, AnnRet 2.8%) and transitions (-0.22, -7.4%). Consistent with funding spikes being more directional during stress.

## Lessons recorded

1. **Funding-rate carry strategies have likely been arbitraged out on BTC**. Any future strategy in this space needs to either:
   - Target newer / less liquid coins (where the anomaly might still exist)
   - Find a more sophisticated signal (funding + other features, regime-conditioned)
   - Be open about its limited shelf life
2. **Walk-forward catches alpha decay that single-holdout OOS misses**. Single-OOS would have shown 0.02 here; the 4-fold walk-forward shows the clean progression 0.44 → 0.89 → 1.06 → −0.35. Use walk-forward by default for any anomaly-based strategy.
3. **β = 0 + α = +19% looked very attractive when it worked**. The portfolio-orthogonality property is real and valuable — when (if?) we find a similar signal that still has alpha, it would be a high-value addition. The funding anomaly itself is the dead end here, not the structure.

## Possible save attempts (NOT pursued)

- Apply to **ETH or SOL perps** instead of BTC. Hyperliquid funding data exists for both back to 2023-05. Smaller / less liquid markets may still have an unarbitraged version of the signal. Worth a quick check on shorter sample. Note: 3-year sample may not pass `trade count ≥ 50` cleanly.
- **Funding × IV combo**: combine funding-rate z-score with IV z-score. The existing `iv_fr_strategy_*.csv` work explored this — worth re-examining if it's holding up better than pure funding.
- **Funding rate of change** (Δfunding) rather than level: a "funding momentum" signal. Different anomaly.

None of these are the prelim → deep-dive pipeline working as designed; they're new strategy ideas dressed in the funding signal. Each would require its own prelim from scratch.

## Final verdict

Funding-rate mean-reversion **was real on BTC perps through 2024**, generating Sharpe ~1.0 with β = 0 and meaningful α. It decayed in 2024-2026 as the crypto perp market matured. Strategy **SHELVED**. Reusable artifacts (`funding_meanrev_prelim.py`, the per-trade t-stat machinery, the walk-forward harness) kept for future funding-related work.

---

**Variants tested**: 12
**IS period**: 2020-04-01 → 2025-03-29
**OOS period**: 2025-03-29 → 2026-03-29
**Data source**: Binance BTC perp funding (8h settlements); BTC futures daily close.
