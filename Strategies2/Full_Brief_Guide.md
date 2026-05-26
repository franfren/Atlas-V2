# Full Brief Guide

Template and conventions for writing a complete strategy brief, calibrated to the structure used in `Fear_Flush_v2_Strategy_Brief.docx`.

Use this for **deployed strategies** and **candidate strategies** alike. The Prelim Backtest Guide covers what's needed to *clear* a research bar; this guide covers how to *document* a strategy once it has cleared (or come close enough to warrant inclusion in the candidates compendium).

---

## 1. Title page

A standalone first page with:

- **Strategy name** (large, bold) — e.g., "The Fear Flush v2"
- **One-line descriptor** — asset, mechanism class. Example: "BTC Skew + Funding Rate Strategy (Bias-Free, Clean 8hr Settlements)"
- **Signal one-liner** — the entry/exit rule in technical shorthand. Example: "Signal: Skew 3m z < −1.0 AND FR < FR_ma7 | Exit: DVOL/1500 TP + DVOL/1000 Stop (vol-adaptive) | Obs: 18:00 UTC"
- **Metadata footer** — generation date, leverage, costs, idle-capital treatment. Example: "Generated: 2026-05-17 | ZERO look-ahead bias | Velo skew read at 18:00 UTC | 1x leverage | 16bps RT costs | T-Bills @ 4.5%"

## 2. Executive Summary

**Four paragraphs.** Each ~3–5 sentences. No bullet lists in this section — paragraphs.

- **Paragraph 1 — Thesis (what the strategy is and why it should work).** State the contrarian/momentum/carry framing, the asset class, and the underlying mechanism. Should be readable by a non-quant in 30 seconds.
- **Paragraph 2 — Signal (the technical rule).** Spell out the entry condition, the exit condition, the observation hour, and the data sources for each input.
- **Paragraph 3 — Performance summary.** State the period, trade count, CAGR, Sharpe, Sortino, MaxDD, win rate, t-statistic, and HLZ/Bonferroni pass-fail. Include average hold and time-in-market.
- **Paragraph 4 — Design choices / key decisions.** List the 2-4 non-obvious choices that distinguish this version from naive alternatives.

## 3. Section 1 — Strategy Overview (key-value table)

A two-column table with one row per item:

| Field | Example value |
|---|---|
| Name | The Fear Flush v2 |
| Asset | BTC (perpetual swaps or futures) |
| Signal | Skew 3m z-score (20d) < −1.0 AND FR (3x 8hr settlements) < FR_ma7 |
| Observation + Execution | 18:00 UTC (14:00 ET) — observe and execute at same hour |
| Data Sources | Velo skew (read at 18:00 UTC), Binance 8-hourly FR (clean settlements only) |
| Exit | Vol-adaptive: DVOL/1500 take profit + DVOL/1000 stop loss. Max 21d. |
| Look-ahead bias | ZERO — FR uses only prior 24h of settled 8-hourly data. Skew read at obs hour. |
| Leverage | 1.0x |
| Cost | 16bps round-trip |
| Idle Capital | T-Bills @ 4.5% annualized |
| Non-overlapping | New signals skipped while in position |

## 4. Section 2 — Performance Summary

A key-value table with the full set of must-pass metrics from the Prelim Guide:

- Period (start → end, years)
- Trades (total, per year)
- CAGR
- Sharpe (monthly), with bootstrap 95% CI
- Sortino
- MaxDD, longest underwater days
- Win rate
- Per-trade Sharpe
- t-statistic, and HLZ pass/fail
- Avg hold (days)
- Time in market (%)
- Skewness, kurtosis of trade returns
- Max consecutive losses
- H2/H1 ratio
- Bonferroni-adjusted threshold for cumulative variants tested

## 5. Section 3 — Theoretical Foundation / Thesis

Two or three paragraphs explaining *why this mechanism should produce alpha*. Cover:

- **The economic intuition.** What market participants are doing that creates this opportunity? Who's on the other side of the trade?
- **Why the signal captures it.** How does the specific input metric correlate with the positioning/sentiment/regime state described above?
- **Why the strategy isn't arbitraged away.** Structural reasons (data access, execution timing, regulatory, behavioral) that make the edge persistent.

Cite academic references if applicable. Be honest about whether this is a *new* mechanism or a *known* one being applied with better data/timing.

## 6. Section 4 — Annual / Yearly Returns

A table with year-by-year breakdown: year, trades, return, win rate, max DD. Helps identify regime sensitivity. Complementary chart: bar chart of annual returns.

## 7. Section 5 — Monthly Returns + B&H Comparison

**Required for every brief.** Three components:

1. **Strategy monthly returns heatmap** (rows = year, columns = Jan–Dec, cells colored by sign/magnitude). Catches seasonality and clusters of losses/wins.

2. **B&H monthly returns heatmap for the same asset over the same window.** Use the asset the strategy actually trades (BTC for a BTC strategy, ETH for an ETH strategy, etc.). Same row/column structure as the strategy heatmap so they read side-by-side.

3. **Monthly excess return table** (strategy − B&H, per month). Highlights when the strategy added vs. detracted relative to passive exposure. This is the most informative single view for a portfolio reviewer — it shows *when* the strategy is earning its keep.

Also report the aggregate stats below the heatmaps:
- % of months with positive strategy return
- % of months strategy beats B&H
- Mean and std of monthly excess return
- Worst single month (strategy) and corresponding B&H month
- Best single month and corresponding B&H month

Rationale: aggregate stats (CAGR, Sharpe) hide the *timing* of returns. A strategy that matches B&H CAGR but earns it on different months provides genuine diversification; one that just clusters with B&H months does not. The monthly excess view is what separates those two cases.

## 8. Section 6 — Equity Curve + Signal Visualization

Two charts side-by-side or stacked:

- **Equity curve** of the strategy (cumulative return) vs B&H over the same window
- **Signal visualization** — the entry signal (skew z, basis z, etc.) plotted against price, with green dots on entries

## 9. Section 7 — Sensitivity Analysis

Tables showing how the strategy performs across parameter perturbations. The Prelim Guide says ±20% on each parameter. For each varied parameter, report a row with trades, Sharpe, CAGR, MaxDD, t-stat.

Highlight the canonical cell, and flag the parameter dimensions where performance is most sensitive (potential overfit risks).

## 10. Section 8 — Winner / Loser Analysis

Distribution of trade returns:

- **Histogram** of trade returns
- Mean winner / mean loser sizes
- Max consecutive losses
- H1 mean vs H2 mean (with H2/H1 ratio prominent — alpha decay check)

## 11. Section 9 — Robustness

Multiple sub-sections covering different validation angles:

- **Bootstrap 95% CI on Sharpe** (1000 resamples of monthly returns) — confirms the Sharpe is statistically distinguishable from zero
- **Look-ahead bias audit** — answer the four §3 questions from the Prelim Guide explicitly
- **Walk-forward / sub-period stability** — if applicable, show K-fold rolling-origin or yearly-bucket consistency
- **Out-of-sample result** — IS metrics, OOS metrics, OOS/IS ratio (per §6 protocol, this is a single-shot check)

## 12. Section 9b — Exit Reason Breakdown

Table showing what fraction of trades exited via each mechanism (TP, stop, max hold, state-based reversal). Useful for both calibration sanity (are stops being used as designed?) and capacity discussion (TP-heavy strategies generally scale better than stop-heavy ones).

## 13. Section 10 — Risks & Weaknesses

**Numbered list, 5-7 items.** Each item is a specific risk with a brief discussion:

1. **Data-window limitations** — sample length, period coverage, market regimes excluded
2. **Trade count and significance** — t-stat margin, sample-size adequacy
3. **Specific failure mode** — what regime would break the signal, and how would we know it's happening
4. **Concentration risk** — H2/H1 ratio, year-by-year variability
5. **Execution sensitivity** — slippage, fill assumptions, capacity concerns
6. **Correlation to existing book** — is this orthogonal, or does it just rebrand existing alpha?
7. **(If a candidate) Why it's not deployed** — specifically what bar(s) it failed, what would change to qualify

## 14. (Optional) Section 11 — V1 / Prior Version Comparison

If this is a refinement of a prior strategy (v1 → v2), include a section that:
- Describes what the prior version did
- Notes what changed and why
- Shows v1 vs v2 metrics side-by-side

Do NOT include language that frames the prior version as broken — describe it as the design that informed this version. (See Learnings.md re: not naming prior-version mistakes.)

## 15. (Optional) Section 12 — Cross-Asset Validation

If the same methodology can be applied to a related asset (e.g., ETH for a BTC strategy), include:

- 12.1 Results table
- 12.2 Year-by-year on the second asset
- 12.3 Exit reason breakdown
- 12.4 Same-period comparison (with the original asset)
- 12.5 Caveats specific to the cross-asset application

## 16. Required reporting template (end of brief)

Every brief ends with:

```
Variants tested before settling: X (cumulative on this signal thread)
IS period:  YYYY-MM-DD → YYYY-MM-DD
OOS period: YYYY-MM-DD → YYYY-MM-DD  (single-shot per §6 protocol)
Data sources:
  - <data source name>: <date range>
  - <data source name>: <date range>
Phase status: DEPLOYED / CANDIDATE / FAILED
Last reviewed: YYYY-MM-DD
```

## 17. Style conventions

- **Tone**: direct, technical, no marketing. The reader is a quant or risk reviewer.
- **No emojis** (unless the user explicitly asks for them).
- **No padding**. Every section should add information; if a section would just restate the executive summary, drop it.
- **Numbers**: always state units. Percentages to 1 decimal place for returns; t-stats to 2 decimals; Sharpe to 2 decimals.
- **Format**: markdown source preferred; convert to .docx for distribution. Keep both versions in sync.
- **Charts**: PNG, 150 DPI, embedded in the docx. Save source script + chart PNGs in a sibling `charts_<strategy>/` folder.

## 18. What distinguishes a CANDIDATE brief from a DEPLOYED brief

For candidates (this is the new category — see `candidates/README.md`):

- **Phase status field** is explicit ("CANDIDATE — Phase 2 OOS failed in 12-month window; walk-forward shows X")
- **Section 10 Risks** must include a "Why it's not deployed" item
- **Section 9 Robustness** must include the full IS + OOS + walk-forward comparison, not just IS
- **Add a "What would change to qualify" section** — concrete conditions under which the candidate would graduate to deployed status (e.g., 12 more months of positive OOS, or a regime classifier that demonstrably rescues the signal)
- The brief should be honest about the bar(s) the candidate failed, not gloss them
