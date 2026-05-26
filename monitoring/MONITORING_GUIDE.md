# Strategy Monitoring Guide

How we watch deployed strategies for decaying alpha and decide when to cut them.

This is the **post-deployment companion** to `Prelim_Backtest_Guide.md`. Prelim defines what passes for deployment; this defines what triggers a pause or cut.

---

## 1. The alert ladder

Four levels, each with a specific operational response.

| Level | Color | Trigger | Response |
|---|---|---|---|
| **OK** | 🟢 GREEN | All monitoring metrics within tolerance | Continue as deployed. Log daily. |
| **NOTICE** | 🟡 YELLOW | One metric in warning band | Log + notify. No change to allocation. Review weekly until clears or escalates. |
| **WARN** | 🟠 ORANGE | Two metrics in warning OR one in severe band | Manual review required. Optional 50% size cut while investigating. |
| **CUT** | 🔴 RED | Kill criterion breached (see §4) AND sample-size minimum met | Cut allocation to zero. Move strategy to `strategies/` watchlist or failed per the cause. |

Critical principle: **graduated response**. A single bad week shouldn't cut a strategy; persistent multi-metric degradation should.

---

## 2. Monitoring metrics (the statistical tests)

Each deployed strategy is monitored on these five metrics, each compared to its in-sample baseline (recorded in the strategy's config file).

### 2.1 Sharpe degradation
- **Compute**: monthly Sharpe over the live period since deployment.
- **Compare**: live Sharpe / IS Sharpe.
- **Bands**:
  - GREEN: ratio ≥ 0.5
  - YELLOW: 0.25 ≤ ratio < 0.5
  - SEVERE: ratio < 0.25 OR Sharpe < 0
- **Sample-size guard**: needs ≥ 6 months of live monthly observations before any alert fires.

### 2.2 Win-rate binomial test
- **Compute**: live win rate over per-trade returns.
- **Test**: H₀ = "true win rate equals IS baseline". Two-sided binomial test.
- **Bands**:
  - GREEN: p > 0.10 (no evidence of shift)
  - YELLOW: 0.02 < p ≤ 0.10
  - SEVERE: p ≤ 0.02 (strong evidence of degradation)
- **Sample-size guard**: needs ≥ 20 live trades.

### 2.3 Drawdown
- **Compute**: current peak-to-trough drawdown since deployment.
- **Bands**:
  - GREEN: DD ≤ IS-MaxDD
  - YELLOW: IS-MaxDD < DD ≤ 1.5× IS-MaxDD (or > -25%, whichever is tighter)
  - SEVERE: DD > 1.5× IS-MaxDD OR DD > -30% absolute (matches `Prelim_Backtest_Guide.md` §1 hard floor)

### 2.4 Per-trade t-stat
- **Compute**: t-stat on live per-trade returns (mean / standard error).
- **Bands**:
  - GREEN: t > +1.0 (still trending positive)
  - YELLOW: -1.0 ≤ t ≤ +1.0 (no clear edge but not degraded)
  - SEVERE: t < -1.0 (clear negative drift)
- **Sample-size guard**: needs ≥ 20 live trades.

### 2.5 Time underwater
- **Compute**: longest current underwater run (consecutive days below peak).
- **Bands**:
  - GREEN: ≤ IS longest underwater
  - YELLOW: between 1.0× and 1.5× IS longest underwater
  - SEVERE: > 1.5× IS longest underwater
- **Sample-size guard**: only fires after the live sample exceeds the IS longest-underwater period (otherwise meaningless).

---

## 3. Alert composition rules

How individual metric bands combine into the final alert level:

| Yellow count | Severe count | Final level |
|---|---|---|
| 0 | 0 | GREEN |
| 1 | 0 | YELLOW (notice) |
| 2+ | 0 | ORANGE (warn) |
| any | 1 | ORANGE |
| any | 2+ | RED (cut, **subject to §4 kill criteria**) |

Severe-band metrics are weighted heavier than yellow-band by design.

---

## 4. Kill criteria (RED level)

A strategy moves to CUT only when **ALL of the following hold**:

1. **At least 2 metrics in severe band** OR (1 metric in severe + ≥ 2 in yellow)
2. **Sample-size minimums met** for the metrics that fired (per §2)
3. **Persistent** — the multi-metric breach has held for ≥ 14 calendar days, not just one observation
4. **Mechanism review** — at least a brief written assessment of whether the degradation has a known cause (regime shift, structural change in market, etc.) vs random drawdown
5. **Drawdown alone is never sufficient** — a -30% DD breach by itself triggers ORANGE, not RED. Need other metrics to confirm the edge is gone, not just that this is a bad stretch.

If all four conditions hold: cut. Update `strategies/INDEX.md`:
- If degradation has clear regime/structural cause → move to `WATCHLIST` with `Next review` date set
- If degradation is unexplained or matches generic "stopped working" → move to `FAILED`

---

## 5. Operational rules

- **Run monitor daily** at a fixed time (recommend end-of-day after US close)
- **Each run produces**: `STATUS.md` snapshot + per-strategy reports in `reports/YYYY-MM-DD/`
- **Alerts are sticky** — once a YELLOW fires, it stays YELLOW until conditions clear, even if the next day's snapshot looks better
- **Cleared alerts are logged** — when a strategy goes GREEN → YELLOW → GREEN, both transitions are recorded
- **DO NOT** re-tune the thresholds when an alert fires. The thresholds are part of the deployment contract. Changing them mid-flight is the same selection-pressure problem the prelim guide warns about. If you genuinely think a threshold is wrong, write a separate amendment and re-baseline.

---

## 6. Sample-size and false-positive considerations

With N strategies monitored on M metrics each, the false-positive rate compounds. Default the YELLOW threshold to require p < 0.10 not 0.05, and require multiple-metric breaches for ORANGE/RED so single false positives don't escalate.

For very new strategies (< 6 months live), monitoring should be **observational only**: collect data, compute metrics, but don't fire kill alerts. The sample is too small to be statistically meaningful.

Mark new strategies as `monitoring_active: false` in their config until they pass the minimum sample size, then flip to `true`.

---

## 7. What this is NOT

- **Not a backtest re-runner.** Live monitoring is on realized P&L, not refit signals.
- **Not a parameter tuner.** Thresholds are fixed at deployment. If you find yourself wanting to adjust thresholds, you're rationalizing a bad strategy.
- **Not an OOS continuation.** Monitoring uses live data; the strategy is "in production". This is operational risk management, not research.

---

## 8. Files in this folder

| File | Purpose |
|---|---|
| `MONITORING_GUIDE.md` | This file. Framework + rules. |
| `monitor.py` | Daily monitoring script. Reads configs + P&L, emits alerts + reports. |
| `configs/<strategy>.json` | Per-strategy baseline metrics + kill thresholds. One per deployed strategy. |
| `pnl_data/<strategy>.csv` | Live P&L data per strategy. Format: `date,daily_pnl` (decimal returns) or `date,trade_pnl` (one row per closed trade). |
| `reports/YYYY-MM-DD/<strategy>.md` | Per-strategy daily report (drawdown, current Sharpe, alerts fired). |
| `STATUS.md` | Top-level dashboard updated by each run. At-a-glance status of every monitored strategy. |
| `alert_history.csv` | Append-only log of every alert event (date, strategy, level, metric, value). |

---

## 9. How to add a new strategy to monitoring

1. Promote to APPROVED in `strategies/INDEX.md` (must clear `Prelim_Backtest_Guide.md`).
2. Create `monitoring/configs/<strategy>.json` using `configs/_template.json` as the starting point.
3. Record IS baselines from the deployment brief.
4. Set `monitoring_active: false` initially. Flip to `true` once 6 months of live data accumulates.
5. Start populating `monitoring/pnl_data/<strategy>.csv` daily.
6. The next monitor.py run will pick it up automatically.
