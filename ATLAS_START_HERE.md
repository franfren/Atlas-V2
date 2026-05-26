# Project Atlas — Start Here

You're picking up Atlas — a systematic-strategy discovery, testing, deployment, and monitoring system. This doc gets you oriented in ~5 minutes.

---

## What this project is

A working repo + data corpus for building real-money systematic trading strategies. Each strategy goes through the same 5-step pipeline: idea → prelim test → deeper test → IC-approved brief → handoff to Peter for paper-trade → small-cap → scaled-up live deployment.

Code/docs live in this repo (planned: GitHub). Data lives in `Data/` (planned: Dropbox mirror).

---

## The 4 documents you must read first (in order)

1. **[`README.md`](README.md)** (root) — mission, lifecycle overview, operating principles, repo orientation. ~5 min.
2. **[`strategies/Strategy_Process_Guide.md`](strategies/Strategy_Process_Guide.md)** — the formal 5-step pipeline. Who owns each step, the approval gates, the deployment state machine, the demotion path. ~10 min.
3. **[`strategies/Strategy_Brief_Template.md`](strategies/Strategy_Brief_Template.md)** — the canonical brief structure. Every new strategy uses this. Sections §A (Implementation Guide), §B (Monitoring Plan), §C (IC Approval), §D (Handoff to Peter), §E (Deployment Path) are the ones Peter interacts with most. ~10 min.
4. **[`strategies/*BRIEFS.md`](strategies/*BRIEFS.md)** § "Cross-strategy lessons" — the 8 recurring traps the system has hit so far. Read these once; they will save you weeks. ~5 min.

After those four, you can read individual strategy briefs (`strategies/*_Brief.md`) and `Prelim_Backtest_Guide.md` as needed.

---

## Where things live

| What | Where |
|---|---|
| Strategy briefs (md sources + docx exports) | `strategies/` |
| Catalog of every strategy + status | `strategies/*INDEX.md` |
| One-paragraph summaries of every strategy | `strategies/*BRIEFS.md` |
| Prelim-test protocol | `strategies/Prelim_Backtest_Guide.md` |
| Process guide (the 5-step pipeline) | `strategies/Strategy_Process_Guide.md` |
| Brief template | `strategies/Strategy_Brief_Template.md` |
| md → docx converter | `strategies/_md_to_docx.py` |
| Per-strategy backtest scripts | `strategies/*.py` |
| Prelim sweep results | `Data/results/phase1_sweeps/` |
| Source data (price, basis, options, on-chain, macro, etc.) | `Data/` (see `Data/DATA_INDEX.md` for the full catalog) |

---

## Team & approval rules

| Role | Members | What they do |
|---|---|---|
| **Investment Committee (IC)** | Folivavelez, Phil, Andy | Author strategies + approve advancement; 2 of 3 sign-offs required at §C and Stage 4 |
| **Author** | Andy, Phil, Peter, or Folivavelez | Originates a strategy; runs prelim + deeper tests; writes the brief |
| **Implementer** | Peter (default) | Handles §D Handoff + §E Deployment Path Stages 1–3 (read-back, paper trade, small live capital) |

**Approval rules:**
- 2 of 3 IC members must approve at §C before deployment begins, and again at §E Stage 4 to scale.
- If author is an IC member, the other 2 IC members both approve.
- If author is Peter (you), any 2 of 3 IC approve; IC applies heightened scrutiny on §E paper-trade results since implementer = author. IC may designate an alternate implementer in §D.

---

## What Peter owns

When a brief reaches you with §C complete (2 IC approvals), your responsibilities:

1. **§D Handoff** — Review §A (Implementation Guide) and §B (Monitoring Plan). Confirm instruments + data feeds are available, the cost assumptions match what you can actually execute, and monitoring can be wired. Sign §D or request revisions.

2. **§E Stage 1 — Read-back** — Present §A back to the author in your own words. Surface ambiguities before anything goes live. Author confirms read-back matches intent.

3. **§E Stage 2 — Paper trade** — Run the strategy in paper mode through ≥1 full trade lifecycle. Confirm signal fires per §A.4, execution timing matches §A.3, and paper P&L tracks expected.

4. **§E Stage 3 — Small live capital** — Default 10% of intended size. Run for the period/trade-count specified by the author. Watch for cost overruns, data feed issues, reconciliation drift.

5. **§E Stage 4 — Graduation** — Sustained Stage 3 performance over the specified window. Requires 2 IC approvals to scale.

6. **Ongoing operation** — Daily KPI dashboard, weekly review with author, monthly written summary to IC, quarterly brief refresh. Demotion path always available (1 IC sign-off for backwards moves; 2 IC for full shelving).

---

## Current state of the system (as of 2026-05-21)

- **2 strategies deployed** (BTC Overnight, Fear Flush) — both grandfathered as Stage 4 under the new template; see `strategies/*INDEX.md`
- **5 strategies on watchlist** — Basis Momentum (D1), Liquidation Reversal, Macro Event × Bull-Filter, CFTC COT Lev-Money, Uncertainty Lift. None currently flagged for inclusion.
- **19 strategies shelved as failed** with documented failure modes
- **Lookahead lesson #8** (intraday obs hour + EOD-labeled daily data) was the most recent system-level finding — it triggered the lookahead audit framework in `strategies/basis_d1_lookahead_audit.py`. Any new strategy using daily-resolution external data feeds must run this audit before §C.

---

## If you only remember 3 things

1. **The brief template is the contract.** §A tells you what to execute, §B tells you what to watch, §E tells you the state machine. Don't deviate without IC sign-off.
2. **OOS is sacred.** Never read or iterate against OOS during prelim work. The §6 single-shot OOS evaluation is binding.
3. **Lookahead is everywhere.** Vendor docs rarely specify timestamp conventions. Verify empirically (compare provider close to your minute-bar close at label vs label+24h). The default mitigation is `shift(1)`.

Welcome.
