# [STRATEGY NAME] — [PHASE STATUS]

**Asset(s)**: [BTC / ETH / etc.]
**Mechanism class**: [skew / basis / event / on-chain / positioning / etc.]
**Author**: [Andy / Phil / Peter / Folivavelez]
**Date created**: YYYY-MM-DD
**Brief version**: vN (note prior versions if any)

> **One-line summary**: [the strategy in 25 words or less]

---

## 1. Executive Summary

[One paragraph: the mechanism, the headline IS Sharpe / CAGR / MaxDD, the OOS result, whether it clears prelim bars, the cross-asset evidence if applicable, and the bottom-line recommendation. ~150 words.]

---

## 2. Performance Summary

### 2.1 In-Sample (IS)

| Metric | Value |
|---|---|
| Period | YYYY-MM-DD → YYYY-MM-DD (X.XX yr) |
| Trades | N (N/yr) |
| Avg hold | N days |
| Time in market | N% |
| CAGR | ±N% |
| Sharpe (monthly, rf=4.5%) | ±N.NN [95% CI ±N.NN → ±N.NN] |
| MaxDD | -N.N% |
| Longest underwater | N days |
| Win rate | N% |
| Per-trade Sharpe | ±N.NN |
| t-statistic | ±N.NN — passes/fails HLZ (3.0) by Δ |
| H2/H1 | N.NN× |
| Variants tested on this signal | N (Bonferroni threshold ~N.NN) |

### 2.2 Out-of-Sample (OOS)

| Metric | Value |
|---|---|
| Period | YYYY-MM-DD → YYYY-MM-DD |
| Sharpe | ±N.NN |
| CAGR | ±N% |
| MaxDD | -N.N% |
| OOS/IS Sharpe ratio | N.NN× — passes/fails §6 (≥0.50) |
| t-stat | ±N.NN |

### 2.3 §5b Cross-Asset (if applicable)

| Asset | IS Sharpe | t-stat | OOS Sharpe | Verdict |
|---|---|---|---|---|
| [primary] | ±N.NN | ±N.NN | ±N.NN | — |
| [validator] | ±N.NN | ±N.NN | ±N.NN | STRONG / MODERATE / WEAK / FAIL |

### 2.4 Benchmarks

| Benchmark | Period | Sharpe | CAGR | MaxDD |
|---|---|---|---|---|
| Buy & Hold | (same as IS) | | | |

### 2.5 Regime-conditional diagnostic (DIAGNOSTIC ONLY — does not change pass/fail)

> **Process rule**: Section §3.5 (regime dependency hypothesis) MUST be filled in
> **before** §2.5 is computed. Pre-registering the hypothesis prevents post-hoc
> selection of regime cuts that flatter the strategy.

Run `strategies/regime_diagnostic.py` against the strategy's daily returns and
report the per-regime decomposition for both IS and OOS windows. Regime taxonomy
is the project standard from `strategies/regime_classifier.py` (3 price × 2 vol
= 6 cells; see file for exact definitions). DO NOT introduce custom regimes for
the report — only the standard cells.

#### 2.5.1 In-sample by regime

By PRICE regime:

| Regime | N days | TIM | Ann return | Sharpe | Hit rate | Contribution (pp) |
|---|---|---|---|---|---|---|
| bull |  |  |  |  |  |  |
| chop |  |  |  |  |  |  |
| bear |  |  |  |  |  |  |

By VOL regime:

| Regime | N days | TIM | Ann return | Sharpe | Hit rate | Contribution (pp) |
|---|---|---|---|---|---|---|
| high |  |  |  |  |  |  |
| normal |  |  |  |  |  |  |

By COMBINED (3×2 grid):

| Regime | N days | TIM | Ann return | Sharpe | Hit rate | Contribution (pp) |
|---|---|---|---|---|---|---|
| bull_normal |  |  |  |  |  |  |
| bull_high |  |  |  |  |  |  |
| chop_normal |  |  |  |  |  |  |
| chop_high |  |  |  |  |  |  |
| bear_normal |  |  |  |  |  |  |
| bear_high |  |  |  |  |  |  |

#### 2.5.2 Out-of-sample by regime

[Same three tables, computed on the OOS window only.]

#### 2.5.3 Interpretation

Mandatory questions to answer:

1. **Match the pre-registered hypothesis from §3.5?** (Did the strategy actually perform best in the regime it was claimed to depend on?)
2. **Is the OOS failure (if any) regime-shape or signal-death?** If OOS failed but the strategy lost most heavily in a regime that wasn't present in IS, that's regime-shape (recoverable). If it lost in the same regimes where it won in IS, that's signal-death (not recoverable).
3. **Are any single-cell concentrations large enough to warrant concern?** (e.g., 80% of IS contribution comes from 12% of days → fragile)

---

## 3. Theoretical Foundation

### 3.1 Economic intuition

[Why does this work? What inefficiency, microstructure feature, or behavioral pattern does it exploit?]

### 3.2 Why the signal captures it

[The link between the observable and the mechanism.]

### 3.3 Why it isn't arbitraged away

[Capacity, data accessibility, structural reasons. Be honest.]

### 3.4 Honest mechanism caveats

[Where this strategy is known to fail — regime dependencies, capacity limits, signal lifespan.]

### 3.5 Regime dependency hypothesis (PRE-REGISTRATION — fill before §2.5)

> Pre-register *before* running the regime diagnostic in §2.5. This is the
> claim that §2.5 will be evaluated against. Honest engagement with this
> question is more important than predicting correctly — getting it wrong
> is informative; not stating it at all is unfalsifiable.

**Designed-for regime(s)**: [list one or more of the 6 standard cells, e.g., "bull_normal + chop_normal" — the regimes you expect the strategy to make money in]

**Expected-flat regime(s)**: [list cells where you expect no edge but no loss]

**Expected-loss regime(s)**: [list cells where you expect the mechanism to bleed — e.g., "bear_high — basis signals dislocate from price action in liquidation cascades"]

**Mechanism reason for the regime claim** (one paragraph):
[Why does this strategy depend on its claimed regime? Be specific about the
microstructure / behavioral / structural mechanism, not just "BTC works better
in bulls." Example: *"The basis carry trade is most-profitable when financing
costs are low and arb capital is patient — i.e., low realized vol periods.
In high-vol regimes, basis dislocates intra-day faster than the daily
re-balance can capture, so we expect underperformance in vol_high cells."*]

**Falsification trigger**: [what would make you abandon the regime claim?
e.g., "If §2.5 shows the strategy's best Sharpe cell is bear_high, the
mechanism story is wrong and the IS edge is suspect."]

---

## 4. Year-by-Year Returns

| Year | Trades | Sharpe | CAGR | MaxDD | Win Rate | t-stat | B&H Sharpe |
|---|---|---|---|---|---|---|---|

---

## 5. Monthly Returns + B&H Comparison

[Standard table. Include both strategy and B&H over the same window.]

---

## 6. Sensitivity & Robustness

### 6.1 Parameter sensitivity (±20% on every tunable)

[Are we on a parameter cliff? Each parameter perturbed ±20% — alpha should degrade <20%.]

### 6.2 Cost sensitivity

[What happens at 2×, 3× assumed costs? Where is breakeven?]

### 6.3 Walk-forward / fold-level

[N-fold walk-forward results. Fold-level sign consistency.]

### 6.4 Audit summary

[Look-ahead audit (shift=1 if applicable per lesson #8), signal/P&L causality audit (per lesson #7). Did the spec survive corrections?]

---

## 7. Failure Mode Analysis

[Under what regimes / market conditions does this strategy lose money? Be specific.]

---

## §A Implementation Guide

> Scope: what to trade, what data to read, when to act. **Not** how to engineer it — that's Peter's domain.

### A.1 Instruments

| What | Where | Notes |
|---|---|---|
| [e.g., BTC perpetual swap] | [e.g., Binance USD-M] | Tick size, contract size, settlement |

### A.2 Data feeds (signal inputs)

| Feed | Provider / endpoint | Refresh cadence | Column(s) used |
|---|---|---|---|
| [e.g., 3m basis annualized] | [e.g., Velo `velo_btc_basis_daily.csv`] | Daily, EOD UTC | `3m_basis_ann`, exchange=`binance-futures` |
| [e.g., minute-bar close for sizing] | [e.g., your `Data/BTC Futures/`] | Real-time | `close` |

For every daily-resolution feed, note the **timestamp convention** (label = start-edge vs end-edge) explicitly, since this is the lookahead trap from lesson #8.

### A.3 Observation hour(s)

- Signal observation: HH:MM UTC daily
- Signal calculation cutoff: closes through day `t-1` (or as specified; explicitly state shift)
- Execution window: HH:MM UTC daily (typically same as observation; note if different)

### A.4 Signal in plain English

[Plain-language rule. Example: *"At 18:00 UTC daily, compute basis_z = 20-day rolling z-score of yesterday's `3m_basis_ann`. Long when basis_z > +1.0; exit when basis_z < +0.5. State-based — hold the position across days as long as basis_z stays above +0.5."*]

### A.5 Position sizing

- Notional: [e.g., 1x portfolio, or N% of NAV]
- Leverage: [e.g., 1x, no leverage]
- Max position: [if any cap applies]
- Position scaling rule: [e.g., none, or "scale with signal strength" with formula]

### A.6 Cost assumptions used in backtest

- Per-side fee: [e.g., 8 bps]
- Slippage: [e.g., 0 bps, or N bps modeled]
- Idle capital: [e.g., T-Bills at 4.5%]
- Total round-trip cost: [e.g., 16 bps]

Peter will compare realized execution costs to these in §B.

---

## §B Monitoring Plan

> Scope: what Peter (and on-call) watch live. Specific alpha-decay criteria are mandatory — boilerplate is not.

### B.1 Performance KPIs (live)

| Metric | Calc window | Yellow alert | Red alert / pause |
|---|---|---|---|
| Rolling Sharpe vs IS | 30d / 90d | < 50% of IS for 30d | < 0 for 60d |
| Drawdown vs deploy NAV | live | > 0.5× IS MaxDD | > IS MaxDD |
| Trade frequency vs IS | 60d | drift ±50% of IS rate | drift ±2σ sustained |
| Per-trade return mean | trailing 20 trades | < 50% IS per-trade mean | < 0 over 20 trades |
| H2/H1 ratio | trailing 12mo | < 0.5× | < 0.0 (sign flip) |
| Win rate vs IS | trailing 20 trades | < 50% IS WR | < 30% IS WR |
| Realized cost vs assumed | per trade | > 1.5× spec | > 2× spec |
| Performance vs B&H | trailing 90d | underperform B&H Sharpe | underperform 60d sustained |

### B.2 Strategy-specific alpha-decay criteria

[Concrete metrics specific to THIS strategy's mechanism. Examples:
 - Basis strategies: signal-firing frequency, basis_z distribution drift, regime-state classifier
 - Event strategies: event-window hit rate, pre-event drift magnitude
 - Skew strategies: skew distribution percentiles, regime classifier
 - Positioning strategies: COT category positioning extremes hit rate]

Define what "this strategy's edge has decayed" looks like *for this specific signal*.

### B.3 Data feed health

| Feed | Max staleness | Schema check | Value sanity |
|---|---|---|---|
| [e.g., Velo basis] | 36h | columns unchanged | within ±5σ of trailing |

Plus: **nightly lookahead audit** — re-pull the source, recompute the signal under both shift=0 and shift=1, confirm parity (or expected diff). Alerts if provider silently changes timestamp convention.

### B.4 Position reconciliation

- Live position vs intended signal output: tolerance, frequency of check
- Daily PnL: realized vs expected, threshold for investigation
- Reconciliation cadence: [e.g., end of every UTC day]

### B.5 Kill-switch criteria

Strategy is **auto-paused** (positions held, no new entries) if any of:
- ≥1 red alert from B.1 for ≥X consecutive days
- Data feed red for ≥Y hours
- Position reconciliation drift > Z
- [strategy-specific kill condition]

Pause requires **IC re-approval** to resume (1 author + 1 IC member at minimum, or formal IC review for material pauses).

### B.6 Review cadence

- **Daily**: Peter glances at B.1 dashboard
- **Weekly**: Peter + author review B.1–B.4 (15-min)
- **Monthly**: Written summary to IC (Peter)
- **Quarterly**: Full brief refresh; re-evaluate against OOS-extended performance and decide whether to scale up, hold, or demote

### B.7 Decommission / Demotion criteria

Strategy moves *backwards* in the deployment path if:
- Stage 4 → Stage 3 (back to small-cap): sustained yellow alerts for 60d, OR realized Sharpe < 25% of IS over 90d, OR cost overruns > 1.5× sustained for 30d
- Stage 3 → Watchlist (paused): any red alert sustained beyond pause-trigger window
- Watchlist → Failed: review window passes with no improvement, OR new audit reveals signal is artifact

Demotion requires 1 IC sign-off; full shelving requires the same 2-IC threshold as approval.

---

## §C Investment Committee Approval

> 2 of 3 IC members (Folivavelez / Phil / Andy) must approve before §E Deployment begins.
> If author is an IC member, the other two IC members both approve (i.e., 2 of 2).
> If author is Peter, any 2 of 3 IC members approve.

| Reviewer | Status | Date | Comments |
|---|---|---|---|
| Folivavelez | ☐ pending / ☐ approved / ☐ rejected / ☐ author | YYYY-MM-DD | |
| Phil        | ☐ pending / ☐ approved / ☐ rejected / ☐ author | YYYY-MM-DD | |
| Andy        | ☐ pending / ☐ approved / ☐ rejected / ☐ author | YYYY-MM-DD | |

**Conditions of approval** (if any):
- [ ] [condition]

**Approval verdict**: ☐ APPROVED — proceed to §E / ☐ APPROVED w/ conditions / ☐ REJECTED — return to author / ☐ HOLD — clarify

---

## §D Handoff to Peter

> Implementer assignment and read-back acknowledgment.

**Implementer**: Peter (default) / [override if Peter authored]

**Handoff package** (Peter signs to confirm receipt and understanding):
- [ ] §A Implementation Guide reviewed and instruments + data feeds confirmed available
- [ ] §B Monitoring Plan reviewed and KPI dashboard scoped
- [ ] §A.6 cost assumptions reviewed; flagged if expected execution costs differ
- [ ] Ambiguities surfaced and resolved with author

**Peter sign-off**: ☐ accepted / ☐ revisions requested (see comments)
**Date**: YYYY-MM-DD
**Comments / revision requests**: 

---

## §E Deployment Path

> State machine. Each stage gate requires the listed sign-offs.

### Stage 1 — Implementation Read-back

- Peter presents §A back to author in own words; ambiguities resolved
- Author confirms read-back matches intent

| Check | Status |
|---|---|
| Read-back completed | ☐ |
| Spec ambiguities resolved | ☐ |
| Date completed | YYYY-MM-DD |
| Sign-off | Peter ___  Author ___ |

### Stage 2 — Paper Trade

- Required: **≥ 1 full trade lifecycle** observed in paper
- Signal must fire, entry executed in paper, exit triggered, P&L recorded
- For low-frequency strategies, this may take weeks — that's fine; quality > speed

| Check | Status |
|---|---|
| Live signal fires as expected per §A.4 | ☐ |
| Execution timing matches §A.3 | ☐ |
| Paper P&L within tolerance of expected | ☐ ___% diff |
| Monitoring dashboard (§B.1) operational | ☐ |
| Date completed | YYYY-MM-DD |
| Sign-off | Peter ___ |

> **If Peter authored**: IC reviews paper-trade results before Stage 3 advancement (heightened scrutiny — implementer = author).

### Stage 3 — Small Live Capital

- Default capital: 10% of intended deployment size (override per strategy)
- Run for [strategy-specific period or trade count] before considering scale-up

| Check | Status |
|---|---|
| Capital deployed | $___ |
| Trades completed | ___ / target ___ |
| Realized Sharpe vs IS | ___ (target: ≥ 50% IS) |
| No data feed or reconciliation incidents | ☐ |
| Realized costs within §A.6 assumptions | ☐ |
| Date completed | YYYY-MM-DD |
| Sign-off | Peter ___  Author ___ |

### Stage 4 — Scaled / Graduated

| Check | Status |
|---|---|
| All Stage 3 criteria sustained ___ months | ☐ |
| IC approval to scale | ☐ Folivavelez  ☐ Phil  ☐ Andy  (2 required) |
| Date graduated | YYYY-MM-DD |
| Deployed capital | $___ |

---

## §F Revision Log

| Date | Author | Change |
|---|---|---|
| YYYY-MM-DD | [name] | Initial brief |
