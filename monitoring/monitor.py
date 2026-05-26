#!/usr/bin/env python3
"""
Strategy monitor — daily alpha-decay watchdog.

Reads each strategy config in monitoring/configs/, the live P&L in
monitoring/pnl_data/, computes the five monitoring metrics described in
MONITORING_GUIDE.md, applies the alert ladder, and writes:

  monitoring/STATUS.md                          — top-level dashboard
  monitoring/reports/YYYY-MM-DD/<strategy>.md   — per-strategy detail
  monitoring/alert_history.csv                  — append-only alert log

Usage:
  python3 monitor.py              # run all active strategies
  python3 monitor.py --strategy btc_overnight   # one strategy only
  python3 monitor.py --dry-run    # compute, print to console, don't write files
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, date

import numpy as np
import pandas as pd

from scipy.stats import binomtest

MON_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIGS_DIR = os.path.join(MON_DIR, "configs")
PNL_DIR = os.path.join(MON_DIR, "pnl_data")
REPORTS_DIR = os.path.join(MON_DIR, "reports")
ALERT_LOG = os.path.join(MON_DIR, "alert_history.csv")
STATUS_FILE = os.path.join(MON_DIR, "STATUS.md")
TBILL = 0.045   # match the rest of the project

# ════════════════════════════════════════════════════════════════════════════
# Default thresholds (MONITORING_GUIDE.md §2). Override in per-strategy config.
# ════════════════════════════════════════════════════════════════════════════
DEFAULTS = {
    "sharpe_yellow_ratio": 0.5,    # live/IS Sharpe ratio < 0.5 → YELLOW
    "sharpe_severe_ratio": 0.25,   # < 0.25 OR negative → SEVERE
    "winrate_yellow_p": 0.10,
    "winrate_severe_p": 0.02,
    "drawdown_absolute_severe": -0.30,
    "drawdown_yellow_multiplier": 1.0,   # > 1.0 × IS_MaxDD → YELLOW (i.e. already worse than IS)
    "drawdown_severe_multiplier": 1.5,   # > 1.5 × IS_MaxDD → SEVERE
    "tstat_yellow_low": -1.0,
    "tstat_severe_low": -1.0,    # < -1.0 → SEVERE
    "tstat_green_low": 1.0,      # ≥ +1.0 = GREEN
    "underwater_yellow_multiplier": 1.0,
    "underwater_severe_multiplier": 1.5,
}

# ════════════════════════════════════════════════════════════════════════════
# Metric computation
# ════════════════════════════════════════════════════════════════════════════
def load_pnl(strategy_key, fmt):
    """Returns a tidy DataFrame for the strategy.
    daily: columns ['date', 'pnl'] one row per day.
    per_trade: columns ['entry_date', 'exit_date', 'pnl'] one row per trade,
               plus 'date' = exit_date as the canonical timeline."""
    path = os.path.join(PNL_DIR, f"{strategy_key}.csv")
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path)
    if fmt == "daily":
        df["date"] = pd.to_datetime(df["date"])
        df["pnl"] = df["daily_pnl"]
        return df[["date", "pnl"]].sort_values("date")
    elif fmt == "per_trade":
        df["entry_date"] = pd.to_datetime(df["entry_date"])
        df["exit_date"] = pd.to_datetime(df["exit_date"])
        df["date"] = df["exit_date"]
        df = df.rename(columns={"trade_pnl": "pnl"} if "trade_pnl" in df.columns else {"pnl": "pnl"})
        return df.sort_values("date")
    else:
        raise ValueError(f"Unknown pnl_format: {fmt}")


def compute_sharpe_monthly(daily_pnl):
    """Annualized Sharpe from monthly returns, excess over T-bill."""
    mo = (1 + daily_pnl).resample("ME").prod() - 1
    if len(mo) < 3 or mo.std() == 0:
        return float("nan"), len(mo)
    return float((mo.mean() * 12 - TBILL) / (mo.std() * np.sqrt(12))), len(mo)


def compute_winrate_pvalue(trade_pnls, baseline_winrate):
    """Two-sided binomial test against H0: true win-rate == baseline."""
    if len(trade_pnls) < 2:
        return float("nan"), float("nan"), len(trade_pnls)
    n_wins = int((trade_pnls > 0).sum())
    n = len(trade_pnls)
    live_wr = n_wins / n
    if not (0 < baseline_winrate < 1):
        return float("nan"), live_wr, n
    p = binomtest(n_wins, n, baseline_winrate, alternative="two-sided").pvalue
    return float(p), live_wr, n


def compute_drawdown(daily_pnl):
    """Returns current peak-to-trough drawdown (negative number)."""
    cum = (1 + daily_pnl).cumprod()
    if len(cum) == 0: return 0.0
    return float((cum.iloc[-1] / cum.cummax().iloc[-1]) - 1)


def compute_tstat_per_trade(trade_pnls):
    if len(trade_pnls) < 2 or trade_pnls.std() == 0:
        return float("nan"), len(trade_pnls)
    return float(trade_pnls.mean() / (trade_pnls.std() / np.sqrt(len(trade_pnls)))), len(trade_pnls)


def compute_underwater_days(daily_pnl):
    """Length of the current underwater run (consecutive days below peak)."""
    cum = (1 + daily_pnl).cumprod()
    peak = cum.cummax()
    underwater = cum < peak
    # Count consecutive trailing True
    n = 0
    for v in reversed(underwater.values):
        if v: n += 1
        else: break
    return int(n)

# ════════════════════════════════════════════════════════════════════════════
# Alert classification
# ════════════════════════════════════════════════════════════════════════════
def band(label, value, yellow_lo, yellow_hi, severe_test):
    """Generic band classification. severe_test is a callable that takes value
    and returns True if SEVERE. yellow_lo/yellow_hi define the YELLOW range.
    Returns a string GREEN/YELLOW/SEVERE."""
    if severe_test(value): return "SEVERE"
    if yellow_lo <= value < yellow_hi: return "YELLOW"
    return "GREEN"


def classify_sharpe(live_sharpe, is_sharpe, T):
    if np.isnan(live_sharpe) or is_sharpe <= 0:
        return "GREEN", None, None  # not enough data or baseline missing
    ratio = live_sharpe / is_sharpe
    if ratio < T["sharpe_severe_ratio"] or live_sharpe < 0:
        return "SEVERE", ratio, "live Sharpe collapsed (< 0 or < 25% of IS)"
    if ratio < T["sharpe_yellow_ratio"]:
        return "YELLOW", ratio, f"live/IS Sharpe ratio {ratio:.2f} below 0.5"
    return "GREEN", ratio, None


def classify_winrate(p, live_wr, baseline_wr, T):
    if np.isnan(p):
        return "GREEN", None, None
    # Severe ONLY if live below baseline (degradation), not above
    if p < T["winrate_severe_p"] and live_wr < baseline_wr:
        return "SEVERE", p, f"win rate {live_wr:.0%} vs IS {baseline_wr:.0%} (p={p:.3f})"
    if p < T["winrate_yellow_p"] and live_wr < baseline_wr:
        return "YELLOW", p, f"win rate {live_wr:.0%} below IS (p={p:.3f})"
    return "GREEN", p, None


def classify_drawdown(dd, is_max_dd, T):
    # dd and is_max_dd are negative numbers. dd "worse" = more negative.
    if dd <= T["drawdown_absolute_severe"]:
        return "SEVERE", dd, f"absolute DD {dd:.1%} ≤ {T['drawdown_absolute_severe']:.0%} hard floor"
    if is_max_dd >= 0:
        return "GREEN", dd, None  # no baseline
    if dd <= is_max_dd * T["drawdown_severe_multiplier"]:
        return "SEVERE", dd, f"DD {dd:.1%} > 1.5× IS MaxDD {is_max_dd:.1%}"
    if dd <= is_max_dd * T["drawdown_yellow_multiplier"]:
        return "YELLOW", dd, f"DD {dd:.1%} exceeds IS MaxDD {is_max_dd:.1%}"
    return "GREEN", dd, None


def classify_tstat(t, T):
    if np.isnan(t):
        return "GREEN", None, None
    if t < T["tstat_severe_low"]:
        return "SEVERE", t, f"per-trade t-stat {t:.2f} < -1.0 (clear negative drift)"
    if t < T["tstat_green_low"]:
        return "YELLOW", t, f"per-trade t-stat {t:.2f} below +1.0 (no clear edge)"
    return "GREEN", t, None


def classify_underwater(uw, is_uw_max, T):
    if is_uw_max <= 0:
        return "GREEN", uw, None
    if uw <= is_uw_max:
        return "GREEN", uw, None
    if uw <= is_uw_max * T["underwater_severe_multiplier"]:
        return "YELLOW", uw, f"underwater {uw}d exceeds IS max {is_uw_max}d"
    return "SEVERE", uw, f"underwater {uw}d > 1.5× IS max {is_uw_max}d"


def aggregate_alert_level(metric_results):
    """Apply §3 composition rules. metric_results is list of band labels."""
    y = sum(1 for r in metric_results if r == "YELLOW")
    s = sum(1 for r in metric_results if r == "SEVERE")
    if s >= 2: return "RED"
    if s == 1: return "ORANGE"
    if y >= 2: return "ORANGE"
    if y == 1: return "YELLOW"
    return "GREEN"


# ════════════════════════════════════════════════════════════════════════════
# Per-strategy evaluation
# ════════════════════════════════════════════════════════════════════════════
def evaluate_strategy(cfg, today=None):
    today = today or date.today()
    name = cfg["name"]
    is_b = cfg["is_baseline"]
    T = dict(DEFAULTS)
    T.update(cfg.get("threshold_overrides") or {})

    guard = cfg.get("sample_size_guards", {})
    min_months = guard.get("min_months_for_sharpe_alert", 6)
    min_trades_wr = guard.get("min_trades_for_winrate_alert", 20)
    min_trades_t = guard.get("min_trades_for_tstat_alert", 20)

    # Load P&L
    fmt = cfg.get("pnl_format", "daily")
    pnl_df = load_pnl(cfg["_key"], fmt)
    if pnl_df is None or len(pnl_df) == 0:
        return {
            "name": name, "level": "GREEN", "reasons": [],
            "data_status": "no_pnl_data",
            "monitoring_active": cfg.get("monitoring_active", False),
            "metrics": {},
        }

    # Construct daily-pnl Series (for both modes — for per_trade, allocate trade
    # pnl to exit_date)
    daily = pd.Series(0.0,
                       index=pd.date_range(pnl_df["date"].min(), pnl_df["date"].max(), freq="D"))
    if fmt == "daily":
        s = pnl_df.set_index("date")["pnl"]
        s.index = pd.to_datetime(s.index)
        daily = daily.add(s, fill_value=0).fillna(0)
    else:  # per_trade
        for _, row in pnl_df.iterrows():
            d = pd.Timestamp(row["exit_date"]).normalize()
            if d in daily.index:
                daily.loc[d] += row["pnl"]
    trade_pnls = pnl_df["pnl"] if "pnl" in pnl_df.columns else None

    # Compute metrics
    live_sharpe, n_months = compute_sharpe_monthly(daily)
    p_wr, live_wr, n_trades = (compute_winrate_pvalue(trade_pnls, is_b.get("win_rate", 0.5))
                                if trade_pnls is not None else (float("nan"), float("nan"), 0))
    live_dd = compute_drawdown(daily)
    live_t, _ = (compute_tstat_per_trade(trade_pnls)
                  if trade_pnls is not None else (float("nan"), 0))
    live_uw = compute_underwater_days(daily)

    # Apply sample-size guards by suppressing alerts where data is insufficient
    if not cfg.get("monitoring_active", False):
        return {
            "name": name, "level": "GREEN", "reasons": ["monitoring_active = false (observational only)"],
            "data_status": "observational",
            "monitoring_active": False,
            "metrics": {
                "live_sharpe": live_sharpe, "n_months": n_months,
                "live_winrate": live_wr, "p_winrate": p_wr, "n_trades": n_trades,
                "live_drawdown": live_dd, "live_tstat": live_t,
                "underwater_days": live_uw,
            },
        }

    bands, reasons = [], []
    if n_months >= min_months:
        b, _, r = classify_sharpe(live_sharpe, is_b.get("sharpe_monthly", 0), T)
        bands.append(b);
        if r: reasons.append(f"[Sharpe {b}] " + r)
    if n_trades >= min_trades_wr and trade_pnls is not None:
        b, _, r = classify_winrate(p_wr, live_wr, is_b.get("win_rate", 0.5), T)
        bands.append(b);
        if r: reasons.append(f"[WinRate {b}] " + r)
    b, _, r = classify_drawdown(live_dd, is_b.get("max_drawdown", 0), T)
    bands.append(b);
    if r: reasons.append(f"[Drawdown {b}] " + r)
    if n_trades >= min_trades_t and trade_pnls is not None:
        b, _, r = classify_tstat(live_t, T)
        bands.append(b);
        if r: reasons.append(f"[t-stat {b}] " + r)
    is_uw = is_b.get("longest_underwater_days", 0)
    if live_uw > is_uw > 0:
        b, _, r = classify_underwater(live_uw, is_uw, T)
        bands.append(b);
        if r: reasons.append(f"[Underwater {b}] " + r)

    level = aggregate_alert_level(bands)

    return {
        "name": name,
        "level": level,
        "reasons": reasons,
        "data_status": "ok",
        "monitoring_active": True,
        "metrics": {
            "live_sharpe": live_sharpe, "n_months": n_months,
            "live_winrate": live_wr, "p_winrate": p_wr, "n_trades": n_trades,
            "live_drawdown": live_dd, "live_tstat": live_t,
            "underwater_days": live_uw,
        },
    }


# ════════════════════════════════════════════════════════════════════════════
# Output
# ════════════════════════════════════════════════════════════════════════════
LEVEL_EMOJI = {"GREEN": "🟢", "YELLOW": "🟡", "ORANGE": "🟠", "RED": "🔴"}


def write_status_md(results, run_dt):
    lines = [
        f"# Strategy Monitor — Status Dashboard",
        f"\nLast run: **{run_dt:%Y-%m-%d %H:%M UTC}**\n",
        f"Per-strategy reports: see `reports/{run_dt:%Y-%m-%d}/`. Alert history: `alert_history.csv`.",
        f"",
        f"## Summary\n",
        f"| Status | Count |",
        f"|---|---|",
    ]
    counts = {"GREEN": 0, "YELLOW": 0, "ORANGE": 0, "RED": 0, "OBSERVATIONAL": 0, "NO_DATA": 0}
    for r in results:
        if r["data_status"] == "no_pnl_data": counts["NO_DATA"] += 1
        elif r["data_status"] == "observational": counts["OBSERVATIONAL"] += 1
        else: counts[r["level"]] += 1
    for k in ["GREEN", "YELLOW", "ORANGE", "RED", "OBSERVATIONAL", "NO_DATA"]:
        emoji = LEVEL_EMOJI.get(k, "")
        lines.append(f"| {emoji} {k.title() if k != 'NO_DATA' else 'No P&L data'} | {counts[k]} |")
    lines.append("\n## Strategies\n")
    lines.append("| Strategy | Status | Sharpe (live) | Win% (live) | DD (live) | t/trade | Reasons |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in sorted(results, key=lambda r: ["RED","ORANGE","YELLOW","GREEN"].index(r["level"]) if r["data_status"]=="ok" else 99):
        m = r["metrics"]
        if r["data_status"] != "ok":
            label = "OBS" if r["data_status"] == "observational" else "NODATA"
            lines.append(f"| {r['name']} | _{label}_ | — | — | — | — | {', '.join(r['reasons']) if r['reasons'] else '—'} |")
            continue
        sh = f"{m['live_sharpe']:.2f}" if not np.isnan(m["live_sharpe"]) else "—"
        wr = f"{m['live_winrate']*100:.0f}%" if not np.isnan(m["live_winrate"]) else "—"
        dd = f"{m['live_drawdown']*100:.1f}%" if m["live_drawdown"] else "0.0%"
        tt = f"{m['live_tstat']:.2f}" if not np.isnan(m["live_tstat"]) else "—"
        emoji = LEVEL_EMOJI.get(r["level"], "")
        lines.append(f"| {r['name']} | {emoji} {r['level']} | {sh} | {wr} | {dd} | {tt} | {' / '.join(r['reasons']) if r['reasons'] else '—'} |")
    return "\n".join(lines) + "\n"


def write_per_strategy_report(result, run_dt):
    name = result["name"]
    m = result["metrics"]
    out_dir = os.path.join(REPORTS_DIR, run_dt.strftime("%Y-%m-%d"))
    os.makedirs(out_dir, exist_ok=True)
    safe_name = name.replace(" ", "_").replace("/", "-")
    path = os.path.join(out_dir, f"{safe_name}.md")
    lines = [
        f"# {name} — Monitor Report ({run_dt:%Y-%m-%d})",
        f"\n**Status**: {LEVEL_EMOJI.get(result['level'],'')} {result['level']}",
        f"\n**Data status**: {result['data_status']}",
        f"\n## Live metrics",
        "| Metric | Value |",
        "|---|---|",
        f"| Sharpe (monthly, live) | {m.get('live_sharpe', float('nan')):.2f} |",
        f"| Months of live data | {m.get('n_months', 0)} |",
        f"| Win rate (live) | {(m.get('live_winrate') or 0)*100:.0f}% |",
        f"| Live trade count | {m.get('n_trades', 0)} |",
        f"| Win-rate p-value | {m.get('p_winrate', float('nan')):.3f} |",
        f"| Current drawdown | {(m.get('live_drawdown') or 0)*100:.1f}% |",
        f"| t-stat per-trade | {m.get('live_tstat', float('nan')):.2f} |",
        f"| Underwater days (current) | {m.get('underwater_days', 0)} |",
        f"\n## Alert reasons",
    ]
    if result["reasons"]:
        for r in result["reasons"]:
            lines.append(f"- {r}")
    else:
        lines.append("- (none — all metrics in green band, or monitoring inactive)")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return path


def append_alert_history(results, run_dt):
    """Append-only log of alerts that fired today (not GREEN)."""
    rows = []
    for r in results:
        if r["data_status"] != "ok": continue
        if r["level"] == "GREEN": continue
        for reason in r["reasons"]:
            rows.append({
                "date": run_dt.strftime("%Y-%m-%d"),
                "strategy": r["name"],
                "level": r["level"],
                "reason": reason,
            })
    if not rows: return
    write_header = not os.path.exists(ALERT_LOG)
    with open(ALERT_LOG, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "strategy", "level", "reason"])
        if write_header: w.writeheader()
        w.writerows(rows)


# ════════════════════════════════════════════════════════════════════════════
# Main
# ════════════════════════════════════════════════════════════════════════════
def load_configs(strategy_filter=None):
    configs = []
    for fname in sorted(os.listdir(CONFIGS_DIR)):
        if not fname.endswith(".json") or fname.startswith("_"): continue
        key = fname[:-5]
        if strategy_filter and key != strategy_filter: continue
        with open(os.path.join(CONFIGS_DIR, fname)) as f:
            cfg = json.load(f)
        cfg["_key"] = key
        configs.append(cfg)
    return configs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", default=None, help="Run a single strategy by config-file basename")
    ap.add_argument("--dry-run", action="store_true", help="Print to console; don't write files")
    args = ap.parse_args()

    run_dt = datetime.utcnow()
    configs = load_configs(args.strategy)
    if not configs:
        print(f"No configs found in {CONFIGS_DIR}")
        sys.exit(1)

    results = []
    for cfg in configs:
        try:
            r = evaluate_strategy(cfg, today=run_dt.date())
            results.append(r)
        except Exception as e:
            results.append({
                "name": cfg.get("name", cfg["_key"]),
                "level": "GREEN", "reasons": [f"evaluation error: {e}"],
                "data_status": "error", "monitoring_active": False, "metrics": {},
            })

    # Console summary
    print(f"\nStrategy Monitor — {run_dt:%Y-%m-%d %H:%M UTC}")
    print("="*70)
    for r in results:
        emoji = LEVEL_EMOJI.get(r["level"], " ")
        status_tag = r["level"] if r["data_status"] == "ok" else r["data_status"].upper()
        print(f"  {emoji} {r['name']:<30}  {status_tag}")
        for reason in r["reasons"]:
            print(f"     • {reason}")
    print()

    if args.dry_run:
        print("(dry-run — no files written)")
        return

    # Write outputs
    status_md = write_status_md(results, run_dt)
    with open(STATUS_FILE, "w") as f:
        f.write(status_md)
    print(f"Wrote: {STATUS_FILE}")

    for r in results:
        path = write_per_strategy_report(r, run_dt)
        print(f"Wrote: {path}")

    append_alert_history(results, run_dt)
    print(f"Updated: {ALERT_LOG}")


if __name__ == "__main__":
    main()
