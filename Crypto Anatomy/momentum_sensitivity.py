"""
EMA Parameter Sensitivity + Return Distribution Analysis
=========================================================
Tests hourly EMA(5, X) with daily EMA(5, X) confirmation
across slow values: 21, 26, 31, 46, 51, 55, 62, 66

For each combo, produces:
  - Summary stats (Sharpe, CAGR, MaxDD, etc.) for IS/OOS/Full
  - Monthly P&L distribution
  - Yearly P&L breakdown
  - % of positive months, worst month, best month
"""

import pandas as pd
import numpy as np
import glob
import os

# ─── Configuration ───────────────────────────────────────────────────────────
STARTING_CAPITAL = 1_000_000
FIXED_NOTIONAL = 1_000_000
TRADE_COST_FIXED = 10
SLIPPAGE_BPS = 2
IS_CUTOFF = "2024-01-01"

FAST_EMA = 5
SLOW_VALUES = [15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Data")


# ─── Data Loading ────────────────────────────────────────────────────────────
def load_all_data():
    files = sorted(glob.glob(os.path.join(DATA_DIR, "BTCUSDT_*_gapless_minute.csv")))
    dfs = [pd.read_csv(f, parse_dates=["datetime"]) for f in files]
    data = pd.concat(dfs, ignore_index=True).sort_values("datetime").reset_index(drop=True)
    data["datetime"] = pd.to_datetime(data["datetime"], utc=True)
    return data


def resample_bars(df, freq):
    return df.set_index("datetime").resample(freq).agg({
        "open": "first", "high": "max", "low": "min",
        "close": "last", "volume": "sum",
    }).dropna()


def ema_cross_signal(series, fast, slow):
    ema_f = series.ewm(span=fast, adjust=False).mean()
    ema_s = series.ewm(span=slow, adjust=False).mean()
    return (ema_f > ema_s).astype(int)


# ─── Precompute all signals ─────────────────────────────────────────────────
def compute_signals(df):
    """Compute hourly and daily EMA signals for all slow values."""
    hourly = resample_bars(df, "1h")
    daily = resample_bars(df, "1D")

    signal_cols = {}

    for slow in SLOW_VALUES:
        h_col = f"hr_{FAST_EMA}_{slow}"
        d_col = f"dy_{FAST_EMA}_{slow}"

        hourly[h_col] = ema_cross_signal(hourly["close"], FAST_EMA, slow)
        daily[d_col] = ema_cross_signal(daily["close"], FAST_EMA, slow)
        signal_cols[slow] = (h_col, d_col)

    # Map back to minute bars
    df = df.set_index("datetime")
    for slow in SLOW_VALUES:
        h_col, d_col = signal_cols[slow]
        df = df.join(hourly[[h_col]], how="left")
        df[h_col] = df[h_col].ffill().fillna(0).astype(int)
        df = df.join(daily[[d_col]], how="left")
        df[d_col] = df[d_col].ffill().fillna(0).astype(int)

    df = df.reset_index()
    return df, signal_cols


# ─── Backtester ──────────────────────────────────────────────────────────────
def run_backtest(df, h_col, d_col, mode="long_only"):
    n = len(df)
    close = df["close"].values
    datetimes = df["datetime"].values

    signal = df[h_col].values & df[d_col].values

    if mode == "long_short":
        desired_pos = np.where(signal == 1, 1, -1)
    else:
        desired_pos = signal.astype(int)

    capital = float(STARTING_CAPITAL)
    current_pos = 0
    entry_price = 0.0
    qty = 0.0

    slippage_per_side = TRADE_COST_FIXED + (SLIPPAGE_BPS * FIXED_NOTIONAL / 10_000)

    trades = []
    equity = np.zeros(n)
    trade_count = 0

    for i in range(n):
        price = close[i]
        target = desired_pos[i]

        if target != current_pos:
            if current_pos != 0:
                pnl = current_pos * qty * (price - entry_price)
                capital += pnl - slippage_per_side
                if trades:
                    trades[-1]["exit_time"] = datetimes[i]
                    trades[-1]["exit_price"] = price
                    trades[-1]["pnl"] = pnl - 2 * slippage_per_side

            if target != 0:
                qty = FIXED_NOTIONAL / price
                entry_price = price
                capital -= slippage_per_side
                trade_count += 1
                trades.append({
                    "entry_time": datetimes[i],
                    "entry_price": price,
                    "direction": "long" if target == 1 else "short",
                    "qty": qty,
                })
            else:
                qty = 0.0
                entry_price = 0.0

            current_pos = target

        if current_pos != 0:
            equity[i] = capital + current_pos * qty * (price - entry_price)
        else:
            equity[i] = capital

    # Close open position at end
    if current_pos != 0:
        price = close[-1]
        pnl = current_pos * qty * (price - entry_price)
        capital += pnl - slippage_per_side
        if trades:
            trades[-1]["exit_time"] = datetimes[-1]
            trades[-1]["exit_price"] = price
            trades[-1]["pnl"] = pnl - 2 * slippage_per_side
        equity[-1] = capital

    return equity, trades, trade_count, capital


# ─── Analytics ───────────────────────────────────────────────────────────────
def compute_stats(equity_curve, trades, trade_count, final_capital, df):
    equity = pd.Series(equity_curve, index=df["datetime"])
    daily_eq = equity.resample("1D").last().dropna()
    daily_ret = daily_eq.pct_change().dropna()

    total_ret = (final_capital - STARTING_CAPITAL) / STARTING_CAPITAL
    years = (df["datetime"].iloc[-1] - df["datetime"].iloc[0]).days / 365.25

    if years > 0 and final_capital > 0:
        cagr = (final_capital / STARTING_CAPITAL) ** (1 / years) - 1
    else:
        cagr = float("nan")

    sharpe = (daily_ret.mean() / daily_ret.std() * np.sqrt(365)) if daily_ret.std() > 0 else 0

    cummax = daily_eq.cummax()
    drawdown = (daily_eq - cummax) / cummax
    max_dd = drawdown.min()

    if trades:
        tdf = pd.DataFrame(trades)
        completed = tdf["pnl"].notna()
        wins = (tdf.loc[completed, "pnl"] > 0).sum()
        total_completed = completed.sum()
        win_rate = wins / total_completed if total_completed > 0 else 0
        avg_win = tdf.loc[completed & (tdf["pnl"] > 0), "pnl"].mean() if wins > 0 else 0
        avg_loss = tdf.loc[completed & (tdf["pnl"] <= 0), "pnl"].mean() if (total_completed - wins) > 0 else 0
        profit_factor = (tdf.loc[completed & (tdf["pnl"] > 0), "pnl"].sum() /
                         abs(tdf.loc[completed & (tdf["pnl"] <= 0), "pnl"].sum())) \
            if (total_completed - wins) > 0 and abs(tdf.loc[completed & (tdf["pnl"] <= 0), "pnl"].sum()) > 0 else float("inf")
    else:
        win_rate = avg_win = avg_loss = 0
        profit_factor = 0
        total_completed = 0

    slippage_per_side = TRADE_COST_FIXED + (SLIPPAGE_BPS * FIXED_NOTIONAL / 10_000)

    return {
        "total_return_pct": total_ret * 100,
        "cagr_pct": cagr * 100 if not np.isnan(cagr) else float("nan"),
        "sharpe": sharpe,
        "max_dd_pct": max_dd * 100,
        "trades": trade_count,
        "win_rate_pct": win_rate * 100,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": profit_factor,
        "total_costs": trade_count * 2 * slippage_per_side,
        "final_capital": final_capital,
    }


def compute_monthly_returns(equity_curve, df):
    """Compute monthly P&L (absolute $) from the equity curve."""
    equity = pd.Series(equity_curve, index=df["datetime"])
    monthly_eq = equity.resample("MS").last().dropna()
    monthly_pnl = monthly_eq.diff().dropna()
    return monthly_pnl


def compute_yearly_returns(equity_curve, df):
    """Compute yearly P&L (absolute $) from the equity curve."""
    equity = pd.Series(equity_curve, index=df["datetime"])
    yearly_eq = equity.resample("YS").last().dropna()
    # First year: return relative to starting capital
    yearly_pnl = yearly_eq.diff()
    if len(yearly_eq) > 0:
        yearly_pnl.iloc[0] = yearly_eq.iloc[0] - STARTING_CAPITAL
    return yearly_pnl.dropna()


# ─── Main ────────────────────────────────────────────────────────────────────
def main():
    print("=" * 130)
    print("EMA PARAMETER SENSITIVITY ANALYSIS — Hourly EMA(5, X) + Daily EMA(5, X)")
    print("=" * 130)
    print(f"Fast EMA:       {FAST_EMA}")
    print(f"Slow values:    {SLOW_VALUES}")
    print(f"Notional:       ${FIXED_NOTIONAL:,.0f}")
    slippage_per_side = TRADE_COST_FIXED + (SLIPPAGE_BPS * FIXED_NOTIONAL / 10_000)
    print(f"Cost per side:  ${slippage_per_side:,.0f}")
    print(f"IS/OOS cutoff:  {IS_CUTOFF}")
    print()

    print("Loading data...")
    df = load_all_data()
    print(f"  {len(df):,} minute bars")
    print()

    print("Computing signals for all slow values...")
    df, signal_cols = compute_signals(df)
    print("  Done.")
    print()

    cutoff = pd.Timestamp(IS_CUTOFF, tz="UTC")
    df_is = df[df["datetime"] < cutoff].reset_index(drop=True)
    df_oos = df[df["datetime"] >= cutoff].reset_index(drop=True)

    # ══════════════════════════════════════════════════════════════════════
    # PART 1: SENSITIVITY TABLE
    # ══════════════════════════════════════════════════════════════════════
    for mode in ["long_only", "long_short"]:
        print()
        print("=" * 130)
        print(f"SENSITIVITY TABLE — {mode.upper()}")
        print("=" * 130)

        header = (f"{'Slow':>6} │ {'IS Sharpe':>10} {'IS CAGR%':>9} {'IS MaxDD%':>10} {'IS WR%':>7} {'IS PF':>7} {'IS Trades':>10} │ "
                  f"{'OOS Sharpe':>11} {'OOS CAGR%':>10} {'OOS MaxDD%':>11} {'OOS WR%':>8} {'OOS PF':>8} {'OOS Trades':>11}")
        print(header)
        print("─" * len(header))

        for slow in SLOW_VALUES:
            h_col, d_col = signal_cols[slow]

            eq_is, tr_is, tc_is, fc_is = run_backtest(df_is, h_col, d_col, mode)
            s_is = compute_stats(eq_is, tr_is, tc_is, fc_is, df_is)

            eq_oos, tr_oos, tc_oos, fc_oos = run_backtest(df_oos, h_col, d_col, mode)
            s_oos = compute_stats(eq_oos, tr_oos, tc_oos, fc_oos, df_oos)

            print(
                f"{slow:>6} │ "
                f"{s_is['sharpe']:>10.2f} {s_is['cagr_pct']:>9.1f} {s_is['max_dd_pct']:>10.1f} "
                f"{s_is['win_rate_pct']:>7.1f} {s_is['profit_factor']:>7.2f} {s_is['trades']:>10,} │ "
                f"{s_oos['sharpe']:>11.2f} {s_oos['cagr_pct']:>10.1f} {s_oos['max_dd_pct']:>11.1f} "
                f"{s_oos['win_rate_pct']:>8.1f} {s_oos['profit_factor']:>8.2f} {s_oos['trades']:>11,}"
            )

    # ══════════════════════════════════════════════════════════════════════
    # PART 2: MONTHLY RETURN DISTRIBUTIONS (full period, long_only)
    # ══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 130)
    print("MONTHLY RETURN DISTRIBUTION — LONG ONLY (Full Period)")
    print("=" * 130)

    for slow in SLOW_VALUES:
        h_col, d_col = signal_cols[slow]
        eq, trades, tc, fc = run_backtest(df, h_col, d_col, "long_only")
        monthly = compute_monthly_returns(eq, df)

        pos_months = (monthly > 0).sum()
        neg_months = (monthly <= 0).sum()
        total_months = len(monthly)
        pct_positive = pos_months / total_months * 100 if total_months > 0 else 0

        print(f"\n--- Hourly 5/{slow} + Daily 5/{slow} (Long Only) ---")
        print(f"  Total months:      {total_months}")
        print(f"  Positive months:   {pos_months} ({pct_positive:.1f}%)")
        print(f"  Negative months:   {neg_months} ({100-pct_positive:.1f}%)")
        print(f"  Mean monthly P&L:  ${monthly.mean():>12,.0f}")
        print(f"  Median monthly P&L:${monthly.median():>12,.0f}")
        print(f"  Std monthly P&L:   ${monthly.std():>12,.0f}")
        print(f"  Best month:        ${monthly.max():>12,.0f}  ({monthly.idxmax().strftime('%Y-%m')})")
        print(f"  Worst month:       ${monthly.min():>12,.0f}  ({monthly.idxmin().strftime('%Y-%m')})")
        print(f"  Skew:              {monthly.skew():>12.2f}")

        # Percentiles
        p10 = monthly.quantile(0.10)
        p25 = monthly.quantile(0.25)
        p75 = monthly.quantile(0.75)
        p90 = monthly.quantile(0.90)
        print(f"  P10:               ${p10:>12,.0f}")
        print(f"  P25:               ${p25:>12,.0f}")
        print(f"  P75:               ${p75:>12,.0f}")
        print(f"  P90:               ${p90:>12,.0f}")

    # ══════════════════════════════════════════════════════════════════════
    # PART 3: YEARLY BREAKDOWN (full period, long_only)
    # ══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 130)
    print("YEARLY P&L BREAKDOWN — LONG ONLY (Full Period)")
    print("=" * 130)

    # Header with all slow values
    year_header = f"{'Year':<8} │ " + " │ ".join([f"{'5/'+str(s):>12}" for s in SLOW_VALUES])
    print(year_header)
    print("─" * len(year_header))

    # Collect yearly data for all slow values
    yearly_data = {}
    for slow in SLOW_VALUES:
        h_col, d_col = signal_cols[slow]
        eq, trades, tc, fc = run_backtest(df, h_col, d_col, "long_only")
        yearly = compute_yearly_returns(eq, df)
        yearly_data[slow] = yearly

    # Get all years
    all_years = sorted(set().union(*[set(y.index.year) for y in yearly_data.values()]))

    for year in all_years:
        row = f"{year:<8} │ "
        vals = []
        for slow in SLOW_VALUES:
            yr = yearly_data[slow]
            mask = yr.index.year == year
            if mask.any():
                val = yr[mask].iloc[0]
                vals.append(f"${val:>11,.0f}")
            else:
                vals.append(f"{'N/A':>12}")
        row += " │ ".join(vals)
        print(row)

    # Total row
    row = f"{'TOTAL':<8} │ "
    vals = []
    for slow in SLOW_VALUES:
        total = yearly_data[slow].sum()
        vals.append(f"${total:>11,.0f}")
    row += " │ ".join(vals)
    print("─" * len(year_header))
    print(row)

    # ══════════════════════════════════════════════════════════════════════
    # PART 4: MONTHLY HEATMAP (best candidate, long_only)
    # ══════════════════════════════════════════════════════════════════════
    # Show every single month for the top few slow values so user can see consistency
    for slow in [21, 31, 51, 62]:
        print()
        print(f"{'=' * 100}")
        print(f"MONTHLY P&L HEATMAP — Hourly 5/{slow} + Daily 5/{slow} (Long Only)")
        print(f"{'=' * 100}")

        h_col, d_col = signal_cols[slow]
        eq, trades, tc, fc = run_backtest(df, h_col, d_col, "long_only")
        monthly = compute_monthly_returns(eq, df)

        # Pivot by year/month
        monthly_df = monthly.to_frame("pnl")
        monthly_df["year"] = monthly_df.index.year
        monthly_df["month"] = monthly_df.index.month

        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

        hdr = f"{'Year':<8}" + "".join([f"{m:>10}" for m in months]) + f"{'TOTAL':>12}"
        print(hdr)
        print("─" * len(hdr))

        for year in sorted(monthly_df["year"].unique()):
            yr_data = monthly_df[monthly_df["year"] == year]
            row = f"{year:<8}"
            yr_total = 0
            for m in range(1, 13):
                mdata = yr_data[yr_data["month"] == m]
                if len(mdata) > 0:
                    val = mdata["pnl"].iloc[0]
                    yr_total += val
                    # Mark positive/negative
                    if val > 0:
                        row += f"{val:>10,.0f}"
                    else:
                        row += f"({abs(val):>8,.0f})"
                else:
                    row += f"{'':>10}"

            row += f"{yr_total:>12,.0f}"
            print(row)

    # ══════════════════════════════════════════════════════════════════════
    # PART 5: CONSECUTIVE LOSING MONTHS
    # ══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 130)
    print("MAX CONSECUTIVE LOSING MONTHS — LONG ONLY")
    print("=" * 130)

    for slow in SLOW_VALUES:
        h_col, d_col = signal_cols[slow]
        eq, trades, tc, fc = run_backtest(df, h_col, d_col, "long_only")
        monthly = compute_monthly_returns(eq, df)

        # Find max consecutive negative months
        is_neg = (monthly <= 0).astype(int)
        max_consec = 0
        current = 0
        worst_end = None
        for idx, val in is_neg.items():
            if val == 1:
                current += 1
                if current > max_consec:
                    max_consec = current
                    worst_end = idx
            else:
                current = 0

        print(f"  5/{slow}: {max_consec} consecutive losing months (ending {worst_end.strftime('%Y-%m') if worst_end else 'N/A'})")


if __name__ == "__main__":
    main()
