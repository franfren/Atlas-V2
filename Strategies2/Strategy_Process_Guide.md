# Strategy Process Guide

End-to-end pipeline from idea to deployed capital. Last updated 2026-05-21.

---

## Roles

| Role | People | Responsibilities |
|---|---|---|
| **Author** | Andy, Phil, Peter, Folivavelez | Originates strategy; runs prelim & deeper tests; writes the brief |
| **Investment Committee (IC)** | Folivavelez, Phil, Andy | Approves strategy at §C; approves scale-up at Stage 4; approves resumes after kill-switch |
| **Implementer** | Peter (default) | Owns §D handoff and §E Deployment Path (Stages 1–3); operates live monitoring |

**Approval rule**: 2 of 3 IC members must approve to pass §C and to graduate to Stage 4.
- Author = IC member → other two IC members both approve (2 of 2 needed)
- Author = Peter → any 2 of 3 IC members approve

If author = Peter (which makes author = implementer), IC applies heightened scrutiny to §E Stage 2 paper-trade outputs. IC may designate an alternate implementer at §D if desired.

---

## The 5-step pipeline

```
1. PRELIM TEST           Author
2. LOCK SPEC + DEEPER    Author (Phase 2 OOS, §5b cross-asset, audits)
3. BRIEF                 Author writes §§1–7, §A, §B, §C, §D, §E
   ─── §C IC approval gate (2 of 3) ───
4. HANDOFF + DEPLOY      Peter — Stages 1, 2, 3 in §E
   ─── Stage 4 IC approval gate (2 of 3) ───
5. SCALED / GRADUATED    Peter operates; quarterly IC review; demotion path always open
```

---

## Step 1 — Preliminary test

**Owner**: Author
**Reference**: `Prelim_Backtest_Guide.md`

The author hypothesizes a mechanism, builds a minimum-viable backtest, sweeps reasonable parameters, and tests against the Prelim Guide's pass/fail bars (typically: Sharpe ≥ 1.0, t-stat clears HLZ-adjusted threshold given multiplicity, MaxDD acceptable, H2/H1 not severely decayed, parameter robustness).

**OOS hygiene**: do not touch the locked OOS holdout during this step. Read-only IS exploration.

**Exit criterion to Step 2**: candidate clears the must-pass IS bars **and** the author commits to a locked spec.

**Artifacts**: prelim sweep results saved under `Data/results/phase1_sweeps/`.

---

## Step 2 — Lock spec + deeper testing

**Owner**: Author

With the spec locked from Step 1, the author runs:

1. **Phase 2 OOS** — single-shot evaluation on the held-out window. Result is binding; no iteration against this number.
2. **§5b cross-asset validation** — same locked spec on a comparable asset (e.g., BTC strategy validated on ETH). Sign-consistency + t-stat ≥ 1.0 + beats B&H is the "strong evidence" bar.
3. **Causality audits** (per lessons #7 and #8 in `BRIEFS.md`):
   - **Signal/P&L double-count audit** if signal and P&L derive from the same observable
   - **Lookahead audit (shift=1)** if any daily-resolution feed is read at an intraday observation hour
4. **Sensitivity** — parameters perturbed ±20%; should not flip sign or lose >50% of edge.

**Exit criterion to Step 3**: author has all evidence to write the brief (whether positive, mixed, or negative result).

---

## Step 3 — Brief

**Owner**: Author
**Reference**: `Strategy_Brief_Template.md`

Author writes the brief using the template. Required sections:

- **§§1–7** — standard analysis (executive summary, performance, theory, year-by-year, monthly, sensitivity, failure modes)
- **§A Implementation Guide** — *narrow* spec: instruments, data feeds, observation hours, signal in plain English, position sizing, cost assumptions. **Not** how to engineer it.
- **§B Monitoring Plan** — performance KPIs, **strategy-specific alpha-decay criteria**, data feed health, position reconciliation, kill-switch criteria, review cadence, decommission/demotion criteria.
- **§C Investment Committee Approval** — left blank for IC to fill.
- **§D Handoff to Peter** — left blank for Peter to acknowledge.
- **§E Deployment Path** — state machine; left blank until §C clears.

The brief is filed in `strategies/` as `[Strategy_Name]_Brief.md` (and re-exported to `.docx` via `_md_to_docx.py`). The strategy is added to the Watchlist table in `*INDEX.md` with author identified.

**Exit criterion to Step 4**: brief is complete and submitted to IC for §C approval.

---

## §C IC Approval gate

**Owner**: IC (Folivavelez, Phil, Andy)

Each non-authoring IC member reads the brief, fills the §C table with ☐ approved / ☐ rejected, dates it, and adds comments. 2 approvals required.

**Possible outcomes**:
- **APPROVED** → advance to Step 4
- **APPROVED WITH CONDITIONS** → conditions listed in §C; author completes before advance
- **REJECTED** → returned to author for revision or moved to Failed in INDEX
- **HOLD** → IC requests clarification; author addresses, re-submits

---

## Step 4 — Handoff + Deployment (§D + §E)

**Owner**: Peter

### §D Handoff
Peter reviews §A, §B, signs §D to confirm receipt. May request revisions before accepting; revisions go back to author.

### §E Deployment Path — state machine
Each stage gate has its own sign-off requirement.

| Stage | What | Gate sign-off |
|---|---|---|
| 1. Read-back | Peter presents §A back to author in own words | Peter + Author |
| 2. Paper trade | ≥ 1 full trade lifecycle observed in paper | Peter (IC reviews if author=Peter) |
| 3. Small capital | Default 10% of intended size; run for spec'd period/trade count | Peter + Author |
| 4. Scaled / Graduated | Sustained Stage 3 performance over N months | **2 IC approvals** |

Peter is the source of truth on current Stage for each strategy.

---

## Step 5 — Scaled / Graduated (live operation)

**Owner**: Peter operates; IC reviews quarterly

Once Stage 4 is reached, the strategy runs at intended deployment size. The §B monitoring plan is live:

- **Daily**: Peter glances at KPI dashboard
- **Weekly**: Peter + author review (15-min)
- **Monthly**: Peter writes summary to IC
- **Quarterly**: full brief refresh; IC decides scale up, hold, or demote

**Demotion path** (always available, per §B.7):
- Stage 4 → Stage 3 (back to small): 1 IC sign-off
- Stage 3 → Watchlist (paused): 1 IC sign-off
- Watchlist → Failed (shelved): 2 IC sign-offs (same threshold as approval)

---

## Artifacts and storage

| Artifact | Location |
|---|---|
| Brief (.md source) | `strategies/[Name]_Brief.md` |
| Brief (.docx export) | `strategies/[Name]_Brief.docx` |
| Prelim sweep results | `Data/results/phase1_sweeps/` |
| Audit scripts | `strategies/[name]_audit*.py` |
| Catalog index | `strategies/*INDEX.md` (and `.docx`) |
| Catalog summaries | `strategies/*BRIEFS.md` (and `.docx`) |
| Lessons learned | `strategies/*BRIEFS.md` §"Cross-strategy lessons" |
| Process guides | `strategies/Strategy_Process_Guide.md` (this file), `strategies/Prelim_Backtest_Guide.md` |
| Brief template | `strategies/Strategy_Brief_Template.md` |

**Operating files**: hosted in GitHub (this folder).
**Data files**: in Dropbox (mirror of `Data/`).

---

## Common pitfalls (cross-strategy lessons)

See `*BRIEFS.md` § "Cross-strategy lessons" for the full canonical list. The recurring traps:

1. **OOS protocol passing doesn't prove signal validity** — same-day signal-and-P&L double-counts pass OOS but fail t−1 causality audit (lesson #7). Always run causality audit when signal and P&L share an observable.
2. **Intraday observation + EOD-labeled daily data = silent lookahead** (lesson #8). Always shift(1) or empirically verify vendor's timestamp convention.
3. **Parameter cliffs** — single-cell wins are curve-fits. ±20% sensitivity check catches them.
4. **2025-2026 regime shift** — many pre-2025 strategies broke as ETF flows reshaped microstructure. Stress-test on the 2025-2026 sub-window.
5. **Proxy vs real-P&L** — IV-index proxies systematically overstate calendar trades by ignoring gamma. Use real-options sim for vol-curve strategies.
