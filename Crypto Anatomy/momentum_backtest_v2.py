"""
Layered Momentum Strategy Backtest v2 — BTC Futures
=====================================================
Improvements over v1:
  - Fixed notional sizing ($1MM per trade, no compounding position size)
  - Realistic slippage: $10 fixed fee + 2bps per side
  - Long/short capability (short on bearish crossover vs flat)
  - Refined volume signal: smoothed volume z-score
  - Hourly 5/62 EMA variant (not just minute 5/62)
  - In-sample (2019-2023) / Out-of-sample (2024-2026) split
  - Multiple sensible timeframe combinations
"""

import pandas as pd
import numpy as np
import glob
import os
from datetime import datetime

# ─── Configuration ───────────────────────────────────────────────────────────
STARTING_CAPITAL = 1_000_000
FIXED_NOTIONAL = 1_000_000   # fixed position size per trade
TRADE_COST_FIXED = 10        # $ per side
SLIPPAGE_BPS = 2             # basis points per side

# In-sample / out-of-sample cutoff
IS_CUTOFF = "2024-01-01"

# Volume z-score parameters
VOL_LOOKBACK = 60            # minutes for rolling mean
VOL_ZSCORE_WINDOW = 120      # minutes for z-score calc
VOL_ZSCORE_THRESH = 0.5      # z-score threshold for "rising"

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Data")


# ─── Data Loading ────────────────────────────────────────────────────────────
def load_all_data():
    files = sorted(glob.glob(os.path.join(DATA_DIR, "BTCUSDT_*_gapless_minute.csv")))
    dfs = [pd.read_csv(f, parse_dates=["datetime"]) for f in files]
    data = pd.concat(dfs, ignore_index=True).sort_values("datetime").reset_index(drop=True)
    data["datetime"] = pd.to_datetime(data["datetime"], utc=True)
    return data


# ─── Resampling helpers ─────────────────────────────────────────────────────
def resample_bars(df, freq):
    bars = df.set_index("datetime").resample(freq).agg({
        "open": "first", "high": "max", "low": "min",
        "close": "last", "volume": "sum",
    }).dropna()
    return bars


# ─── Signal Construction ─────────────────────────────────────────────────────
def ema_cross_signal(series, fast, slow):
    """Return 1 where fast EMA > slow EMA, else 0."""
    ema_f = series.ewm(span=fast, adjust=False).mean()
    ema_s = series.ewm(span=slow, adjust=False).mean()
    return (ema_f > ema_s).astype(int)


def compute_all_signals(df):
    """Compute all EMA crossover signals at multiple timeframes and map to minute bars."""

    # ── Minute-level signals ──
    df["min_5_62"] = ema_cross_signal(df["close"], 5, 62)
    df["min_10_50"] = ema_cross_signal(df["close"], 10, 50)
    df["min_20_100"] = ema_cross_signal(df["close"], 20, 100)

    # ── Volume z-score (refined) ──
    vol_ma = df["volume"].rolling(VOL_LOOKBACK, min_periods=1).mean()
    vol_std = df["volume"].rolling(VOL_ZSCORE_WINDOW, min_periods=1).std()
    df["vol_zscore"] = ((df["volume"] - vol_ma) / vol_std.replace(0, np.nan)).fillna(0)
    df["vol_rising"] = (df["vol_zscore"] > VOL_ZSCORE_THRESH).astype(int)

    # ── Smoothed volume trend (EMA of volume) ──
    vol_ema_fast = df["volume"].ewm(span=10, adjust=False).mean()
    vol_ema_slow = df["volume"].ewm(span=60, adjust=False).mean()
    df["vol_trend_up"] = (vol_ema_fast > vol_ema_slow).astype(int)

    # ── Hourly signals ──
    hourly = resample_bars(df, "1h")
    hourly["hr_5_21"] = ema_cross_signal(hourly["close"], 5, 21)
    hourly["hr_5_62"] = ema_cross_signal(hourly["close"], 5, 62)
    hourly["hr_10_50"] = ema_cross_signal(hourly["close"], 10, 50)

    df = df.set_index("datetime")
    for col in ["hr_5_21", "hr_5_62", "hr_10_50"]:
        df = df.join(hourly[[col]], how="left")
        df[col] = df[col].ffill().fillna(0).astype(int)
    df = df.reset_index()

    # ── Daily signals ──
    daily = resample_bars(df, "1D")
    daily["dy_5_21"] = ema_cross_signal(daily["close"], 5, 21)
    daily["dy_10_50"] = ema_cross_signal(daily["close"], 10, 50)

    df = df.set_index("datetime")
    for col in ["dy_5_21", "dy_10_50"]:
        df = df.join(daily[[col]], how="left")
        df[col] = df[col].ffill().fillna(0).astype(int)
    df = df.reset_index()

    return df


# ─── Strategy Definitions ────────────────────────────────────────────────────
# Each strategy is defined as a dict with:
#   name:      display name
#   long_cols: list of signal columns that must ALL be 1 for a long entry
#   short_cols: list of signal columns — if ALL are 0, go short (if mode='long_short')
#               For most strategies, short is simply the inverse of long.

STRATEGIES = [
    # ── v1 carry-overs (fixed sizing now) ──
    {
        "name": "Min 5/62 + Hourly 5/21",
        "long_cols": ["min_5_62", "hr_5_21"],
    },
    {
        "name": "Min 5/62 + Hourly 5/21 + Daily 5/21",
        "long_cols": ["min_5_62", "hr_5_21", "dy_5_21"],
    },
    # ── User-requested: hourly 5/62 with daily ──
    {
        "name": "Hourly 5/62 only",
        "long_cols": ["hr_5_62"],
    },
    {
        "name": "Hourly 5/62 + Daily 5/21",
        "long_cols": ["hr_5_62", "dy_5_21"],
    },
    {
        "name": "Hourly 5/62 + Daily 10/50",
        "long_cols": ["hr_5_62", "dy_10_50"],
    },
    # ── Other sensible CTA-style combos ──
    {
        "name": "Hourly 5/21 + Daily 5/21",
        "long_cols": ["hr_5_21", "dy_5_21"],
    },
    {
        "name": "Hourly 10/50 + Daily 5/21",
        "long_cols": ["hr_10_50", "dy_5_21"],
    },
    {
        "name": "Min 5/62 + Hourly 5/21 + VolTrend",
        "long_cols": ["min_5_62", "hr_5_21", "vol_trend_up"],
    },
    {
        "name": "Hourly 5/62 + Daily 5/21 + VolTrend",
        "long_cols": ["hr_5_62", "dy_5_21", "vol_trend_up"],
    },
]


# ─── Backtester ──────────────────────────────────────────────────────────────
def run_backtest(df, long_cols, mode="long_only"):
    """
    Fixed-notional backtest.

    mode='long_only':  long when signal=1, flat when signal=0
    mode='long_short': long when signal=1, short when signal=0

    Position sizing: FIXED_NOTIONAL / price = qty (always the same $ exposure).
    P&L accrues to capital; position size does NOT scale with capital.
    Slippage: TRADE_COST_FIXED + SLIPPAGE_BPS * notional / 10000 per side.
    """
    n = len(df)
    close = df["close"].values

    # Composite signal: all long_cols must be 1
    signal = np.ones(n, dtype=int)
    for col in long_cols:
        signal = signal & df[col].values.astype(int)

    if mode == "long_short":
        # signal: 1 = long, -1 = short
        desired_pos = np.where(signal == 1, 1, -1)
    else:
        desired_pos = signal  # 1 or 0

    capital = float(STARTING_CAPITAL)
    current_pos = 0      # 1, 0, or -1
    entry_price = 0.0
    qty = 0.0

    trades = []
    equity = np.zeros(n)
    trade_count = 0

    def slippage_cost(price):
        return TRADE_COST_FIXED + (SLIPPAGE_BPS * FIXED_NOTIONAL / 10_000)

    for i in range(n):
        price = close[i]
        target = desired_pos[i]

        if target != current_pos:
            # Close existing position
            if current_pos != 0:
                pnl = current_pos * qty * (price - entry_price)
                cost = slippage_cost(price)
                capital += pnl - cost
                if trades:
                    trades[-1]["exit_time"] = df["datetime"].iloc[i]
                    trades[-1]["exit_price"] = price
                    trades[-1]["pnl"] = pnl - 2 * slippage_cost(price)  # entry + exit cost

            # Open new position
            if target != 0:
                qty = FIXED_NOTIONAL / price
                entry_price = price
                cost = slippage_cost(price)
                capital -= cost
                trade_count += 1
                trades.append({
                    "entry_time": df["datetime"].iloc[i],
                    "entry_price": price,
                    "direction": "long" if target == 1 else "short",
                    "qty": qty,
                })
            else:
                qty = 0.0
                entry_price = 0.0

            current_pos = target

        # Mark-to-market equity
        if current_pos != 0:
            mtm = current_pos * qty * (price - entry_price)
            equity[i] = capital + mtm
        else:
            equity[i] = capital

    # Close any open position at end
    if current_pos != 0:
        price = close[-1]
        pnl = current_pos * qty * (price - entry_price)
        cost = slippage_cost(price)
        capital += pnl - cost
        if trades:
            trades[-1]["exit_time"] = df["datetime"].iloc[-1]
            trades[-1]["exit_price"] = price
            trades[-1]["pnl"] = pnl - 2 * slippage_cost(price)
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

    # Sortino (downside deviation only)
    downside = daily_ret[daily_ret < 0]
    sortino = (daily_ret.mean() / downside.std() * np.sqrt(365)) if len(downside) > 0 and downside.std() > 0 else 0

    # Max drawdown
    cummax = daily_eq.cummax()
    drawdown = (daily_eq - cummax) / cummax
    max_dd = drawdown.min()

    # Calmar ratio
    calmar = cagr / abs(max_dd) if max_dd != 0 and not np.isnan(cagr) else 0

    # Trade stats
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

        if "exit_time" in tdf.columns and "entry_time" in tdf.columns:
            hold_times = pd.to_datetime(tdf.loc[completed, "exit_time"]) - pd.to_datetime(tdf.loc[completed, "entry_time"])
            avg_hold = hold_times.mean()
        else:
            avg_hold = pd.Timedelta(0)
    else:
        win_rate = avg_win = avg_loss = 0
        profit_factor = 0
        avg_hold = pd.Timedelta(0)
        total_completed = 0

    # Exposure: fraction of time in a position
    in_market = (equity_curve != 0).sum() / len(equity_curve) * 100

    slippage_per_side = TRADE_COST_FIXED + (SLIPPAGE_BPS * FIXED_NOTIONAL / 10_000)
    total_costs = trade_count * 2 * slippage_per_side

    return {
        "total_return_pct": total_ret * 100,
        "cagr_pct": cagr * 100 if not np.isnan(cagr) else float("nan"),
        "sharpe": sharpe,
        "sortino": sortino,
        "max_dd_pct": max_dd * 100,
        "calmar": calmar,
        "trades": trade_count,
        "completed": total_completed,
        "win_rate_pct": win_rate * 100,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": profit_factor,
        "avg_hold": str(avg_hold),
        "total_costs": total_costs,
        "final_capital": final_capital,
    }


# ─── Reporting ───────────────────────────────────────────────────────────────
def print_comparison(results_dict, title):
    print()
    print("=" * 120)
    print(title)
    print("=" * 120)

    header = (f"{'Strategy':<42} {'Mode':<7} {'TotRet%':>9} {'CAGR%':>8} {'Sharpe':>7} "
              f"{'Sortino':>8} {'MaxDD%':>8} {'Calmar':>7} {'Trades':>7} {'WR%':>6} "
              f"{'PF':>6} {'Costs':>10} {'Final Cap':>14}")
    print(header)
    print("-" * len(header))

    for key, s in results_dict.items():
        name, mode = key
        print(
            f"{name:<42} {mode:<7} "
            f"{s['total_return_pct']:>9.1f} "
            f"{s['cagr_pct']:>8.1f} "
            f"{s['sharpe']:>7.2f} "
            f"{s['sortino']:>8.2f} "
            f"{s['max_dd_pct']:>8.1f} "
            f"{s['calmar']:>7.2f} "
            f"{s['trades']:>7,} "
            f"{s['win_rate_pct']:>6.1f} "
            f"{s['profit_factor']:>6.2f} "
            f"{s['total_costs']:>10,.0f} "
            f"{s['final_capital']:>14,.0f}"
        )


def print_detailed(results_dict, title):
    print()
    print("=" * 120)
    print(f"DETAILED: {title}")
    print("=" * 120)

    for key, s in results_dict.items():
        name, mode = key
        print(f"\n--- {name} ({mode}) ---")
        print(f"  Total Return:     {s['total_return_pct']:>10.2f}%")
        print(f"  CAGR:             {s['cagr_pct']:>10.2f}%")
        print(f"  Sharpe Ratio:     {s['sharpe']:>10.2f}")
        print(f"  Sortino Ratio:    {s['sortino']:>10.2f}")
        print(f"  Max Drawdown:     {s['max_dd_pct']:>10.2f}%")
        print(f"  Calmar Ratio:     {s['calmar']:>10.2f}")
        print(f"  Total Trades:     {s['trades']:>10,}")
        print(f"  Win Rate:         {s['win_rate_pct']:>10.2f}%")
        print(f"  Avg Win:        ${s['avg_win']:>12,.2f}")
        print(f"  Avg Loss:       ${s['avg_loss']:>12,.2f}")
        print(f"  Profit Factor:    {s['profit_factor']:>10.2f}")
        print(f"  Avg Hold Time:    {s['avg_hold']}")
        print(f"  Total Costs:    ${s['total_costs']:>12,.0f}")
        print(f"  Final Capital:  ${s['final_capital']:>14,.2f}")


# ─── Main ────────────────────────────────────────────────────────────────────
def main():
    print("=" * 120)
    print("LAYERED MOMENTUM STRATEGY BACKTEST v2 — BTC FUTURES")
    print("=" * 120)
    print(f"Starting Capital:   ${STARTING_CAPITAL:,.0f}")
    print(f"Fixed Notional:     ${FIXED_NOTIONAL:,.0f} per trade")
    print(f"Trade Cost:         ${TRADE_COST_FIXED} fixed + {SLIPPAGE_BPS}bps slippage per side")
    slippage_per_side = TRADE_COST_FIXED + (SLIPPAGE_BPS * FIXED_NOTIONAL / 10_000)
    print(f"  → Total per side: ${slippage_per_side:,.0f}")
    print(f"IS/OOS Cutoff:      {IS_CUTOFF}")
    print()

    print("Loading data...")
    df = load_all_data()
    print(f"  {len(df):,} minute bars: {df['datetime'].iloc[0]} → {df['datetime'].iloc[-1]}")
    print()

    print("Computing signals across all timeframes...")
    df = compute_all_signals(df)
    print("  Done.")
    print()

    # Split into in-sample and out-of-sample
    cutoff = pd.Timestamp(IS_CUTOFF, tz="UTC")
    df_is = df[df["datetime"] < cutoff].reset_index(drop=True)
    df_oos = df[df["datetime"] >= cutoff].reset_index(drop=True)
    print(f"  In-sample:      {len(df_is):>10,} bars  ({df_is['datetime'].iloc[0].date()} → {df_is['datetime'].iloc[-1].date()})")
    print(f"  Out-of-sample:  {len(df_oos):>10,} bars  ({df_oos['datetime'].iloc[0].date()} → {df_oos['datetime'].iloc[-1].date()})")
    print()

    # Run all strategy/mode combinations
    for period_name, period_df in [("IN-SAMPLE (2019-2023)", df_is),
                                    ("OUT-OF-SAMPLE (2024-2026)", df_oos),
                                    ("FULL PERIOD (2019-2026)", df)]:
        results = {}
        for strat in STRATEGIES:
            for mode in ["long_only", "long_short"]:
                print(f"  [{period_name[:3]}] {strat['name']} ({mode})...")
                eq, trades, tc, final = run_backtest(period_df, strat["long_cols"], mode)
                stats = compute_stats(eq, trades, tc, final, period_df)
                results[(strat["name"], mode)] = stats

        print_comparison(results, f"RESULTS: {period_name}")
        print_detailed(results, period_name)

    # ── Summary: best strategies ──
    print()
    print("=" * 120)
    print("NOTES")
    print("=" * 120)
    print("""
  • Fixed notional sizing: every trade is $1MM notional regardless of capital.
    Returns reflect absolute P&L on $1MM starting capital.
  • Slippage model: $10 fixed exchange fee + 2bps (0.02%) of notional per side.
    For $1MM notional, that's $210 per side, $420 round-trip.
  • Long/short mode: goes short when all confirmation signals are bearish,
    instead of going flat. This doubles market exposure.
  • Volume trend: uses EMA(10)/EMA(60) crossover on volume, more stable
    than raw volume vs MA.
  • CRITICAL: Compare in-sample vs out-of-sample performance.
    Strategies that degrade sharply OOS may be overfit.
""")


if __name__ == "__main__":
    main()
