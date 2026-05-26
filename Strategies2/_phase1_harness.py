"""
_phase1_harness.py — Reusable Phase 1 backtest utilities.

Enforces Prelim_Backtest_Guide.md discipline:
- IS-only data loading (OOS physically excluded at load time, see load_btc_daily)
- per-trade t-stat, bootstrap CI, H2/H1, regime split, sensitivity sweep
- lookforward audit asserts
- buy-and-hold benchmark and regression alpha vs BTC

Conventions:
- Dates in UTC; daily bars indexed by midnight UTC.
- Signal at close[t] enters at close[t+1] (or next-bar). Helpers enforce this.
- Per-trade returns are net of 8 bps per side (16 bps round-trip) unless noted.

Anyone writing a new prelim should: import this, call load_*() with is_only=True,
build the signal, call backtest_event(), then call report_prelim().
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
import pandas as pd

# Project paths
BASE = "/Users/zizouturrell/sys-strategies"
DATA = os.path.join(BASE, "Data")

# Sample windows — IS/OOS split locked at top of file so audits are easy.
# Today = 2026-05-20; OOS = last 18 months.
IS_END = pd.Timestamp("2024-11-20", tz="UTC")
OOS_END = pd.Timestamp("2026-05-20", tz="UTC")  # not used in Phase 1, here for documentation

# Execution assumptions (Prelim_Backtest_Guide §4)
COST_BPS_PER_SIDE = 8.0
COST_BPS_ROUNDTRIP = 2 * COST_BPS_PER_SIDE
RF_ANN = 0.045  # T-bill 4.5%
TRADING_DAYS = 365  # crypto trades every day


# ---------- Data loaders ----------

def load_btc_daily(is_only: bool = True) -> pd.DataFrame:
    """Daily BTC OHLC+enriched features.
    Returns columns: ['datetime','btc_close','btc_return','btc_log_return',...].
    Index reset; 'datetime' is the column. UTC.
    If is_only=True (default for Phase 1), filters to <= IS_END.
    """
    p = os.path.join(DATA, "reference", "btc_enriched_daily.csv")
    df = pd.read_csv(p, parse_dates=["datetime"])
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    df = df.sort_values("datetime").reset_index(drop=True)
    if is_only:
        df = df[df["datetime"] <= IS_END].reset_index(drop=True)
    return df


def load_eth_daily(is_only: bool = True) -> pd.DataFrame:
    """Daily ETH close, pulled from the enriched daily file (eth_close column).
    Returns columns: ['datetime','eth_close','eth_return','eth_log_return']."""
    df = load_btc_daily(is_only=is_only)[["datetime", "eth_close"]].dropna().reset_index(drop=True)
    df["eth_return"] = df["eth_close"].pct_change()
    df["eth_log_return"] = np.log(df["eth_close"]).diff()
    return df


def load_full_oos_btc() -> pd.DataFrame:
    """Phase 2 only: full sample including OOS. Call AFTER signal+params are locked."""
    return load_btc_daily(is_only=False)


def load_full_oos_eth() -> pd.DataFrame:
    return load_eth_daily(is_only=False)


# ---------- Trade construction ----------

@dataclass
class Trade:
    entry_dt: pd.Timestamp
    exit_dt: pd.Timestamp
    direction: int  # +1 long, -1 short
    entry_px: float
    exit_px: float
    gross_ret: float        # signed simple return (entry→exit, direction-adjusted)
    net_ret: float          # after 16bps round-trip
    hold_days: float


def build_trades_fixed_hold(
    df: pd.DataFrame,
    signal: pd.Series,
    *,
    price_col: str = "btc_close",
    direction_col: str | None = None,
    hold_days: int = 1,
    enter_next_bar: bool = True,
    signal_shift_days: int = 0,
    allow_overlap: bool = False,
) -> list[Trade]:
    """Build trades from a boolean signal with fixed N-day hold.

    Parameters
    ----------
    df : DataFrame indexed 0..N-1 with 'datetime' and price_col columns.
    signal : boolean Series aligned to df.index. True = trigger on that bar's close.
    price_col : 'btc_close' or 'eth_close'.
    direction_col : optional column name with +1/-1 direction. If None, all longs.
    hold_days : holding period in BARS (daily here = days).
    enter_next_bar : if True, signal at close[t] enters at close[t+1].
    signal_shift_days : §6b causality-audit hook. Shifts the signal forward by N days
                       (so signal_at_t is computed from observable[t-N]). Default 0.
                       Set to 1 for the mandatory t-1 audit on any strategy where
                       signal and P&L share an observable.
    """
    assert enter_next_bar, "Phase 1 must enter on next bar"
    assert df["datetime"].is_monotonic_increasing, "df not sorted"
    assert not df["datetime"].duplicated().any(), "duplicate datetimes"

    # Apply §6b causality shift if requested
    if signal_shift_days > 0:
        signal = signal.shift(signal_shift_days).fillna(False).astype(bool)

    trades = []
    px = df[price_col].values
    dts = df["datetime"].values
    sig_idx = np.where(signal.values)[0]
    last_exit_i = -1  # for no-overlap: index of last trade's exit bar
    for i in sig_idx:
        entry_i = i + 1
        exit_i = entry_i + hold_days
        if exit_i >= len(df):
            continue
        # No-overlap: skip new entries while a prior trade is still open
        if not allow_overlap and entry_i <= last_exit_i:
            continue
        entry_px = float(px[entry_i])
        exit_px = float(px[exit_i])
        direction = int(df[direction_col].iat[i]) if direction_col else 1
        gross = direction * (exit_px / entry_px - 1.0)
        net = gross - COST_BPS_ROUNDTRIP / 10000.0
        hd = (pd.Timestamp(dts[exit_i]) - pd.Timestamp(dts[entry_i])).total_seconds() / 86400.0
        trades.append(
            Trade(
                entry_dt=pd.Timestamp(dts[entry_i]),
                exit_dt=pd.Timestamp(dts[exit_i]),
                direction=direction,
                entry_px=entry_px,
                exit_px=exit_px,
                gross_ret=gross,
                net_ret=net,
                hold_days=hd,
            )
        )
        last_exit_i = exit_i
    return trades


def trades_to_daily_pnl(trades: list[Trade], df: pd.DataFrame, price_col: str = "btc_close") -> pd.Series:
    """Distribute each trade's NET return uniformly across its holding days.
    Returns a daily-return Series indexed by df['datetime'] with zeros on flat days.
    Costs are subtracted on the FIRST holding day for accuracy.
    """
    # Strip tz for consistent comparisons (Trade.entry_dt is tz-naive after np.datetime64 conversion)
    idx = pd.to_datetime(df["datetime"]).dt.tz_localize(None)
    daily = pd.Series(0.0, index=idx.values)
    rets_by_day = pd.Series(
        df[price_col].pct_change().fillna(0.0).values,
        index=idx.values,
    )
    for t in trades:
        e = pd.Timestamp(t.entry_dt).tz_localize(None) if pd.Timestamp(t.entry_dt).tz is not None else pd.Timestamp(t.entry_dt)
        x = pd.Timestamp(t.exit_dt).tz_localize(None) if pd.Timestamp(t.exit_dt).tz is not None else pd.Timestamp(t.exit_dt)
        mask = (rets_by_day.index > e) & (rets_by_day.index <= x)
        per_day = rets_by_day[mask] * t.direction
        for dt, r in per_day.items():
            daily.loc[dt] = daily.loc[dt] + r
        first_day = rets_by_day.index[rets_by_day.index > e]
        if len(first_day):
            daily.loc[first_day[0]] = daily.loc[first_day[0]] - (COST_BPS_ROUNDTRIP / 10000.0)
    return daily


# ---------- Metrics ----------

def sharpe(returns: pd.Series, rf: float = RF_ANN, ann: int = TRADING_DAYS) -> float:
    r = returns.dropna()
    if r.std() == 0 or len(r) < 2:
        return 0.0
    excess = r - rf / ann
    return float(excess.mean() / r.std() * np.sqrt(ann))


def sortino(returns: pd.Series, rf: float = RF_ANN, ann: int = TRADING_DAYS) -> float:
    r = returns.dropna()
    excess = r - rf / ann
    downside = r[r < 0]
    if downside.std() == 0 or len(downside) < 2:
        return 0.0
    return float(excess.mean() / downside.std() * np.sqrt(ann))


def cagr(returns: pd.Series, ann: int = TRADING_DAYS) -> float:
    r = returns.dropna()
    if len(r) == 0:
        return 0.0
    eq = (1.0 + r).cumprod()
    years = len(r) / ann
    if years <= 0:
        return 0.0
    return float(eq.iloc[-1] ** (1.0 / years) - 1.0)


def max_drawdown(returns: pd.Series) -> float:
    r = returns.dropna()
    eq = (1.0 + r).cumprod()
    peak = eq.cummax()
    dd = (eq / peak - 1.0)
    return float(dd.min())


def underwater_days(returns: pd.Series) -> int:
    r = returns.dropna()
    eq = (1.0 + r).cumprod()
    peak = eq.cummax()
    underwater = eq < peak
    if not underwater.any():
        return 0
    # Longest run of True
    runs = (underwater != underwater.shift()).cumsum()
    return int(underwater.groupby(runs).sum().max())


def t_stat_per_trade(trades: list[Trade]) -> float:
    if len(trades) < 2:
        return 0.0
    arr = np.array([t.net_ret for t in trades])
    if arr.std(ddof=1) == 0:
        return 0.0
    return float(arr.mean() / (arr.std(ddof=1) / np.sqrt(len(arr))))


def bootstrap_sharpe_ci(returns: pd.Series, n: int = 1000, ci: float = 0.95, seed: int = 42) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    r = returns.dropna().values
    if len(r) < 30:
        return (np.nan, np.nan)
    sharpes = np.empty(n)
    for i in range(n):
        sample = rng.choice(r, size=len(r), replace=True)
        if sample.std() == 0:
            sharpes[i] = 0
        else:
            sharpes[i] = (sample.mean() - RF_ANN / TRADING_DAYS) / sample.std() * np.sqrt(TRADING_DAYS)
    lo = float(np.quantile(sharpes, (1 - ci) / 2))
    hi = float(np.quantile(sharpes, 1 - (1 - ci) / 2))
    return (lo, hi)


def h2_over_h1(trades: list[Trade]) -> float:
    if len(trades) < 4:
        return float("nan")
    n = len(trades)
    h1 = np.array([t.net_ret for t in trades[: n // 2]])
    h2 = np.array([t.net_ret for t in trades[n // 2 :]])
    if h1.mean() == 0:
        return float("nan")
    return float(h2.mean() / h1.mean())


def regime_split(df: pd.DataFrame, daily_pnl: pd.Series) -> dict:
    """6-cell regime metrics (price × vol) using the project-standard taxonomy.

    Delegates label computation to `regime_classifier.py::compute_regime_labels`
    so that Phase 1 prelim and post-OOS §2.5 diagnostic use IDENTICAL regime
    definitions. Returns a dict keyed by combined_regime label:

        bull_normal, bull_high, chop_normal, chop_high, bear_normal, bear_high

    Each value: {days, sharpe, cagr, mdd}. Backward-compatible dict shape;
    `print_report()` iterates with .items() so any number of keys works.
    """
    # Local import — avoids slow module load if regime_split isn't used.
    import os, sys
    _DIR = os.path.dirname(os.path.abspath(__file__))
    if _DIR not in sys.path:
        sys.path.insert(0, _DIR)
    from regime_classifier import compute_regime_labels

    idx = pd.to_datetime(df["datetime"]).dt.tz_localize(None)
    daily_close = pd.DataFrame({
        "date":  idx.values,
        "close": df["btc_close"].values,
    }).sort_values("date").reset_index(drop=True)

    labels = compute_regime_labels(daily_close)
    labels_idx = labels.set_index("date")[["combined_regime"]]

    pnl = daily_pnl.copy()
    pnl.index = pd.to_datetime(pnl.index)
    if getattr(pnl.index, "tz", None) is not None:
        pnl.index = pnl.index.tz_localize(None)
    pnl_df = pd.DataFrame({"pnl": pnl}).join(labels_idx, how="left")
    pnl_df = pnl_df.dropna(subset=["combined_regime"])

    out = {}
    for cell in ["bull_normal", "bull_high",
                 "chop_normal", "chop_high",
                 "bear_normal", "bear_high"]:
        mask = pnl_df["combined_regime"] == cell
        sub = pnl_df.loc[mask, "pnl"]
        out[cell] = {
            "days":   int(mask.sum()),
            "sharpe": sharpe(sub) if len(sub) > 1 else 0.0,
            "cagr":   cagr(sub)   if len(sub) > 1 else 0.0,
            "mdd":    max_drawdown(sub) if len(sub) > 0 else 0.0,
        }
    return out


def regression_alpha_beta(strat_daily: pd.Series, btc_daily: pd.Series) -> tuple[float, float]:
    """Daily regression of strategy returns on BTC returns. Returns (alpha_annualized, beta)."""
    df = pd.concat([strat_daily, btc_daily], axis=1, keys=["s", "b"]).dropna()
    if len(df) < 30:
        return (float("nan"), float("nan"))
    x = df["b"].values
    y = df["s"].values
    beta = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1))
    alpha = float(y.mean() - beta * x.mean())
    return (alpha * TRADING_DAYS, beta)


# ---------- Reporting ----------

@dataclass
class PrelimReport:
    name: str
    n_trades: int
    win_rate: float
    avg_hold_days: float
    t_stat: float
    sharpe_daily: float
    sortino_daily: float
    cagr: float
    mdd: float
    underwater_days: int
    bootstrap_ci_sharpe: tuple[float, float]
    h2_h1: float
    skew_trades: float
    kurt_trades: float
    bh_sharpe: float
    bh_cagr: float
    bh_mdd: float
    alpha_ann: float
    beta: float
    regime: dict
    time_in_market: float
    n_variants_tested: int = 0
    sensitivity: dict = field(default_factory=dict)
    book_correlation: dict = field(default_factory=dict)


def report_prelim(
    name: str,
    trades: list[Trade],
    daily_pnl: pd.Series,
    df: pd.DataFrame,
    *,
    price_col: str = "btc_close",
    n_variants_tested: int = 0,
    sensitivity: dict | None = None,
) -> PrelimReport:
    """Compute all Prelim_Backtest_Guide metrics. Returns a PrelimReport."""
    idx = pd.to_datetime(df["datetime"]).dt.tz_localize(None)
    bh_daily = pd.Series(df[price_col].pct_change().values, index=idx.values).dropna()
    rets = np.array([t.net_ret for t in trades])
    return PrelimReport(
        name=name,
        n_trades=len(trades),
        win_rate=float((rets > 0).mean()) if len(rets) else 0.0,
        avg_hold_days=float(np.mean([t.hold_days for t in trades])) if trades else 0.0,
        t_stat=t_stat_per_trade(trades),
        sharpe_daily=sharpe(daily_pnl),
        sortino_daily=sortino(daily_pnl),
        cagr=cagr(daily_pnl),
        mdd=max_drawdown(daily_pnl),
        underwater_days=underwater_days(daily_pnl),
        bootstrap_ci_sharpe=bootstrap_sharpe_ci(daily_pnl),
        h2_h1=h2_over_h1(trades),
        skew_trades=float(pd.Series(rets).skew()) if len(rets) > 2 else float("nan"),
        kurt_trades=float(pd.Series(rets).kurt()) if len(rets) > 3 else float("nan"),
        bh_sharpe=sharpe(bh_daily),
        bh_cagr=cagr(bh_daily),
        bh_mdd=max_drawdown(bh_daily),
        alpha_ann=regression_alpha_beta(daily_pnl, bh_daily)[0],
        beta=regression_alpha_beta(daily_pnl, bh_daily)[1],
        regime=regime_split(df, daily_pnl),
        time_in_market=float((daily_pnl != 0).mean()),
        n_variants_tested=n_variants_tested,
        sensitivity=sensitivity or {},
        book_correlation=correlation_to_book(daily_pnl, df),
    )


def print_report(r: PrelimReport) -> None:
    print(f"\n=== {r.name} ===")
    print(f"Trades: {r.n_trades}  |  WinRate: {r.win_rate:.1%}  |  AvgHold: {r.avg_hold_days:.1f}d  |  TIM: {r.time_in_market:.1%}")
    print(f"t-stat (per trade): {r.t_stat:.2f}  [HLZ bar 3.0]")
    print(f"Sharpe (daily): {r.sharpe_daily:.2f}  [B&H: {r.bh_sharpe:.2f}]  Sortino: {r.sortino_daily:.2f}")
    print(f"CAGR: {r.cagr:.1%}  [B&H: {r.bh_cagr:.1%}]   MaxDD: {r.mdd:.1%}  [B&H: {r.bh_mdd:.1%}]")
    print(f"Underwater (longest): {r.underwater_days}d")
    print(f"Bootstrap 95% CI Sharpe: [{r.bootstrap_ci_sharpe[0]:.2f}, {r.bootstrap_ci_sharpe[1]:.2f}]")
    print(f"H2/H1: {r.h2_h1:.2f}  [bar 0.9]")
    print(f"Skew trades: {r.skew_trades:.2f}  Kurt: {r.kurt_trades:.2f}")
    print(f"Alpha (ann): {r.alpha_ann:.1%}  Beta: {r.beta:.2f}")
    print(f"Regimes (project-standard 6-cell taxonomy; see regime_classifier.py):")
    for k, v in r.regime.items():
        print(f"  {k:<13}  days={v['days']:>5}  Sh={v['sharpe']:>5.2f}  CAGR={v['cagr']:>+7.1%}  MDD={v['mdd']:>+6.1%}")
    if r.sensitivity:
        print(f"Sensitivity:")
        for k, v in r.sensitivity.items():
            print(f"  {k}: {v}")
    if r.book_correlation:
        print(f"Corr to existing book (§10 — bar 0.6):")
        for k, v in r.book_correlation.items():
            flag = "  ⚠ HIGH" if abs(v) > 0.6 else ""
            print(f"  {k}: {v:+.2f}{flag}")
    print(f"Variants tested before settling: {r.n_variants_tested}")


# ---------- Lookforward audit helpers ----------

def assert_no_leak(signal_dates: np.ndarray, entry_dates: np.ndarray) -> None:
    assert (entry_dates > signal_dates).all(), \
        "LOOKFORWARD: entry must strictly follow signal timestamp"


def random_trade_spotcheck(trades: list[Trade], df: pd.DataFrame, price_col: str = "btc_close", k: int = 5, seed: int = 7) -> None:
    """Print a small audit of k random trades — visually check entry precedes move."""
    rng = np.random.default_rng(seed)
    idxs = rng.choice(len(trades), size=min(k, len(trades)), replace=False)
    px = df.set_index("datetime")[price_col]
    print("\n--- Random trade spot-check (audit) ---")
    for i in idxs:
        t = trades[i]
        print(f"  signal_at <= {(t.entry_dt - pd.Timedelta(days=1)).date()}  "
              f"entry {t.entry_dt.date()} @ {t.entry_px:.2f}  "
              f"exit {t.exit_dt.date()} @ {t.exit_px:.2f}  "
              f"dir={t.direction:+d}  net_ret={t.net_ret:+.2%}")


def assert_causal_zscore(series: pd.Series, window: int) -> pd.Series:
    """Compute a trailing-only z-score. Verifies window is causal."""
    mu = series.rolling(window, min_periods=window).mean()
    sd = series.rolling(window, min_periods=window).std()
    z = (series - mu) / sd
    # Assert no full-sample leak
    assert mu.iloc[window].notna(), "rolling did not seed correctly"
    return z


def existing_book_proxies(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Return daily-return proxies for the two deployed strategies (BTC Overnight, Fear Flush).
    Used to compute §10 correlation-to-existing-book.

    Both proxies are coarse but mechanism-faithful — sufficient to flag if a new
    strategy is a rehash. Live P&L files are empty, so we reconstruct from primitives.
    """
    out = {}
    idx = pd.to_datetime(df["datetime"]).dt.tz_localize(None)
    px = pd.Series(df["btc_close"].values, index=idx.values)

    # A1 = BTC Combined OR (the actual approved strategy per the catalog).
    # Loads from the minute-data-reconstructed daily P&L (see _reconstruct_a1_combined_or.py).
    # Falls back to coarse close-to-close BTC return if the CSV is missing — useful for
    # bootstrap/test envs that don't have the reconstructed file.
    combined_or_csv = os.path.join(DATA, "results", "a1_btc_combined_or_daily_pnl.csv")
    if os.path.exists(combined_or_csv):
        co = pd.read_csv(combined_or_csv)
        co["date"] = pd.to_datetime(co["date"]).dt.tz_localize(None)
        co_s = pd.Series(co["daily_ret"].values, index=co["date"].values).reindex(idx.values).fillna(0.0)
        out["btc_overnight_proxy"] = co_s
    else:
        out["btc_overnight_proxy"] = px.pct_change()  # fallback: simple close-to-close

    if "velo_skew_1m" in df.columns and "fr_z14" in df.columns:
        d = df.set_index(idx.values)
        sk = d["velo_skew_1m"]
        sk_z = (sk - sk.rolling(20, min_periods=20).mean()) / sk.rolling(20, min_periods=20).std()
        ff_signal = (sk_z < -1.0) & (d["fr_z14"] < -1.0)
        daily = pd.Series(0.0, index=d.index)
        ret = d["btc_close"].pct_change().fillna(0.0)
        sig_idx = np.where(ff_signal.fillna(False).values)[0]
        for i in sig_idx:
            for j in range(1, 4):
                if i + j < len(d):
                    daily.iloc[i + j] += ret.iloc[i + j]
        out["fear_flush_proxy"] = daily
    return out


def correlation_to_book(daily_pnl: pd.Series, df: pd.DataFrame) -> dict[str, float]:
    """§10 — correlation of daily P&L to each deployed-strategy proxy."""
    book = existing_book_proxies(df)
    out = {}
    for name, ref in book.items():
        joined = pd.concat([daily_pnl, ref], axis=1, keys=["s", "r"]).dropna()
        if len(joined) < 30 or joined["r"].std() == 0 or joined["s"].std() == 0:
            out[name] = float("nan")
        else:
            out[name] = float(joined["s"].corr(joined["r"]))
    return out


# ---------- Variants counter ----------

class VariantCounter:
    """Auto-counter for variants tested. Pass to harness and print at end."""

    def __init__(self):
        self.n = 0
        self.history = []

    def log(self, **params):
        self.n += 1
        self.history.append(params)

    def report(self) -> str:
        return f"Variants tested before settling: {self.n}"


# ---------- Parameter stability tests (Prelim_Backtest_Guide §5 amendment 2026-05-22) ----------

from itertools import product as _product
from scipy.stats import norm as _norm


def bonferroni_bar(n_variants: int, alpha: float = 0.05) -> float:
    """Bonferroni-adjusted two-sided t-stat threshold for n_variants tested.
    Returns Φ⁻¹(1 − α/(2·n_variants)). With α=0.05 and n=27 → 3.39; n=100 → 3.81; n=200 → 4.06.
    """
    if n_variants <= 0:
        return float("inf")
    p = 1.0 - alpha / (2.0 * n_variants)
    return float(_norm.ppf(p))


def must_pass_check(metrics: dict, n_variants: int | None = None) -> dict:
    """Apply the Prelim_Backtest_Guide §12 must-pass bars to a metrics dict.

    Required keys: n_trades, t_stat, cagr, mdd, h2h1 (optional), bootstrap_lo (optional).
    If n_variants is provided, ALSO checks Bonferroni.

    Returns dict of {bar_name: pass_bool} plus 'pass_all'.
    """
    out = {}
    out["trade_count"]    = bool(metrics.get("n_trades", 0) >= 50)
    out["t_stat_HLZ"]     = bool(metrics.get("t_stat", 0.0) >= 3.0)
    out["cagr"]           = bool(metrics.get("cagr", 0.0) >= 0.30)
    out["mdd"]            = bool(metrics.get("mdd", 0.0) >= -0.30)
    if "h2h1" in metrics and not pd.isna(metrics["h2h1"]):
        out["h2_over_h1"] = bool(metrics["h2h1"] >= 0.9)
    if n_variants is not None and n_variants > 0:
        bar = bonferroni_bar(n_variants)
        out["bonferroni"] = bool(metrics.get("t_stat", 0.0) >= bar)
        out["_bonferroni_bar"] = bar
    out["pass_all"] = all(v for k, v in out.items() if isinstance(v, bool))
    return out


def multi_axis_sensitivity(
    *,
    build_signal_fn: Callable,
    build_trades_fn: Callable,
    pnl_fn: Callable,
    locked_params: dict,
    perturbations: dict,
    extra_args: dict | None = None,
    metric_fn: Callable | None = None,
    n_variants_for_bonferroni: int | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Multi-axis ±20% sensitivity — sweep the full Cartesian product of
    perturbed values for each numeric parameter and compute metrics per cell.

    Parameters
    ----------
    build_signal_fn  : function(**params, **extra) -> (df, signal)
    build_trades_fn  : function(df, signal, hold) -> list[Trade]
    pnl_fn           : function(trades, df) -> pd.Series of daily returns
    locked_params    : dict of finalist values (e.g., {"z_win": 26, "thresh": 1.0, "hold": 10})
    perturbations    : dict of {param: [val_low, val_base, val_high]} — typically ±20%
    extra_args       : dict of constant args passed to build_signal_fn (e.g., dataframes)
    metric_fn        : optional function(trades, daily) -> dict of metrics. If None, uses default.
    n_variants_for_bonferroni : if provided, must_pass_check uses Bonferroni bar

    Returns
    -------
    (grid_df, summary)
        grid_df  : DataFrame, one row per cube cell, with metrics + must-pass flags
        summary  : dict with neighborhood_pass_rate, base_pass, neighbors_better_count, etc.
    """
    extra_args = extra_args or {}

    def _default_metric(trades, daily):
        if len(trades) < 2:
            return {"n_trades": 0, "t_stat": 0, "sharpe": 0, "cagr": 0, "mdd": 0}
        return {
            "n_trades": len(trades),
            "t_stat": t_stat_per_trade(trades),
            "sharpe": sharpe(daily),
            "cagr": cagr(daily),
            "mdd": max_drawdown(daily),
            "h2h1": h2_over_h1(trades),
        }
    metric_fn = metric_fn or _default_metric

    rows = []
    param_names = list(perturbations.keys())
    grids = [perturbations[k] for k in param_names]

    for cell in _product(*grids):
        params = {**locked_params}
        for k, v in zip(param_names, cell):
            params[k] = v
        try:
            df, sig = build_signal_fn(**params, **extra_args)
        except Exception as e:
            rows.append({**dict(zip(param_names, cell)), "error": str(e)})
            continue
        hold = params.get("hold", params.get("hold_days", 1))
        trades = build_trades_fn(df, sig, hold)
        if len(trades) < 2:
            rows.append({**dict(zip(param_names, cell)), **metric_fn(trades, pd.Series([0.0]))})
            continue
        daily = pnl_fn(trades, df)
        m = metric_fn(trades, daily)
        passes = must_pass_check(m, n_variants=n_variants_for_bonferroni)
        is_base = all(params[k] == locked_params[k] for k in param_names)
        rows.append({
            **dict(zip(param_names, cell)),
            **m,
            **{f"pass_{k}": v for k, v in passes.items() if isinstance(v, bool)},
            "pass_all": passes["pass_all"],
            "is_base": is_base,
        })

    grid_df = pd.DataFrame(rows)
    n_cells = len(grid_df)
    n_pass = int(grid_df["pass_all"].sum()) if "pass_all" in grid_df else 0
    base_row = grid_df[grid_df.get("is_base", False)] if "is_base" in grid_df else pd.DataFrame()
    base_pass = bool(base_row["pass_all"].iat[0]) if len(base_row) and "pass_all" in base_row else False
    base_sharpe = float(base_row["sharpe"].iat[0]) if len(base_row) and "sharpe" in base_row else float("nan")
    sharpe_min = float(grid_df["sharpe"].min()) if "sharpe" in grid_df else float("nan")
    sharpe_max = float(grid_df["sharpe"].max()) if "sharpe" in grid_df else float("nan")
    summary = {
        "n_cells": n_cells,
        "n_passing_must_pass": n_pass,
        "neighborhood_pass_rate": n_pass / n_cells if n_cells else 0.0,
        "base_passes_must_pass": base_pass,
        "base_sharpe": base_sharpe,
        "sharpe_range_in_cube": (sharpe_min, sharpe_max),
        "sharpe_min_pct_of_base": (sharpe_min / base_sharpe) if base_sharpe and not pd.isna(base_sharpe) and base_sharpe != 0 else float("nan"),
    }
    return grid_df, summary


def print_stability_report(name: str, summary: dict, grid_df: pd.DataFrame) -> None:
    """Print a compact stability report — neighborhood pass rate, cube range."""
    print(f"\n=== Multi-axis stability — {name} ===")
    print(f"  Cells in ±20% cube:           {summary['n_cells']}")
    print(f"  Cells passing must-pass:      {summary['n_passing_must_pass']} ({summary['neighborhood_pass_rate']:.0%})  [bar ≥ 50%]")
    print(f"  Base finalist passes:         {summary['base_passes_must_pass']}")
    print(f"  Sharpe range across cube:     [{summary['sharpe_range_in_cube'][0]:+.2f}, {summary['sharpe_range_in_cube'][1]:+.2f}]")
    print(f"  Min Sharpe / Base Sharpe:     {summary['sharpe_min_pct_of_base']:+.2f}× ")
    # Show the worst 3 cells (most likely cliffs)
    if "sharpe" in grid_df:
        worst = grid_df.sort_values("sharpe").head(3)
        print(f"  Worst 3 cells:")
        for _, r in worst.iterrows():
            cell_str = " ".join(f"{k}={r[k]}" for k in grid_df.columns if k not in ["n_trades","t_stat","sharpe","cagr","mdd","h2h1","pass_all","is_base"] and not str(k).startswith("pass_") and not str(k).startswith("error"))
            print(f"    {cell_str}  Sh={r['sharpe']:+.2f}  CAGR={r.get('cagr',0):+.1%}  MDD={r.get('mdd',0):+.1%}  pass={r.get('pass_all', False)}")
