# How we allocate capital across strategies

## The portfolio

The portfolio combines all currently **Approved** strategies. Watchlist
strategies do not enter the portfolio until IC §C sign-off (2 of 3 IC).

Today: A1 BTC Combined OR + A2 Fear Flush.

## Weighting rule: Equal Risk Contribution (ERC)

Each strategy is sized so it contributes the **same amount of risk** to the
portfolio. A more volatile strategy gets a smaller weight; a calmer one gets
a larger weight. ERC uses the full covariance matrix, so strategies that
move together get downweighted as a pair — they don't get to crowd out
genuine diversifiers.

This is different from:

- **Equal weight** (1/N): treats a 30%-vol strategy and a 5%-vol strategy
  the same, letting the high-vol one dominate the portfolio's swings.
- **Inverse-vol** (naive risk parity): sizes by vol alone, ignores
  correlations. Fine for 2 uncorrelated sleeves, but mis-allocates when
  two sleeves correlate at +0.4 or higher.
- **Max-Sharpe / Markowitz**: requires expected-return estimates, which
  are notoriously noisy. We deliberately don't use these.

## Lookback and rebalance frequency

- **Lookback for vol / correlation estimation**: 90 calendar days (trailing)
- **Rebalance frequency**: monthly (last business day)
- **Warmup**: weights aren't computed for the first 90 days after portfolio
  inception — there's not enough history yet. During warmup, the system
  defaults to equal-weight.

## What weights respond to

- A strategy's volatility changes meaningfully over 90 days → its weight
  drifts at the next rebalance
- Correlation between sleeves shifts → ERC reallocates to keep risk
  contributions equal
- A new strategy gets IC §C approved and added to the config → it enters at
  the next rebalance

## What we don't use

- Expected returns (too sensitive to noisy means)
- Leverage at the portfolio level (weights ≥ 0, sum to 1.0)
- Shorting at the portfolio level
- Drawdown targets (we monitor MDD; we don't optimize for it directly)

## Known limitation: sparse-firing strategies

A strategy that fires rarely (e.g., Fear Flush, ~5-10 times per year) can
have a deceptively low rolling-90-day volatility — most days in the window
are zero. ERC may overweight such a strategy until its next active period.

If this becomes a binding constraint as the catalog grows, options are:
- Lengthen the lookback (252 days = 1 year) for sparse sleeves
- Compute vol only over firing days, scaled by frequency
- Add a minimum-firing filter before a sleeve enters the rebalance

For the current 2-sleeve book, this manifests as occasional months where
A1 receives 0% weight when its 90-day volatility looks unusually
concentrated. The rolling rebalance corrects back to ~38% / 62% within
1-2 months.

## Example (current production weights, 2026-03-31 rebalance)

- A1 BTC Combined OR — **38.3%**
- A2 Fear Flush — **61.7%**

At these weights, A1 and A2 each contribute roughly equally to portfolio
variance, despite A1's higher individual vol (20.4% annualized) than A2
(16.1%). Their correlation is -0.01 — essentially zero — so the ERC weights
are very close to what naive inverse-vol would produce.

## Where to see current state

- `monitoring/PORTFOLIO_REPORT.md` (or `.docx`) — current weights, weight
  history (last 12 rebalances), full performance metrics, stress tests
- Refresh: `python3 strategies/portfolio_report.py production`

## Implementation reference

- Weights: `strategies/_portfolio.py::weight_erc()` (solves ERC via SLSQP)
- Schedule: `strategies/_portfolio.py::rolling_rebalance_schedule()`
- Config: `strategies/portfolio_configs/production.json`
- Full methodology + limitations: `PORTFOLIO_GUIDE.md`
