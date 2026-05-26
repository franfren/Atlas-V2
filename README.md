# sys-strategies — **Project Atlas**

A working system for **discovering, testing, deploying, and monitoring systematic trading strategies**. The repository is also a long-running corpus of source data, research notes, and lessons that compound across sessions — every new strategy benefits from the data, code, and methodology built for prior ones.

> **Project name**: Atlas
> **Operating files (code, briefs, docs)**: this folder → GitHub
> **Data files**: `Data/` subtree → Dropbox (mirror)
> **Team**: Investment Committee (Folivavelez, Phil, Andy) authors + approves; Peter implements + operates. See [`strategies/Strategy_Process_Guide.md`](strategies/Strategy_Process_Guide.md) for the full pipeline + roles + approval rules.
> **New here?** Start with [`ATLAS_START_HERE.md`](ATLAS_START_HERE.md).

---

## The mission, in one paragraph

Find strategies with real edge. Test them with enough discipline that we don't deploy curve-fits. Deploy what passes. Watch deployed strategies for alpha decay and cut them when the edge is gone. Catalog every outcome — including failures — so we don't repeat dead ends. Build infrastructure (data, scripts, frameworks) that makes each successive prelim faster and more rigorous than the last.

---

## The strategy lifecycle

The same five steps apply to every strategy that enters this project.

```
  1. DISCOVER  →  2. PRELIM  →  3. CATALOG  →  4. DEPLOY  →  5. MONITOR
                                                                ↓
                                                          cut / keep
```

### 1. Discover
Generate an idea. Source: existing literature, market observation, prior session's lessons (`Learnings.docx`), or extending an existing strategy.
- **Lookforward-bias check**: before committing to the idea, audit the data source for reporting lag, revisions, restatements, or any element that wouldn't have been knowable at the trade timestamp (e.g., fundamentals reported 45–90d after period-end; sentiment "as-of" vs "as-reported"; daily aggregates that span an arbitrary timezone cutoff). If the data has any kind of lag, that lag must be modeled — not ignored.

### 2. Prelim — two strict phases
Governed by **`Prelim_Backtest_Guide.md`**. Same protocol every time.

- **Phase 1 (IS only)**: all variant sweeps, sensitivity, walk-forward, refinement. Data is physically restricted to the IS window — the OOS holdout is not loaded into memory. Iterate freely.
- **Phase 2 (single OOS run)**: lock the finalist, touch the held-out 18 months exactly once. Result is taken as-is. No tweaking. (The 18-month window — extended from 12 — gives enough trades for a sharp test on low-frequency strategies.)
- **Lookforward-bias check (run before any metric is trusted)**: the signal computed at time `t` must depend only on data observable at `t`. Verify: (a) rolling stats use a trailing window `[t−N, t]`, never `[t−N/2, t+N/2]`; (b) signal-to-entry timing — signal at close[t] enters at close[t+1] (or next-bar open), never close[t]; (c) multi-source joins are aligned to the trader's perspective at `t` (e.g., funding-rate timestamps, options expiry, exchange timezone); (d) no future returns leak into the signal construction (label-from-future bugs in feature engineering); (e) the universe at time `t` is the universe that existed at `t` — no survivorship-cleaned backfill. Plot 3–5 random trades and visually verify the entry timestamp precedes the move.

Must-pass criteria are in §1–§12 of the guide. Trade count ≥ 50, t-stat ≥ 3 per-trade, CAGR ≥ 30%, MaxDD ≤ 30%, OOS Sharpe ≥ 50% of IS, H2/H1 ≥ 0.9, sensitivity passes ±20%.

### 3. Catalog
Every researched strategy gets an entry in **`strategies/*INDEX.md`** with a status of **APPROVED**, **WATCHLIST**, or **FAILED**, plus a one-paragraph summary in **`strategies/*BRIEFS.md`** and a full brief file. See `strategies/*README.md` for the status definitions and entry criteria.
- **Lookforward-bias check**: the brief must explicitly state the bar-timing convention (when the signal computes, when the trade enters, when it exits) and the data-source lag assumptions. If a future reader can't reconstruct the timing from the brief, the brief is incomplete.

Failures are recorded — negative results are valuable. The Liquidation Reversal entry, for example, captures both the positive 4-year backtest and the OOS shortfall, with three honest options for what to do next.

### 4. Deploy
Approved strategies go live. The deployment brief is the contract — its IS-baseline metrics (Sharpe, MaxDD, win rate, etc.) become the reference values for monitoring.
- **Lookforward-bias check**: verify the live data pipeline matches the backtest's timing exactly. The backtest assumed data was available at time `t`; the live pipeline must actually deliver it at `t` (not delayed, not revised). Run the live pipeline in dry-run for 1–2 weeks and compare its signal-firing timestamps against a parallel backtest on the same period before allocating capital.

### 5. Monitor
Governed by **`monitoring/MONITORING_GUIDE.md`**. `monitor.py` runs daily, reads each deployed strategy's live P&L, computes five monitoring metrics (Sharpe degradation, win-rate binomial test, drawdown, per-trade t-stat, time underwater), and emits a graduated alert level (🟢 GREEN → 🟡 YELLOW → 🟠 ORANGE → 🔴 RED). RED triggers a documented review and potential cut; sample-size guards prevent acting on too-small live samples.
- **Lookforward-bias check**: when comparing live P&L against the backtest baseline, confirm both are recorded with the same timing convention (entry-bar close, exit-bar close, settlement T+N). A live-vs-backtest gap that's actually a timing-recording artifact will look like alpha decay and trigger a false RED.

---

## What this repo holds

| Folder / file | Purpose |
|---|---|
| **`data/`** | Single home for all source data, archives, live polling logs, and analysis output artifacts. See `data/README.md` for the subfolder layout (velo, deribit, funding, options, sentiment, natgas, equities, reference, live, results, archives, ohlcv). Every script that reads data points here. |
| **`strategies/`** | The strategy catalog. The three system files are prefixed with `*` so they sort to the top: `*INDEX.md` is the at-a-glance status table, `*BRIEFS.md` has one-paragraph summaries, `*README.md` documents the system. Both `.md` and `.docx` versions of each are kept in sync. Individual `*_Brief.md`/`.docx` files hold the full per-strategy briefs. Approved / watchlist / failed all live here. |
| **`monitoring/`** | The deployed-strategy watchdog. `MONITORING_GUIDE.md` is the framework; `monitor.py` runs daily; `configs/` holds per-strategy thresholds; `STATUS.md` is the live dashboard. |
| **`Prelim_Backtest_Guide.md`** | The bar that separates "deploy" from "shelf". Read this first before designing any prelim. |
| **`Full_Brief_Guide.docx`** | The template for writing brief docs that go into `strategies/`. |
| **`Learnings.docx` / `.md`** | Running log of cross-strategy insights — generalizable lessons that don't belong in any single brief. Updated after each prelim session. |
| **`Crypto Anatomy/`** | Long-form anatomy briefs that aren't single strategies — these are deep-dives on a phenomenon (BTC momentum across timeframes, DVOL structure, etc.) that inform many strategies downstream. |
| `Implementation_Guide.md` | One specific implementation guide (4H EMA strategy). Strategy-specific, not project-level. |
| `Compendium_BTC_Backtest_Results.docx`, `Systematic_Alpha_Research_Compendium.docx`, `Tier1_Tier2_Deep_Dive.docx` | Older bulk research artifacts. Reference material; not primary process docs. |
| `Developer_Instructions.docx` | Project setup / dev environment notes. |
| Per-prelim output folders (`liquidation_data/`, `divergence_data/`, `dvol_ts_data/`, `funding_data/`, `long_short_data/`, etc.) | Per-prelim analysis outputs (sweep results, charts, reports). Live next to the scripts that generated them rather than under `data/`. |
| `*.py` scripts in the root | Active and archived analysis scripts. Active ones (this session's prelim work) read from `data/` directly or via symlinks; older scripts may have hardcoded paths that resolve through the symlinks created during the data folder migration. |

---

## How to use the system — operational walkthrough

### "I have a new strategy idea"

1. **Read `Prelim_Backtest_Guide.md`** if you haven't recently. Pay special attention to the lookforward-bias section.
2. **Find or pull the data**. Check `data/` for existing sources. If you need new data, drop it into the appropriate `data/<subfolder>/`. **Lookforward check**: document the data's reporting lag and revision behavior before you build anything on top of it.
3. **Write a Phase 1 script** that:
   - Loads data filtered to `IS_END` at load time (never lets OOS data into memory)
   - Sweeps variants of the signal
   - Applies sensitivity tests (±20% on every parameter)
   - Reports IS-only metrics — no OOS computation
   - **Includes a lookforward-bias audit block**: assert trailing-only rolling windows, assert entry at close[t+1] (not close[t]), assert no future-return leak into the signal, print 3–5 random trade timestamps for visual verification
4. **Iterate freely** on Phase 1. Refine signal, try filters, vary lookbacks. As many runs as needed.
5. **When you've locked a finalist**, write a separate Phase 2 script that touches the OOS holdout exactly once. Result is taken as-is. **Re-run the lookforward audit on the Phase 2 script — don't assume the Phase 1 audit carries over.**
6. **Catalog the result**:
   - Add a row to `strategies/*INDEX.md` with status (APPROVED, WATCHLIST, or FAILED) and date
   - Add a one-paragraph summary to `strategies/*BRIEFS.md`
   - Write the full brief in `strategies/<Strategy_Name>_Brief.md` — must include explicit bar-timing convention and data-lag assumptions
7. **Cross-reference in `Learnings.docx`** if the work produced any generalizable insight.
8. **If APPROVED**: create a `monitoring/configs/<strategy>.json`, fill in IS baselines from the brief, start populating `monitoring/pnl_data/<strategy>.csv` as live data accumulates. **Before allocating capital, dry-run the live pipeline against a parallel backtest for 1–2 weeks to verify timing-alignment.**

### "I want to know if a deployed strategy is still working"

`python3 monitoring/monitor.py` — outputs `monitoring/STATUS.md` and per-strategy reports under `monitoring/reports/YYYY-MM-DD/`. Run daily after US close.

### "I'm starting a session and want to see the state of the system"

Read in this order:
1. `strategies/*INDEX.md` — what's approved, on watchlist, failed
2. `monitoring/STATUS.md` — what's flashing yellow or red right now
3. `Learnings.docx` — what we've already learned (don't repeat dead ends)

---

## Operating principles

Carried forward from session experience and codified to keep the process honest.

1. **Strict IS / OOS separation.** Phase 1 scripts physically filter data to `IS_END` at load time so the OOS holdout cannot leak into variant selection. Phase 2 is a separate run, single shot, taken as-is. Looking at OOS during iteration is selection pressure — it converts a legitimate test into a curve-fit even when intent is honest.

2. **Sample-size awareness.** Don't act on small samples. The Liquidation Reversal Phase 2 evaluation correctly held back from a hard "FAIL" verdict because 15 OOS trades isn't enough to definitively conclude either way. Monitoring has explicit sample-size guards (no Sharpe alert until 6 months of live data; no win-rate alert until 20 trades).

3. **Negative results are first-class citizens.** Failed strategies stay in the catalog with a brief explaining what didn't work and why. The lessons are valuable — they keep us from re-trying the same dead ends and they often expose structural insights (e.g., long-side liquidations bounce but short-side squeezes don't; equity microstructure analogues don't transfer cleanly to fragmented crypto markets).

4. **Don't tune thresholds mid-flight.** Once a strategy is deployed, its monitoring thresholds are fixed. Changing them when the strategy starts losing money is the same selection-pressure problem the prelim guide warns about, just at a different stage.

5. **Sensitivity check on every finalist.** A signal that only works at one specific parameter is curve-fit. ±20% on every parameter must stay within ~40% of the base Sharpe. The RSI Divergence and DVOL Term-Structure failures both showed up most cleanly in the sensitivity check.

6. **Build reusable infrastructure.** Every prelim's scripts and data become the next prelim's starting point. The BS pricing module, the per-trade t-stat machinery, the walk-forward harness, the Velo API wrappers — all reused. Spend effort on the framework, not the one-off.

7. **Save every new file to its canonical folder.** Strategy scripts and briefs (`*.py`, `*_Brief.md`, `*_Brief.docx`) go in `strategies/`. Source data, outputs, charts, and result artifacts go under the appropriate `data/<subfolder>/` (charts and equity curves → `data/results/`; raw source CSVs → `data/velo/`, `data/deribit/`, etc.). Don't leave new files scattered at the repo root — update script paths if needed so the canonical location is the only location.

8. **Lookforward bias is fatal.** Every step in the lifecycle has its own lookforward check (see each step above). Looking forward — using information not available at the trade timestamp — produces backtests that look spectacular and fail catastrophically in live trading. It is the single most common way to fool yourself into deploying a non-strategy. The cost of an extra audit is hours; the cost of missing one is a deployed strategy that bleeds capital. Audit at discover, audit at prelim, audit at catalog, audit at deploy, audit at monitor. No exceptions.

---

## Data philosophy

The `data/` folder is more than storage — it's the **corpus**.

- **Source data is canonical and durable.** Velo CSVs, Deribit DVOL series, perp funding rates, lunar sentiment — these accumulate over time and underpin every future strategy.
- **Live polling continues to accumulate.** Files in `data/live/` get appended to as the pollers run. Don't delete; longer histories are more valuable.
- **Archive raw dumps.** `data/archives/` keeps the raw ZIPs from Databento, exchange exports, etc. Even if you've extracted what you need, keep the raw — future strategies may need different fields.
- **Interesting one-offs go in `data/results/`** — `.pkl` files of fitted models, per-strategy trade logs, equity curves. These are the "evidence" of past work.
- **A new strategy's first question is usually "what data do we have?"** Browse `data/`'s subfolders before pulling new data.

---

## Where the rough edges are

Honest list of things that aren't perfect:

- **Per-prelim output folders** (`liquidation_data/`, `dvol_ts_data/`, etc.) live next to the scripts rather than under `data/`. Consolidating them would touch many scripts; not a priority unless the clutter becomes annoying.
- **Symlinks for backward compat** were added during the data-folder migration. The user has manually cleaned some up. Broken symlinks just mean the file moved — diagnose with `ls -la <filename>` and either repoint the symlink or update the script's path.
- **`Approved` deployment dates** in `strategies/*INDEX.md` are placeholder `TBD` — fill in when deployment dates are known.
- **The monitoring system has not been activated yet.** Configs have placeholder baselines; `monitoring_active: false`. Activate per-strategy when 6 months of live P&L has accumulated.

---

## Quick-reference cheat sheet

| Question | Where to look |
|---|---|
| What's the bar to deploy a strategy? | `Prelim_Backtest_Guide.md` §12 (must-pass list) |
| Is strategy X approved/watchlist/failed? | `strategies/*INDEX.md` |
| What was the headline result of strategy X? | `strategies/*BRIEFS.md` |
| What's the full reasoning behind strategy X? | `strategies/<Strategy_Name>_Brief.md` |
| What have we learned across all strategies? | `Learnings.docx` / `Learnings.md` |
| Where does data X live? | `data/README.md` |
| Is deployed strategy X still working? | `monitoring/STATUS.md` |
| What signals an "alpha decay" alert? | `monitoring/MONITORING_GUIDE.md` |
| How do I add a new strategy to the catalog? | `strategies/*README.md` |
| What's the template for writing a brief? | `Full_Brief_Guide.docx` |
