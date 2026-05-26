# Portfolio Report — Production

**Generated**: 2026-05-25 11:59  
**Weighting method**: `erc`  
**Rebalance**: rolling — 90-day trailing window, `ME` frequency  
**Inclusion policy**: Only fully Approved strategies enter the portfolio. Watchlist strategies are NOT in the portfolio until promoted to Approved by IC §C sign-off (2 of 3 IC). See `monitoring/PORTFOLIO_GUIDE.md`. See `monitoring/ALLOCATION_METHOD.md` for how weights are computed.

---

## Sleeves

| id | name | weight | start | end | days | sharpe | cagr | mdd | ann_vol |
|---|---|---|---|---|---|---|---|---|---|
| A1 | BTC Overnight (Combined OR) | 38.3% | 2019-01-01 | 2026-04-01 | 1514 | +1.60 | +42.0% | -20.8% | 20.4% |
| A2 | Fear Flush | 61.7% | 2019-01-01 | 2026-04-01 | 2642 | +0.85 | +18.5% | -10.3% | 16.1% |

## Current weights (most-recent rebalance)

| sleeve | weight | weight_pct |
|---|---|---|
| A1 | 0.3826 | 38.3% |
| A2 | 0.6174 | 61.7% |

## Weight history (rolling rebalance — last 12 rebal dates shown)

| rebal_date | A1 | A2 |
|---|---|---|
| 2025-04-30 | 35.9% | 64.1% |
| 2025-05-31 | 48.4% | 51.6% |
| 2025-06-30 | 48.8% | 51.2% |
| 2025-07-31 | 28.2% | 71.8% |
| 2025-08-31 | 0.0% | 100.0% |
| 2025-09-30 | 28.6% | 71.4% |
| 2025-10-31 | 27.2% | 72.8% |
| 2025-11-30 | 17.0% | 83.0% |
| 2025-12-31 | 0.0% | 100.0% |
| 2026-01-31 | 34.7% | 65.3% |
| 2026-02-28 | 37.8% | 62.2% |
| 2026-03-31 | 38.3% | 61.7% |

*Total rebalance dates in history: 84. Full schedule available via `Portfolio.weight_history()`.*

## Combined Portfolio Metrics (common-overlap window)

- **Window**: 2019-01-01 → 2026-04-01  (1514 days)
- **Sharpe (daily)**: +1.37
- **Sortino**: +1.19
- **CAGR**: +21.7%
- **MaxDD**: -10.4%
- **Longest underwater**: 211 days
- **Total return**: +126.0%
- **Ann. vol**: 11.5%
- **Win-day %**: 30.1%
- **Best day / Worst**: +7.68%  /  -5.64%

## Sleeve correlation matrix (common-overlap window)

|  | A1 | A2 |
|---|---|---|
| A1 | 1.00 | -0.0100 |
| A2 | -0.0100 | 1.00 |

## Monthly returns (%)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Year |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2019 | +0.4 | +1.7 | +0.3 | +2.9 | -0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +5.3 |
| 2020 | +0.0 | -0.0 | -0.0 | +0.0 | -0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | -0.0 | -0.0 | +0.0 |
| 2021 | -0.0 | +0.0 | -0.0 | +0.0 | +0.0 | +2.9 | +10.6 | -0.3 | +1.6 | +0.2 | -0.0 | -1.5 | +13.8 |
| 2022 | -0.4 | -2.4 | +7.9 | -0.9 | -1.0 | -5.6 | +0.5 | +1.2 | -0.9 | -1.5 | -1.0 | +0.6 | -3.9 |
| 2023 | +8.2 | -3.7 | +3.8 | +2.6 | +0.0 | +2.7 | +1.3 | -6.8 | +1.0 | +6.3 | +1.7 | +3.0 | +21.1 |
| 2024 | +4.5 | +4.8 | +6.8 | +1.2 | +7.5 | +3.6 | +0.9 | +0.7 | +0.5 | +2.1 | +0.4 | +1.9 | +40.8 |
| 2025 | +1.2 | -0.3 | +0.9 | +2.6 | +3.1 | -0.9 | +1.7 | +0.2 | +1.3 | +0.3 | +2.2 | +0.6 | +13.6 |
| 2026 | +0.9 | +0.1 | +0.5 | -0.0 | — | — | — | — | — | — | — | — | +1.4 |

## Annual summary

| year | months | return | sharpe_mo | best_mo | worst_mo | win_mo_pct |
|---|---|---|---|---|---|---|
| 2019 | 12 | +5.3% | +1.65 | +2.9% | -0.0% | +91.7% |
| 2020 | 12 | +0.0% | +0.92 | +0.0% | -0.0% | +58.3% |
| 2021 | 12 | +13.8% | +1.23 | +10.6% | -1.5% | +58.3% |
| 2022 | 12 | -3.9% | -0.32 | +7.9% | -5.6% | +33.3% |
| 2023 | 12 | +21.1% | +1.45 | +8.2% | -6.8% | +83.3% |
| 2024 | 12 | +40.8% | +4.08 | +7.5% | +0.4% | +100.0% |
| 2025 | 12 | +13.6% | +3.14 | +3.1% | -0.9% | +83.3% |
| 2026 | 4 | +1.4% | +3.07 | +0.9% | -0.0% | +75.0% |

## Worst 10 months (risk-of-loss profile)

| month_end | return |
|---|---|
| 2023-08 | -6.8% |
| 2022-06 | -5.6% |
| 2023-02 | -3.7% |
| 2022-02 | -2.4% |
| 2022-10 | -1.5% |
| 2021-12 | -1.5% |
| 2022-05 | -1.0% |
| 2022-11 | -1.0% |
| 2025-06 | -0.9% |
| 2022-04 | -0.9% |

## Regime split (BTC > 200d MA + RV regime)

| regime | days | sharpe | cagr | mdd | total_return |
|---|---|---|---|---|---|
| bull | 881 | +2.03 | +25.3% | -3.4% | +72.4% |
| bear | 965 | +0.02 | +4.3% | -11.1% | +11.8% |
| chop | 102 | +0.02 | +4.3% | -2.8% | +1.2% |
| other | 754 | +0.53 | +8.2% | -4.2% | +17.6% |

## Stress tests (named historical windows)

| window | desc | days | return | sharpe | mdd | worst_day |
|---|---|---|---|---|---|---|
| COVID_2020_Q1 | Pandemic crash + recovery | 35 | -0.0% | -950428.68 | -0.0% | -0.0% |
| MAY_2021_CRASH | China-mining-ban / Tesla-flip BTC -55% | 52 | +13.8% | +5.57 | -0.9% | -0.9% |
| LUNA_TERRA_2022 | LUNA/UST collapse + 3AC fallout | 44 | -7.6% | -5.79 | -8.1% | -1.8% |
| FTX_NOV_2022 | FTX collapse, contagion + Alameda unwind | 44 | -0.7% | -1.15 | -2.4% | -1.5% |
| BANKING_MAR_2023 | SVB / Signature / Credit Suisse | 26 | +3.8% | +5.09 | -1.5% | -1.5% |
| ETF_LAUNCH_2024 | IBIT/FBTC launch, regime shift begins | 52 | +17.0% | +6.30 | -2.0% | -2.0% |
| AUG_2024_YEN_UNWIND | Yen carry unwind, BTC -25% in 2 weeks | 36 | -0.5% | -0.26 | -6.8% | -5.6% |
| POST_IBIT_2025 | Post-Trump-cycle macro repricing | 51 | +3.2% | +2.18 | -1.5% | -1.4% |
| FEB_2026_FLUSH | BTC 95k → 65k drawdown | 34 | +0.6% | +0.34 | -1.4% | -0.5% |

---

### How to refresh
```
cd strategies
python3 portfolio_report.py production
```

### How to admission-test a candidate against this portfolio
```
cd strategies
python3 portfolio_admit.py production csv:<candidate_daily_pnl.csv> "Candidate Name"
```

See `monitoring/PORTFOLIO_GUIDE.md` for the full methodology, inclusion policy, and limitations.