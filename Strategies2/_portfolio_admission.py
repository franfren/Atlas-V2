"""
_portfolio_admission.py — New-strategy admission test.

For any candidate strategy (specified by a daily P&L CSV or harness-proxy
identifier), evaluate whether it adds value to an existing portfolio.

Reports per IC 2026-05-23 decision (metrics-only, no automated verdict):
- correlation of candidate to existing portfolio P&L
- correlation of candidate to each individual sleeve
- portfolio metrics WITH vs WITHOUT candidate at weights {5%, 10%, 20%, 30%}
- marginal Sharpe, marginal MDD reduction, marginal vol contribution
- candidate's standalone metrics for context

Output is a structured dict + a printable report; no go/no-go verdict.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
import pandas as pd

from _phase1_harness import sharpe, sortino, cagr, max_drawdown, TRADING_DAYS
from _portfolio import Portfolio, Sleeve, _load_pnl_csv, _load_harness_proxy


def _load_candidate(pnl_source: str) -> pd.Series:
    if pnl_source.startswith("csv:"):
        path = pnl_source[4:]
        if not os.path.isabs(path):
            from _phase1_harness import DATA
            path = os.path.join(DATA, "results", path)
        return _load_pnl_csv(path)
    if pnl_source.startswith("harness:"):
        return _load_harness_proxy(pnl_source[8:])
    # bare path → assume CSV
    if not os.path.isabs(pnl_source):
        from _phase1_harness import DATA
        pnl_source = os.path.join(DATA, "results", pnl_source)
    return _load_pnl_csv(pnl_source)


def correlation_to_portfolio(candidate: pd.Series, portfolio: Portfolio) -> float:
    p_ret = portfolio.daily_pnl()
    df = pd.concat([candidate, p_ret], axis=1, keys=["c", "p"]).dropna()
    if len(df) < 30:
        return float("nan")
    return float(df["c"].corr(df["p"]))


def correlation_to_each_sleeve(candidate: pd.Series, portfolio: Portfolio) -> dict[str, float]:
    out = {}
    for s in portfolio.sleeves:
        df = pd.concat([candidate, s.daily_pnl], axis=1, keys=["c", "s"]).dropna()
        if len(df) < 30:
            out[s.id] = float("nan")
        else:
            out[s.id] = float(df["c"].corr(df["s"]))
    return out


def _portfolio_with_candidate(portfolio: Portfolio, candidate: pd.Series,
                                weight: float) -> pd.Series:
    """Daily return of (1-w) × current_portfolio + w × candidate, on the
    intersection of the candidate's history and the portfolio's history."""
    p_ret = portfolio.daily_pnl()
    df = pd.concat([p_ret, candidate], axis=1, keys=["p", "c"]).dropna()
    return (1 - weight) * df["p"] + weight * df["c"]


def admission_test(portfolio: Portfolio, candidate_pnl_source: str,
                    candidate_name: str = "candidate",
                    weights: tuple[float, ...] = (0.05, 0.10, 0.20, 0.30)) -> dict:
    """Run the full admission diagnostic and return a structured dict."""
    candidate = _load_candidate(candidate_pnl_source)
    candidate.name = candidate_name

    # Candidate standalone
    cand_alone = {
        "name": candidate_name,
        "n_days": int(len(candidate)),
        "start": candidate.index.min(),
        "end": candidate.index.max(),
        "sharpe": sharpe(candidate),
        "cagr": cagr(candidate),
        "mdd": max_drawdown(candidate),
        "ann_vol": float(candidate.std() * np.sqrt(TRADING_DAYS)),
    }

    # Correlations
    corr_port = correlation_to_portfolio(candidate, portfolio)
    corr_each = correlation_to_each_sleeve(candidate, portfolio)

    # Portfolio metrics baseline (over the overlap window with candidate, for apples-to-apples)
    p_ret = portfolio.daily_pnl()
    overlap_idx = p_ret.index.intersection(candidate.index)
    p_overlap = p_ret.reindex(overlap_idx).dropna()
    base = {
        "n_days_overlap": int(len(p_overlap)),
        "sharpe": sharpe(p_overlap),
        "cagr": cagr(p_overlap),
        "mdd": max_drawdown(p_overlap),
        "ann_vol": float(p_overlap.std() * np.sqrt(TRADING_DAYS)),
    }

    # Marginal contribution at various weights
    marginal = []
    for w in weights:
        combined = _portfolio_with_candidate(portfolio, candidate, weight=w)
        if len(combined) < 30:
            continue
        marginal.append({
            "weight": w,
            "sharpe": sharpe(combined),
            "cagr": cagr(combined),
            "mdd": max_drawdown(combined),
            "ann_vol": float(combined.std() * np.sqrt(TRADING_DAYS)),
            "delta_sharpe": sharpe(combined) - base["sharpe"],
            "delta_cagr": cagr(combined) - base["cagr"],
            "delta_mdd_pp": (max_drawdown(combined) - base["mdd"]) * 100,  # positive = MDD got less bad
            "delta_vol_ann": (combined.std() - p_overlap.std()) * np.sqrt(TRADING_DAYS),
        })

    return {
        "candidate": cand_alone,
        "portfolio_name": portfolio.name,
        "portfolio_baseline": base,
        "correlation_to_portfolio": corr_port,
        "correlation_to_sleeves": corr_each,
        "marginal_contribution": marginal,
    }


def print_admission_report(result: dict) -> None:
    c = result["candidate"]
    base = result["portfolio_baseline"]
    print("=" * 78)
    print(f"ADMISSION TEST — {c['name']} vs portfolio '{result['portfolio_name']}'")
    print("=" * 78)
    print(f"\nCandidate standalone (full history):")
    print(f"  Range: {c['start'].date()} → {c['end'].date()}  ({c['n_days']} days)")
    print(f"  Sharpe {c['sharpe']:+.2f}  CAGR {c['cagr']:+.1%}  MDD {c['mdd']:+.1%}  AnnVol {c['ann_vol']:.1%}")

    print(f"\nPortfolio baseline (overlap window with candidate, {base['n_days_overlap']} days):")
    print(f"  Sharpe {base['sharpe']:+.2f}  CAGR {base['cagr']:+.1%}  MDD {base['mdd']:+.1%}  AnnVol {base['ann_vol']:.1%}")

    print(f"\nCorrelation to PORTFOLIO P&L:  {result['correlation_to_portfolio']:+.2f}")
    print(f"\nCorrelation to each SLEEVE:")
    for sid, c_val in result["correlation_to_sleeves"].items():
        if not pd.isna(c_val):
            print(f"  {sid:<12s}  {c_val:+.2f}")

    print(f"\nMarginal contribution (portfolio metrics with candidate at weight w):")
    print(f"  {'Weight':>6s}  {'Sharpe':>7s}  {'ΔSh':>7s}  {'CAGR':>7s}  {'ΔCAGR':>8s}  "
          f"{'MDD':>7s}  {'ΔMDD':>8s}  {'AnnVol':>7s}")
    for m in result["marginal_contribution"]:
        print(f"  {m['weight']:>5.0%}   {m['sharpe']:>+6.2f}  {m['delta_sharpe']:>+6.2f}  "
              f"{m['cagr']:>+6.1%}  {m['delta_cagr']:>+7.1%}  "
              f"{m['mdd']:>+6.1%}  {m['delta_mdd_pp']:>+7.1f}pp  {m['ann_vol']:>6.1%}")

    print("\nNotes for IC:")
    print("  - Positive ΔSh = candidate raises portfolio Sharpe at that weight")
    print("  - Positive ΔMDD = candidate REDUCES drawdown (MDD became less negative)")
    print("  - Correlation thresholds (heuristic, IC discretion):")
    print("    * < 0.3:    strong diversification candidate")
    print("    * 0.3-0.6:  acceptable per §10 (≤0.6 bar)")
    print("    * > 0.6:    rehash of existing sleeve — flag")
    print("  - No automated verdict per IC 2026-05-23 decision: metrics inform, IC decides.")
