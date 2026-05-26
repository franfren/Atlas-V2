# Strategy Catalog

A single unified home for every strategy that has been researched — approved, on watchlist, or failed. Replaces the prior `/candidates/` + `/failed_strategies/` split.

## Files

The three catalog system files are prefixed with `*` so they sort to the top of folder listings (ASCII `*` precedes letters). Both `.md` (source) and `.docx` (readable) versions are kept in sync.

- **`*INDEX.md`** / **`*INDEX.docx`** — at-a-glance status table for every strategy. Status, asset, mechanism class, dates, IS/OOS Sharpe, brief filename. Best for "what's the catalog look like right now."
- **`*BRIEFS.md`** / **`*BRIEFS.docx`** — one-paragraph summary for every strategy, grouped by status. Quick-read overview without opening individual briefs.
- **`*README.md`** / **`*README.docx`** (this file) — system explanation, status definitions, operating rules, and the asterisk-prefix convention itself.
- **Individual `*_Brief.md` / `*_Brief.docx` files** — full briefs for each strategy (these are *not* asterisk-prefixed; they sort below the system files).

## Status definitions

### APPROVED

A strategy that:
- Cleared the full `Prelim_Backtest_Guide.md` checklist (or is grandfathered from earlier research with equivalent rigor)
- Is currently deployed in live trading OR has been formally signed off for deployment

### WATCHLIST

A strategy that:
- Passes most of the prelim must-pass bars but failed one strict criterion (most commonly the §6 OOS test)
- Has a defensible mechanism and clean Phase 1 work
- Is **not** deployed, but the brief stays alive and the strategy is eligible for re-evaluation when more OOS data accumulates (typically +6 to +12 months)

See the [`Basis_Momentum_D1_Brief.md`](Basis_Momentum_D1_Brief.md) entry-criteria section for the full bar a strategy must clear to qualify for watchlist over failed.

### FAILED

A strategy that:
- Failed multiple prelim bars or had no defensible mechanism
- Cannot be rescued by additional data or modest refinement
- Stays in the catalog for reference — the negative result has lasting value (lessons recorded, dead-end documented)

## Operating rules

1. **Every researched strategy gets cataloged.** Negative results matter. Don't bury anything.

2. **One strategy = one entry in `*INDEX.md`, one entry in `*BRIEFS.md`, one detailed brief file.** Multiple iterations of the same strategy (v1, v2, etc.) live under the latest version's entry; earlier iterations are documented in the brief's "Prior versions" section.

3. **Dates are required.**
   - Approved: date deployed
   - Watchlist: date added to watchlist + most recent re-eval date
   - Failed: date shelved

4. **Status transitions are recorded.**
   - APPROVED → WATCHLIST: if a deployed strategy starts underperforming and is paused but not killed
   - WATCHLIST → APPROVED: if additional OOS data validates and the strategy is deployed
   - WATCHLIST → FAILED: if additional OOS data confirms the strategy is dead
   - FAILED is terminal (in principle — exceptions require an explicit "resurrection" justification)

5. **Re-evaluation frequency**: don't re-look at OOS data more often than every 6 months on a watchlist strategy. Each look is selection pressure.

6. **The prelim guide is the bar.** `Prelim_Backtest_Guide.md` defines must-pass criteria. This catalog is downstream of it.

## How to add a new strategy

1. Complete the prelim work per `Prelim_Backtest_Guide.md`.
2. Write a full brief using `Full_Brief_Guide.docx` as the template. Save as `Strategy_Name_Brief.md` in this folder, and render the matching `.docx`.
3. Add a row to `*INDEX.md` with the appropriate status, dates, and metadata.
4. Add a one-paragraph summary to `*BRIEFS.md` under the appropriate status section.
5. Refresh the `*INDEX.docx` and `*BRIEFS.docx` files so the readable copies stay current.
6. Cross-reference from `Learnings.docx` if the work produced generalizable insights.

## Relationship to existing files

- `Prelim_Backtest_Guide.md` — the must-pass checklist this catalog operates on top of
- `Full_Brief_Guide.docx` — the brief template
- `Learnings.docx` — generalizable lessons across all strategies
- `Compendium_BTC_Backtest_Results.docx`, `Systematic_Alpha_Research_Compendium.docx` — older bulk research records, separate from this per-strategy catalog
