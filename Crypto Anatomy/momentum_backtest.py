"""
Layered Momentum Strategy Backtest — BTC Futures
=================================================
Primary signal:  5/62 EMA crossover on 1-minute bars
Confirmation 1:  Hourly EMA crossover (5/21)
Confirmation 2:  Daily EMA crossover (5/21)
Confirmation 3:  Volume delta (rising volume)

Capital:  $1,000,000
Cost:     $10 per trade each way ($20 round-trip)
Position: Full notional ($1MM / price = qty)
"""

import pandas as pd
import numpy as np
import glob
import os
from datetime import datetime

# ─── Configuration ───────────────────────────────────────────────────────────
STARTING_CAPITAL = 1_000_000
TRADE_COST = 10  # per side

# EMA parameters
MINUTE_FAST = 5
MINUTE_SLOW = 62
HOURLY_FAST = 5
HOURLY_SLOW = 21
DAILY_FAST = 5
DAILY_SLOW = 21

# Volume lookback for delta (minutes)
VOL_LOOKBACK = 20

DATA_DIR = os.path.join(os.path.dirname(__file__), "Data")


# ─── Data Loading ────────────────────────────────────────────────────────────
def load_all_data():
    """Load and concatenate all yearly CSV files."""
    files = sorted(glob.glob(os.path.join(DATA_DIR, "BTCUSDT_*_gapless_minute.csv")))
    dfs = []
    for f in files:
        df = pd.read_csv(f, parse_dates=["datetime"])
        dfs.append(df)
    data = pd.concat(dfs, ignore_index=True)
    data = data.sort_values("datetime").reset_index(drop=True)
    data["datetime"] = pd.to_datetime(data["datetime"], utc=True)
    return data


# ─── Signal Construction ─────────────────────────────────────────────────────
def compute_minute_signals(df):
    """Compute minute-level EMA crossover and volume delta."""
    df["ema_fast"] = df["close"].ewm(span=MINUTE_FAST, adjust=False).mean()
    df["ema_slow"] = df["close"].ewm(span=MINUTE_SLOW, adjust=False).mean()
    df["minute_bull"] = (df["ema_fast"] > df["ema_slow"]).astype(int)

    # Volume delta: current volume vs rolling average
    df["vol_ma"] = df["volume"].rolling(window=VOL_LOOKBACK, min_periods=1).mean()
    df["vol_rising"] = (df["volume"] > df["vol_ma"]).astype(int)

    return df


def compute_hourly_signals(df):
    """Compute hourly EMA crossover and map back to minute bars."""
    hourly = df.set_index("datetime").resample("1h").agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }).dropna()

    hourly["ema_fast_h"] = hourly["close"].ewm(span=HOURLY_FAST, adjust=False).mean()
    hourly["ema_slow_h"] = hourly["close"].ewm(span=HOURLY_SLOW, adjust=False).mean()
    hourly["hourly_bull"] = (hourly["ema_fast_h"] > hourly["ema_slow_h"]).astype(int)

    # Forward-fill hourly signal to minute bars
    hourly_signal = hourly[["hourly_bull"]]
    df = df.set_index("datetime")
    df = df.join(hourly_signal, how="left")
    df["hourly_bull"] = df["hourly_bull"].ffill().fillna(0).astype(int)
    df = df.reset_index()

    return df


def compute_daily_signals(df):
    """Compute daily EMA crossover and map back to minute bars."""
    daily = df.set_index("datetime").resample("1D").agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }).dropna()

    daily["ema_fast_d"] = daily["close"].ewm(span=DAILY_FAST, adjust=False).mean()
    daily["ema_slow_d"] = daily["close"].ewm(span=DAILY_SLOW, adjust=False).mean()
    daily["daily_bull"] = (daily["ema_fast_d"] > daily["ema_slow_d"]).astype(int)

    daily_signal = daily[["daily_bull"]]
    df = df.set_index("datetime")
    df = df.join(daily_signal, how="left")
    df["daily_bull"] = df["daily_bull"].ffill().fillna(0).astype(int)
    df = df.reset_index()

    return df


# ─── Strategy Variants ───────────────────────────────────────────────────────
def get_signal(row, variant):
    """
    Return 1 (long) or 0 (flat) based on the strategy variant.

    Variants:
      'minute_only'       — minute 5/62 EMA cross only
      'minute_hourly'     — minute cross + hourly confirmation
      'minute_daily'      — minute cross + daily confirmation
      'minute_hourly_daily' — minute + hourly + daily
      'full'              — minute + hourly + daily + volume rising
    """
    if variant == "minute_only":
        return row["minute_bull"]
    elif variant == "minute_hourly":
        return 1 if row["minute_bull"] and row["hourly_bull"] else 0
    elif variant == "minute_daily":
        return 1 if row["minute_bull"] and row["daily_bull"] else 0
    elif variant == "minute_hourly_daily":
        return 1 if row["minute_bull"] and row["hourly_bull"] and row["daily_bull"] else 0
    elif variant == "full":
        return 1 if (row["minute_bull"] and row["hourly_bull"]
                     and row["daily_bull"] and row["vol_rising"]) else 0
    return 0


# ─── Backtester ──────────────────────────────────────────────────────────────
def run_backtest(df, variant):
    """
    Vectorised backtest for a given signal variant.

    Position sizing: at each entry, qty = capital / entry_price.
    P&L accrues on a mark-to-market basis while in the position.
    """
    n = len(df)
    close = df["close"].values

    # Pre-compute signals as array for speed
    signals = np.zeros(n, dtype=int)
    if variant == "minute_only":
        signals = df["minute_bull"].values
    elif variant == "minute_hourly":
        signals = (df["minute_bull"].values & df["hourly_bull"].values).astype(int)
    elif variant == "minute_daily":
        signals = (df["minute_bull"].values & df["daily_bull"].values).astype(int)
    elif variant == "minute_hourly_daily":
        signals = (df["minute_bull"].values & df["hourly_bull"].values & df["daily_bull"].values).astype(int)
    elif variant == "full":
        signals = (df["minute_bull"].values & df["hourly_bull"].values
                   & df["daily_bull"].values & df["vol_rising"].values).astype(int)

    # Walk through and track trades
    capital = STARTING_CAPITAL
    position = 0.0  # qty of BTC held
    entry_price = 0.0
    in_position = False

    trades = []
    equity_curve = np.zeros(n)
    trade_count = 0

    for i in range(n):
        price = close[i]

        if not in_position and signals[i] == 1:
            # Enter long
            qty = capital / price
            position = qty
            entry_price = price
            in_position = True
            capital -= TRADE_COST
            trade_count += 1
            trades.append({
                "entry_time": df["datetime"].iloc[i],
                "entry_price": price,
                "qty": qty,
            })

        elif in_position and signals[i] == 0:
            # Exit
            pnl = position * (price - entry_price)
            capital += pnl - TRADE_COST
            if trades:
                trades[-1]["exit_time"] = df["datetime"].iloc[i]
                trades[-1]["exit_price"] = price
                trades[-1]["pnl"] = pnl - 2 * TRADE_COST  # round-trip cost
            position = 0.0
            entry_price = 0.0
            in_position = False

        # Equity = capital + mark-to-market position value
        if in_position:
            equity_curve[i] = capital + position * (price - entry_price)
        else:
            equity_curve[i] = capital

    # Close any open position at end
    if in_position:
        price = close[-1]
        pnl = position * (price - entry_price)
        capital += pnl - TRADE_COST
        if trades:
            trades[-1]["exit_time"] = df["datetime"].iloc[-1]
            trades[-1]["exit_price"] = price
            trades[-1]["pnl"] = pnl - 2 * TRADE_COST
        equity_curve[-1] = capital

    return equity_curve, trades, trade_count, capital


# ─── Analytics ───────────────────────────────────────────────────────────────
def compute_stats(equity_curve, trades, trade_count, final_capital, df):
    """Compute key performance statistics."""
    equity = pd.Series(equity_curve, index=df["datetime"])

    # Daily returns for Sharpe / drawdown
    daily_equity = equity.resample("1D").last().dropna()
    daily_returns = daily_equity.pct_change().dropna()

    total_return = (final_capital - STARTING_CAPITAL) / STARTING_CAPITAL
    years = (df["datetime"].iloc[-1] - df["datetime"].iloc[0]).days / 365.25
    cagr = (final_capital / STARTING_CAPITAL) ** (1 / years) - 1 if years > 0 else 0

    sharpe = (daily_returns.mean() / daily_returns.std() * np.sqrt(365)) if daily_returns.std() > 0 else 0

    # Max drawdown
    cummax = daily_equity.cummax()
    drawdown = (daily_equity - cummax) / cummax
    max_dd = drawdown.min()

    # Win rate
    if trades:
        trade_df = pd.DataFrame(trades)
        wins = (trade_df["pnl"] > 0).sum() if "pnl" in trade_df.columns else 0
        completed = trade_df["pnl"].notna().sum() if "pnl" in trade_df.columns else 0
        win_rate = wins / completed if completed > 0 else 0
        avg_win = trade_df.loc[trade_df["pnl"] > 0, "pnl"].mean() if wins > 0 else 0
        avg_loss = trade_df.loc[trade_df["pnl"] <= 0, "pnl"].mean() if (completed - wins) > 0 else 0

        # Average hold time
        if "exit_time" in trade_df.columns and "entry_time" in trade_df.columns:
            hold_times = pd.to_datetime(trade_df["exit_time"]) - pd.to_datetime(trade_df["entry_time"])
            avg_hold = hold_times.mean()
        else:
            avg_hold = pd.Timedelta(0)
    else:
        win_rate = 0
        avg_win = 0
        avg_loss = 0
        avg_hold = pd.Timedelta(0)
        completed = 0

    total_costs = trade_count * 2 * TRADE_COST  # round-trip

    return {
        "total_return_pct": total_return * 100,
        "cagr_pct": cagr * 100,
        "sharpe_ratio": sharpe,
        "max_drawdown_pct": max_dd * 100,
        "total_trades": trade_count,
        "completed_trades": completed,
        "win_rate_pct": win_rate * 100,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "avg_hold_time": str(avg_hold),
        "total_trading_costs": total_costs,
        "final_capital": final_capital,
    }


# ─── Main ────────────────────────────────────────────────────────────────────
def main():
    print("=" * 80)
    print("LAYERED MOMENTUM STRATEGY BACKTEST — BTC FUTURES")
    print("=" * 80)
    print(f"Starting Capital: ${STARTING_CAPITAL:,.0f}")
    print(f"Trade Cost:       ${TRADE_COST} per side")
    print(f"Minute EMA:       {MINUTE_FAST}/{MINUTE_SLOW}")
    print(f"Hourly EMA:       {HOURLY_FAST}/{HOURLY_SLOW}")
    print(f"Daily EMA:        {DAILY_FAST}/{DAILY_SLOW}")
    print(f"Volume Lookback:  {VOL_LOOKBACK} minutes")
    print()

    print("Loading data...")
    df = load_all_data()
    print(f"  Loaded {len(df):,} minute bars")
    print(f"  Date range: {df['datetime'].iloc[0]} → {df['datetime'].iloc[-1]}")
    print()

    print("Computing signals...")
    df = compute_minute_signals(df)
    df = compute_hourly_signals(df)
    df = compute_daily_signals(df)
    print("  Signals computed.")
    print()

    variants = [
        ("minute_only", "Minute 5/62 EMA Only"),
        ("minute_hourly", "Minute + Hourly Confirmation"),
        ("minute_daily", "Minute + Daily Confirmation"),
        ("minute_hourly_daily", "Minute + Hourly + Daily"),
        ("full", "Full (Minute + Hourly + Daily + Volume)"),
    ]

    all_results = {}

    for variant_key, variant_name in variants:
        print(f"Running backtest: {variant_name}...")
        equity_curve, trades, trade_count, final_capital = run_backtest(df, variant_key)
        stats = compute_stats(equity_curve, trades, trade_count, final_capital, df)
        all_results[variant_key] = stats

    # ─── Print Results ────────────────────────────────────────────────────
    print()
    print("=" * 80)
    print("RESULTS COMPARISON")
    print("=" * 80)

    header = f"{'Variant':<35} {'Total Ret%':>10} {'CAGR%':>8} {'Sharpe':>8} {'MaxDD%':>9} {'Trades':>8} {'WinRate%':>9} {'Avg Win':>12} {'Avg Loss':>12} {'Costs':>10} {'Final Cap':>14}"
    print(header)
    print("-" * len(header))

    for variant_key, variant_name in variants:
        s = all_results[variant_key]
        print(
            f"{variant_name:<35} "
            f"{s['total_return_pct']:>10.1f} "
            f"{s['cagr_pct']:>8.1f} "
            f"{s['sharpe_ratio']:>8.2f} "
            f"{s['max_drawdown_pct']:>9.1f} "
            f"{s['total_trades']:>8,} "
            f"{s['win_rate_pct']:>9.1f} "
            f"{s['avg_win']:>12,.0f} "
            f"{s['avg_loss']:>12,.0f} "
            f"{s['total_trading_costs']:>10,.0f} "
            f"{s['final_capital']:>14,.0f}"
        )

    print()
    print("=" * 80)
    print("DETAILED STATS PER VARIANT")
    print("=" * 80)

    for variant_key, variant_name in variants:
        s = all_results[variant_key]
        print(f"\n--- {variant_name} ---")
        print(f"  Total Return:     {s['total_return_pct']:>10.2f}%")
        print(f"  CAGR:             {s['cagr_pct']:>10.2f}%")
        print(f"  Sharpe Ratio:     {s['sharpe_ratio']:>10.2f}")
        print(f"  Max Drawdown:     {s['max_drawdown_pct']:>10.2f}%")
        print(f"  Total Trades:     {s['total_trades']:>10,}")
        print(f"  Completed Trades: {s['completed_trades']:>10,}")
        print(f"  Win Rate:         {s['win_rate_pct']:>10.2f}%")
        print(f"  Avg Win:        ${s['avg_win']:>12,.2f}")
        print(f"  Avg Loss:       ${s['avg_loss']:>12,.2f}")
        print(f"  Avg Hold Time:    {s['avg_hold_time']}")
        print(f"  Total Costs:    ${s['total_trading_costs']:>12,.0f}")
        print(f"  Final Capital:  ${s['final_capital']:>14,.2f}")


if __name__ == "__main__":
    main()
