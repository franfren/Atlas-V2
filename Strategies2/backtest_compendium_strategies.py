#!/usr/bin/env python3
"""
Systematic Alpha Research Compendium — BTC Backtests
Tests all strategies from the compendium that can be run with available data.
Generates a consolidated Word document with results.

Data available:
- BTC futures minute data 2019-2026
- BTC DVOL hourly 2021-2026
- BTC funding rates (Binance) 2020-2026
- BTC options (Velo) daily
"""
import glob, os, warnings
from datetime import timedelta, datetime
from math import sqrt

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

warnings.filterwarnings("ignore")
BASE = "/Users/zizouturrell/sys-strategies"
CHART_DIR = os.path.join(BASE, "charts_compendium")
os.makedirs(CHART_DIR, exist_ok=True)

COST_RT = 0.0010  # 10bps round trip

# ══════════════════════════════════════════════════════════════════════════════
# DATA LOADING (shared across all strategies)
# ══════════════════════════════════════════════════════════════════════════════
print("=" * 70)
print("LOADING DATA")
print("=" * 70)

# BTC minute data
print("Loading BTC minute data...")
btc_files = sorted(glob.glob(os.path.join(BASE, "Data/BTC Futures/*_gapless_minute.csv")))
btc = pd.concat([pd.read_csv(f, parse_dates=["datetime"], index_col="datetime") for f in btc_files])
btc.index = pd.to_datetime(btc.index, utc=True)
btc = btc[~btc.index.duplicated(keep="first")].sort_index()
print(f"  {btc.index[0]} → {btc.index[-1]} ({len(btc):,} rows)")

# BTC daily
btc_daily = btc["close"].resample("D").last().dropna()
btc_daily_ohlc = btc.resample("D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
btc_daily.index = btc_daily.index.tz_localize(None)
btc_daily_ohlc.index = btc_daily_ohlc.index.tz_localize(None)

# BTC ET for session analysis
btc_et = btc.copy()
btc_et.index = btc_et.index.tz_convert("US/Eastern")

# Funding rates
print("Loading funding rates...")
fr = pd.read_csv(os.path.join(BASE, "btc_funding_rate_binance.csv"), parse_dates=["datetime_utc"], index_col="datetime_utc")
fr.index = pd.to_datetime(fr.index, utc=True)
fr = fr[~fr.index.duplicated(keep="first")]
fr_daily = fr["funding_rate"].resample("D").sum()
fr_daily.index = fr_daily.index.tz_localize(None)
print(f"  Funding: {fr.index[0]} → {fr.index[-1]}")

# DVOL
print("Loading DVOL...")
dvol = pd.read_csv(os.path.join(BASE, "btc_dvol_hourly.csv"), parse_dates=["datetime_utc"], index_col="datetime_utc")
dvol.index = pd.to_datetime(dvol.index, utc=True)
dvol = dvol[~dvol.index.duplicated(keep="first")]
dvol_daily = dvol["close"].resample("D").last().dropna()
dvol_daily.index = dvol_daily.index.tz_localize(None)
print(f"  DVOL: {dvol.index[0]} → {dvol.index[-1]}")

print("Data loaded.\n")

# ══════════════════════════════════════════════════════════════════════════════
# SHARED UTILITIES
# ══════════════════════════════════════════════════════════════════════════════
def compute_metrics(returns_series, name=""):
    """Compute standard metrics from a series of trade returns."""
    if len(returns_series) == 0:
        return {"name": name, "trades": 0}

    rets = returns_series
    eq = (1 + rets).cumprod()

    dates = rets.index if hasattr(rets.index, 'year') else pd.date_range("2019-01-01", periods=len(rets), freq="D")
    years = (dates[-1] - dates[0]).days / 365.25 if len(dates) > 1 else 1

    total_ret = eq.iloc[-1] - 1
    cagr = (1 + total_ret) ** (1 / max(years, 0.1)) - 1

    # Monthly Sharpe
    if hasattr(rets.index, 'to_period'):
        monthly_idx = rets.index.to_period("M")
    else:
        monthly_idx = pd.period_range("2019-01", periods=len(rets), freq="M")[:len(rets)]

    rets_with_month = rets.copy()
    rets_with_month.index = range(len(rets))

    # Simple approach: group by approximate months
    n_months = max(1, int(years * 12))
    chunk_size = max(1, len(rets) // n_months)
    monthly_rets = []
    for i in range(0, len(rets), chunk_size):
        monthly_rets.append(rets.iloc[i:i+chunk_size].sum())
    monthly = pd.Series(monthly_rets)
    sharpe = monthly.mean() / monthly.std() * sqrt(12) if monthly.std() > 0 and len(monthly) > 2 else 0

    # Drawdown
    eq_dd = eq / eq.cummax() - 1
    max_dd = eq_dd.min()

    wr = (rets > 0).mean()
    avg_ret = rets.mean()
    avg_win = rets[rets > 0].mean() if (rets > 0).any() else 0
    avg_loss = rets[rets < 0].mean() if (rets < 0).any() else 0
    t_stat = avg_ret / (rets.std() / sqrt(len(rets))) if rets.std() > 0 else 0

    return {
        "name": name, "trades": len(rets), "tpy": len(rets) / max(years, 0.1),
        "cagr": cagr, "sharpe": sharpe, "max_dd": max_dd,
        "wr": wr, "avg_ret": avg_ret, "avg_win": avg_win, "avg_loss": avg_loss,
        "t_stat": t_stat, "years": years, "eq": eq,
    }

def fmt_metrics(m):
    if m["trades"] == 0:
        return f"  {m['name']:50s}  NO TRADES"
    return (f"  {m['name']:50s}  {m['trades']:>5d} ({m['tpy']:.0f}/yr)  "
            f"Sharpe {m['sharpe']:>+6.2f}  CAGR {m['cagr']*100:>+6.1f}%  "
            f"MaxDD {m['max_dd']*100:>+6.1f}%  WR {m['wr']*100:>3.0f}%  "
            f"t={m['t_stat']:>+5.2f}")

all_strategy_results = {}

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 3: TIME SERIES MOMENTUM (Moskowitz et al., 2012)
# ══════════════════════════════════════════════════════════════════════════════
print("=" * 70)
print("STRATEGY 3: TIME SERIES MOMENTUM")
print("=" * 70)

log_ret = np.log(btc_daily / btc_daily.shift(1)).dropna()
rv_60d = log_ret.rolling(60).std() * sqrt(365)  # for vol targeting

tsmom_results = []
for lookback_days in [21, 63, 126, 252]:  # 1M, 3M, 6M, 12M
    label_map = {21: "1M", 63: "3M", 126: "6M", 252: "12M"}
    lb_label = label_map[lookback_days]

    # Signal: past N-day return
    past_ret = btc_daily.pct_change(lookback_days)

    # Vol targeting: scale position to 20% target vol
    target_vol = 0.20
    vol_scale = target_vol / (rv_60d * sqrt(365))
    vol_scale = vol_scale.clip(0.1, 2.0)  # cap leverage

    # Daily returns of the strategy
    daily_ret = log_ret.shift(0)  # next day return
    signal = np.sign(past_ret.shift(1))  # signal from yesterday

    # Strategy return (with vol scaling)
    strat_ret = signal * daily_ret * vol_scale.shift(1)
    strat_ret = strat_ret.dropna()

    # Count trades (signal flips)
    trades = (signal.diff() != 0).sum()
    trade_cost = trades * COST_RT / len(strat_ret) if len(strat_ret) > 0 else 0
    strat_ret_net = strat_ret - trade_cost

    m = compute_metrics(strat_ret_net, f"TSMOM {lb_label} (vol-targeted)")
    tsmom_results.append(m)
    print(fmt_metrics(m))

    # Also without vol targeting
    strat_ret_raw = signal * daily_ret
    strat_ret_raw_net = strat_ret_raw.dropna() - trade_cost
    m_raw = compute_metrics(strat_ret_raw_net, f"TSMOM {lb_label} (raw)")
    tsmom_results.append(m_raw)
    print(fmt_metrics(m_raw))

# Blended signal (equal weight 1M+3M+12M)
sig_blend = (np.sign(btc_daily.pct_change(21).shift(1)) +
             np.sign(btc_daily.pct_change(63).shift(1)) +
             np.sign(btc_daily.pct_change(252).shift(1))) / 3
strat_blend = sig_blend * log_ret
trades_blend = (sig_blend.diff().abs() > 0.1).sum()
trade_cost_blend = trades_blend * COST_RT / len(strat_blend.dropna())
strat_blend_net = strat_blend.dropna() - trade_cost_blend
m_blend = compute_metrics(strat_blend_net, "TSMOM Blend (1M+3M+12M)")
tsmom_results.append(m_blend)
print(fmt_metrics(m_blend))

# Long-only TSMOM (only go long when momentum positive, flat otherwise)
for lb in [21, 63, 252]:
    lb_label = {21: "1M", 63: "3M", 252: "12M"}[lb]
    sig_long = (btc_daily.pct_change(lb).shift(1) > 0).astype(float)
    strat_lo = sig_long * log_ret
    trades_lo = (sig_long.diff() != 0).sum()
    tc_lo = trades_lo * COST_RT / len(strat_lo.dropna())
    strat_lo_net = strat_lo.dropna() - tc_lo
    m_lo = compute_metrics(strat_lo_net, f"TSMOM {lb_label} Long-Only")
    tsmom_results.append(m_lo)
    print(fmt_metrics(m_lo))

all_strategy_results["tsmom"] = tsmom_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 4: SHORT-TERM REVERSAL (Jegadeesh/Lehmann)
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 4: SHORT-TERM REVERSAL")
print("=" * 70)

reversal_results = []
for lookback in [1, 3, 5, 7, 14]:  # days
    for hold in [1, 3, 5]:
        # Signal: past N-day return
        past = btc_daily.pct_change(lookback).shift(1)
        # Contrarian: go long after drops, short after rises
        signal = -np.sign(past)

        # Forward return over hold period
        fwd = btc_daily.pct_change(hold).shift(-hold)

        trade_ret = (signal * fwd - COST_RT).dropna()

        m = compute_metrics(trade_ret, f"Reversal L{lookback}d H{hold}d")
        reversal_results.append(m)

# Print best/worst
reversal_results.sort(key=lambda x: x["sharpe"], reverse=True)
print("Top 5:")
for m in reversal_results[:5]:
    print(fmt_metrics(m))
print("Bottom 5:")
for m in reversal_results[-5:]:
    print(fmt_metrics(m))

all_strategy_results["reversal"] = reversal_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 9: NIGHT & DAY / SESSION RETURNS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 9: SESSION RETURNS (Night & Day)")
print("=" * 70)

session_results = []

def get_session_price(hour, minute=0):
    """Get BTC price at specific ET hour each day."""
    prices = []
    for date in pd.date_range(btc_et.index[0].date(), btc_et.index[-1].date(), freq="D", tz="US/Eastern"):
        target = date.replace(hour=hour, minute=minute)
        idx = btc_et.index.asof(target)
        if pd.isna(idx) or abs((idx - target).total_seconds()) > 300:
            prices.append({"date": date.date(), "price": np.nan})
        else:
            prices.append({"date": date.date(), "price": btc_et.loc[idx, "close"]})
    return pd.DataFrame(prices).set_index("date")["price"]

# Key session boundaries (ET)
p_midnight = get_session_price(0)    # Midnight ET
p_8am = get_session_price(8)         # Pre-US
p_930am = get_session_price(9, 30)   # US equity open
p_4pm = get_session_price(16)        # US equity close
p_6pm = get_session_price(18)        # Evening

# Session returns
sessions = {
    "Asia (midnight-8am ET)": (p_midnight, p_8am),
    "US Open (8am-4pm ET)": (p_8am, p_4pm),
    "US Close (4pm-midnight ET)": (p_4pm, p_midnight.shift(-1)),
    "Overnight (6pm-8am ET)": (p_6pm, p_8am.shift(-1)),
    "US Day (9:30am-4pm ET)": (p_930am, p_4pm),
    "Pre-Market (8am-9:30am ET)": (p_8am, p_930am),
}

print("\nSession Return Analysis:")
print(f"  {'Session':40s}  {'Avg Ret':>8s}  {'Cum Ret':>8s}  {'Hit':>5s}  {'N':>5s}")
for name, (start_p, end_p) in sessions.items():
    common = start_p.dropna().index.intersection(end_p.dropna().index)
    ret = (end_p.loc[common] / start_p.loc[common] - 1).dropna()
    ret = ret[ret.abs() < 0.5]  # filter outliers
    if len(ret) > 100:
        cum = (1 + ret).prod() - 1
        print(f"  {name:40s}  {ret.mean()*100:>+7.3f}%  {cum*100:>+7.1f}%  {(ret>0).mean()*100:>4.0f}%  {len(ret):>5d}")

        # Strategy: buy this session every day
        strat_ret = ret - COST_RT
        m = compute_metrics(strat_ret, f"Buy {name}")
        session_results.append(m)

# Also test: buy overnight (6pm-8am), sell during US session
overnight_ret = (p_8am.shift(-1) / p_6pm - 1).dropna()
overnight_ret = overnight_ret[overnight_ret.abs() < 0.5]
us_ret = (p_4pm / p_930am - 1).dropna()
us_ret = us_ret[us_ret.abs() < 0.5]

# Long overnight, short US day
common_os = overnight_ret.index.intersection(us_ret.index)
long_short = (overnight_ret.loc[common_os] - us_ret.loc[common_os] - 2*COST_RT).dropna()
m_ls = compute_metrics(long_short, "Long Overnight / Short US Day")
session_results.append(m_ls)

print("\nStrategy Results:")
for m in session_results:
    print(fmt_metrics(m))

all_strategy_results["sessions"] = session_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 12: CONTRARIAN OVERREACTION
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 12: CONTRARIAN OVERREACTION")
print("=" * 70)

daily_ret = btc_daily.pct_change()
ret_ma20 = daily_ret.rolling(20).mean()
ret_std20 = daily_ret.rolling(20).std()
ret_z = (daily_ret - ret_ma20) / ret_std20

overreact_results = []
for z_thresh in [1.0, 1.5, 2.0, 2.5]:
    for hold in [1, 3, 5]:
        # After big DOWN days (z < -threshold): go long (fade the drop)
        big_down = ret_z.shift(1) < -z_thresh
        fwd = btc_daily.pct_change(hold).shift(-hold)

        down_trades = (fwd[big_down] - COST_RT).dropna()
        m_down = compute_metrics(down_trades, f"Fade Down z<-{z_thresh} H{hold}d")
        overreact_results.append(m_down)

        # After big UP days (z > threshold): go short (fade the rise)
        big_up = ret_z.shift(1) > z_thresh
        up_trades = (-fwd[big_up] - COST_RT).dropna()
        m_up = compute_metrics(up_trades, f"Fade Up z>{z_thresh} H{hold}d")
        overreact_results.append(m_up)

overreact_results.sort(key=lambda x: x["sharpe"], reverse=True)
print("Top 5:")
for m in overreact_results[:5]:
    print(fmt_metrics(m))
print("Bottom 5:")
for m in overreact_results[-5:]:
    print(fmt_metrics(m))

all_strategy_results["overreaction"] = overreact_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 17/28: FUNDING RATE CARRY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 17/28: FUNDING RATE CARRY & SIGNALS")
print("=" * 70)

fr_results = []

# Rolling z-score of daily funding
fr_ma14 = fr_daily.rolling(14).mean()
fr_std14 = fr_daily.rolling(14).std()
fr_z14 = (fr_daily - fr_ma14) / fr_std14

# Align with daily returns
common_fr = fr_daily.index.intersection(btc_daily.index)
btc_ret_fr = btc_daily.pct_change().loc[common_fr]

for z_thresh in [0, 0.5, 1.0, 1.5]:
    for hold in [1, 3, 5]:
        # When funding is very negative (shorts paying longs) → long
        neg_fr = fr_z14.shift(1).loc[common_fr] < -z_thresh
        fwd = btc_daily.pct_change(hold).shift(-hold).loc[common_fr]

        long_trades = (fwd[neg_fr] - COST_RT).dropna()
        m_long = compute_metrics(long_trades, f"Long on FR z<-{z_thresh} H{hold}d")
        fr_results.append(m_long)

        # When funding is very positive (longs paying shorts) → short
        pos_fr = fr_z14.shift(1).loc[common_fr] > z_thresh
        short_trades = (-fwd[pos_fr] - COST_RT).dropna()
        m_short = compute_metrics(short_trades, f"Short on FR z>{z_thresh} H{hold}d")
        fr_results.append(m_short)

# Also: pure carry (collect funding when positive, pay when negative)
# Long perp when FR negative (receive funding), short when positive
fr_carry_signal = -np.sign(fr_daily.shift(1)).loc[common_fr]
carry_ret = (fr_carry_signal * btc_ret_fr - COST_RT * (fr_carry_signal.diff().abs() > 0).astype(float)).dropna()
m_carry = compute_metrics(carry_ret, "Pure FR Carry (daily flip)")
fr_results.append(m_carry)

fr_results.sort(key=lambda x: x["sharpe"], reverse=True)
print("Top 5:")
for m in fr_results[:5]:
    print(fmt_metrics(m))
print("Bottom 5:")
for m in fr_results[-5:]:
    print(fmt_metrics(m))

all_strategy_results["funding"] = fr_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 21: CALENDAR EFFECTS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 21: CALENDAR EFFECTS")
print("=" * 70)

cal_results = []
daily_ret_cal = btc_daily.pct_change().dropna()

# Day of week
print("\nDay-of-Week Returns:")
print(f"  {'Day':>5s}  {'Avg':>8s}  {'Hit':>5s}  {'N':>5s}")
dow_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
for dow in range(7):
    mask = daily_ret_cal.index.dayofweek == dow
    rets = daily_ret_cal[mask]
    print(f"  {dow_names[dow]:>5s}  {rets.mean()*100:>+7.3f}%  {(rets>0).mean()*100:>4.0f}%  {len(rets):>5d}")

# Strategy: long on best day, short on worst day
dow_means = {dow: daily_ret_cal[daily_ret_cal.index.dayofweek == dow].mean() for dow in range(7)}
best_dow = max(dow_means, key=dow_means.get)
worst_dow = min(dow_means, key=dow_means.get)
print(f"  Best: {dow_names[best_dow]}, Worst: {dow_names[worst_dow]}")

strat_dow = daily_ret_cal.copy() * 0
strat_dow[daily_ret_cal.index.dayofweek == best_dow] = daily_ret_cal[daily_ret_cal.index.dayofweek == best_dow] - COST_RT
strat_dow[daily_ret_cal.index.dayofweek == worst_dow] = -daily_ret_cal[daily_ret_cal.index.dayofweek == worst_dow] - COST_RT
strat_dow = strat_dow[strat_dow != 0]
m_dow = compute_metrics(strat_dow, f"Long {dow_names[best_dow]} / Short {dow_names[worst_dow]}")
cal_results.append(m_dow)
print(fmt_metrics(m_dow))

# Month of year
print("\nMonth-of-Year Returns:")
print(f"  {'Month':>5s}  {'Avg':>8s}  {'Hit':>5s}  {'N':>5s}")
month_names = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
monthly_ret = btc_daily.resample("M").last().pct_change().dropna()
for mo in range(1, 13):
    mask = monthly_ret.index.month == mo
    rets = monthly_ret[mask]
    if len(rets) > 0:
        print(f"  {month_names[mo-1]:>5s}  {rets.mean()*100:>+7.1f}%  {(rets>0).mean()*100:>4.0f}%  {len(rets):>5d}")

# Turn of month effect (last 3 days + first 3 days of month)
daily_ret_cal_copy = daily_ret_cal.copy()
daily_ret_cal_copy.index = pd.to_datetime(daily_ret_cal_copy.index)
tom_mask = (daily_ret_cal_copy.index.day <= 3) | (daily_ret_cal_copy.index.day >= 28)
tom_rets = daily_ret_cal_copy[tom_mask]
non_tom_rets = daily_ret_cal_copy[~tom_mask]
print(f"\n  Turn-of-month (day 28-31, 1-3): avg {tom_rets.mean()*100:+.3f}%, hit {(tom_rets>0).mean()*100:.0f}%, N={len(tom_rets)}")
print(f"  Mid-month (day 4-27):            avg {non_tom_rets.mean()*100:+.3f}%, hit {(non_tom_rets>0).mean()*100:.0f}%, N={len(non_tom_rets)}")

strat_tom = daily_ret_cal_copy.copy() * 0
strat_tom[tom_mask] = daily_ret_cal_copy[tom_mask] - COST_RT
strat_tom = strat_tom[strat_tom != 0]
m_tom = compute_metrics(strat_tom, "Turn-of-Month Long")
cal_results.append(m_tom)
print(fmt_metrics(m_tom))

all_strategy_results["calendar"] = cal_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 25: 52-WEEK HIGH MOMENTUM
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 25: 52-WEEK HIGH MOMENTUM")
print("=" * 70)

high52 = btc_daily.rolling(252).max()
proximity = btc_daily / high52  # 1.0 = at the high, 0.5 = 50% below

high52_results = []
for prox_thresh in [0.90, 0.95, 0.98]:
    for hold in [5, 10, 21]:
        # Long when near 52-week high (momentum)
        near_high = (proximity.shift(1) > prox_thresh)
        fwd = btc_daily.pct_change(hold).shift(-hold)

        trades = (fwd[near_high] - COST_RT).dropna()
        m = compute_metrics(trades, f"Near High >{prox_thresh:.0%} H{hold}d")
        high52_results.append(m)

        # Long when far from 52-week high (value/contrarian)
        far_from_high = (proximity.shift(1) < (1 - (1 - prox_thresh) * 3))  # e.g., <0.70
        trades_far = (fwd[far_from_high] - COST_RT).dropna()
        m_far = compute_metrics(trades_far, f"Far from High <{1-(1-prox_thresh)*3:.0%} H{hold}d")
        high52_results.append(m_far)

high52_results.sort(key=lambda x: x["sharpe"], reverse=True)
print("Top 5:")
for m in high52_results[:5]:
    print(fmt_metrics(m))

all_strategy_results["high52"] = high52_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 38: BTC SEASONALITY / HALVING CYCLE
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 38: BTC HALVING CYCLE SEASONALITY")
print("=" * 70)

# BTC halvings
halvings = [
    pd.Timestamp("2012-11-28"),
    pd.Timestamp("2016-07-09"),
    pd.Timestamp("2020-05-11"),
    pd.Timestamp("2024-04-19"),
]

# Days since last halving
def days_since_halving(date):
    for h in reversed(halvings):
        if date >= h:
            return (date - h).days
    return None

btc_daily_dt = btc_daily.copy()
btc_daily_dt.index = pd.to_datetime(btc_daily_dt.index)
halving_days = btc_daily_dt.index.map(lambda d: days_since_halving(d))
btc_daily_dt_copy = btc_daily_dt.copy()

print("\nReturns by halving cycle phase:")
daily_ret_h = btc_daily_dt.pct_change()
phases = {
    "0-90 days post-halving": (0, 90),
    "90-180 days": (90, 180),
    "180-365 days": (180, 365),
    "365-548 days (yr 2)": (365, 548),
    "548-730 days": (548, 730),
    "730-1095 days (yr 2-3)": (730, 1095),
    "1095-1460 days (yr 3-4)": (1095, 1460),
}

halving_results = []
print(f"  {'Phase':40s}  {'Avg Daily':>10s}  {'Hit':>5s}  {'N':>5s}  {'Ann Ret':>8s}")
for phase_name, (d_start, d_end) in phases.items():
    mask = pd.Series(halving_days, index=btc_daily_dt.index)
    phase_mask = (mask >= d_start) & (mask < d_end)
    rets = daily_ret_h[phase_mask].dropna()
    if len(rets) > 10:
        ann = (1 + rets.mean()) ** 365 - 1
        print(f"  {phase_name:40s}  {rets.mean()*100:>+9.3f}%  {(rets>0).mean()*100:>4.0f}%  {len(rets):>5d}  {ann*100:>+7.1f}%")

# Strategy: long in first 365 days post-halving, flat rest
halving_mask = pd.Series(halving_days, index=btc_daily_dt.index)
bull_phase = (halving_mask >= 0) & (halving_mask < 365)
strat_halving = daily_ret_h.copy() * 0
strat_halving[bull_phase] = daily_ret_h[bull_phase]
strat_halving = strat_halving[strat_halving != 0] - COST_RT * 0  # no daily cost, just buy and hold
m_halving = compute_metrics(strat_halving.dropna(), "Long 0-365d post-halving")
halving_results.append(m_halving)
print(f"\n{fmt_metrics(m_halving)}")

# Long 180-548d (typically strongest momentum phase)
strong_phase = (halving_mask >= 180) & (halving_mask < 548)
strat_strong = daily_ret_h.copy() * 0
strat_strong[strong_phase] = daily_ret_h[strong_phase]
strat_strong = strat_strong[strat_strong != 0]
m_strong = compute_metrics(strat_strong.dropna(), "Long 180-548d post-halving")
halving_results.append(m_strong)
print(fmt_metrics(m_strong))

all_strategy_results["halving"] = halving_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 22: OPTIONS EXPIRY EFFECTS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 22: OPTIONS EXPIRY EFFECTS")
print("=" * 70)

# Deribit BTC options expire on last Friday of each month (monthly) and quarterly
# Test: returns around expiry dates
expiry_results = []

# Generate Deribit monthly expiry dates (last Friday of each month)
def last_friday(year, month):
    import calendar
    cal = calendar.Calendar()
    fridays = [d for d in cal.itermonthdates(year, month)
               if d.month == month and d.weekday() == 4]
    return pd.Timestamp(fridays[-1]) if fridays else None

expiry_dates = []
for yr in range(2019, 2027):
    for mo in range(1, 13):
        lf = last_friday(yr, mo)
        if lf and lf >= btc_daily.index[0] and lf <= btc_daily.index[-1]:
            expiry_dates.append(lf)

print(f"  Expiry dates found: {len(expiry_dates)}")

# Returns in days before/after expiry
for window_label, days_before, days_after in [
    ("Day before expiry", -1, 0),
    ("Expiry day", 0, 1),
    ("Day after expiry", 1, 2),
    ("2d before → expiry", -2, 0),
    ("Expiry → 2d after", 0, 2),
]:
    rets = []
    for exp in expiry_dates:
        start = exp + timedelta(days=days_before)
        end = exp + timedelta(days=days_after)
        if start in btc_daily.index and end in btc_daily.index:
            r = btc_daily.loc[end] / btc_daily.loc[start] - 1
            rets.append(r)
        else:
            # Find nearest
            start_idx = btc_daily.index.asof(start)
            end_idx = btc_daily.index.asof(end)
            if not pd.isna(start_idx) and not pd.isna(end_idx) and start_idx != end_idx:
                r = btc_daily.loc[end_idx] / btc_daily.loc[start_idx] - 1
                rets.append(r)

    if len(rets) > 10:
        rets_s = pd.Series(rets)
        print(f"  {window_label:25s}: avg {rets_s.mean()*100:+.3f}%, hit {(rets_s>0).mean()*100:.0f}%, N={len(rets_s)}")

        strat = rets_s - COST_RT
        m = compute_metrics(strat, f"Expiry: {window_label}")
        expiry_results.append(m)

all_strategy_results["expiry"] = expiry_results

# ══════════════════════════════════════════════════════════════════════════════
# STRATEGY 6: PUT-CALL PARITY / SKEW SIGNAL
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("STRATEGY 6/7: OPTIONS SKEW / VOLUME SIGNAL")
print("=" * 70)

# We have btc_options_velo.csv — check what's in it
try:
    opts = pd.read_csv(os.path.join(BASE, "btc_options_velo.csv"))
    print(f"  Options data: {len(opts)} rows")
    print(f"  Columns: {list(opts.columns)}")
    if "put_volume" in opts.columns and "call_volume" in opts.columns:
        opts["date"] = pd.to_datetime(opts.iloc[:, 0])
        opts.set_index("date", inplace=True)
        opts["pcr"] = opts["put_volume"] / opts["call_volume"]
        pcr_ma20 = opts["pcr"].rolling(20).mean()
        pcr_std20 = opts["pcr"].rolling(20).std()
        pcr_z = (opts["pcr"] - pcr_ma20) / pcr_std20

        # High put/call ratio (fear) → contrarian long
        # Low put/call ratio (complacency) → contrarian short
        common_pcr = pcr_z.dropna().index.intersection(btc_daily.index)
        if len(common_pcr) > 100:
            fwd_1d = btc_daily.pct_change().shift(-1).loc[common_pcr]
            for z in [1.0, 1.5]:
                high_pcr = pcr_z.loc[common_pcr] > z
                trades = (fwd_1d[high_pcr] - COST_RT).dropna()
                m = compute_metrics(trades, f"Long on high PCR z>{z}")
                print(fmt_metrics(m))
    else:
        print(f"  Columns don't have put/call volume. Available: {list(opts.columns)[:10]}")
        print("  Skipping options signal test.")
except Exception as e:
    print(f"  Options data error: {e}")
    print("  Skipping options signal test.")

# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SUMMARY: ALL STRATEGIES RANKED BY SHARPE")
print("=" * 70)

all_flat = []
for cat, results_list in all_strategy_results.items():
    for m in results_list:
        m["category"] = cat
        all_flat.append(m)

all_flat.sort(key=lambda x: x.get("sharpe", -999), reverse=True)

print(f"\n{'Rank':>4s}  {'Category':>12s}  {'Strategy':50s}  {'Sharpe':>7s}  {'CAGR':>7s}  {'MaxDD':>7s}  {'WR':>5s}  {'Trades':>6s}  {'t-stat':>7s}")
print("-" * 140)
for i, m in enumerate(all_flat[:30]):
    if m["trades"] == 0:
        continue
    print(f"{i+1:>4d}  {m.get('category','?'):>12s}  {m['name']:50s}  {m['sharpe']:>+7.2f}  {m['cagr']*100:>+6.1f}%  {m['max_dd']*100:>+6.1f}%  {m['wr']*100:>4.0f}%  {m['trades']:>6d}  {m['t_stat']:>+7.2f}")

# Top positive strategies
print(f"\n{'='*70}")
print("STRATEGIES WITH POSITIVE SHARPE (potential alpha)")
print(f"{'='*70}")
positive = [m for m in all_flat if m.get("sharpe", 0) > 0 and m["trades"] > 20]
for m in positive:
    print(fmt_metrics(m))

# ══════════════════════════════════════════════════════════════════════════════
# GENERATE CHARTS
# ══════════════════════════════════════════════════════════════════════════════
print("\nGenerating charts...")

NAVY = "#1a1a2e"
GOLD = "#d4af37"
GREEN = "#2ecc71"
RED = "#e74c3c"
BLUE = "#3498db"

# Chart: Top strategies equity curves
top_strats = [m for m in all_flat if m.get("sharpe", 0) > 0.3 and "eq" in m and m["trades"] > 20][:8]
if top_strats:
    fig, ax = plt.subplots(figsize=(14, 7), facecolor=NAVY)
    ax.set_facecolor(NAVY)
    colors = [GOLD, GREEN, BLUE, RED, "#9b59b6", "#e67e22", "#1abc9c", "#ecf0f1"]
    for i, m in enumerate(top_strats):
        ax.plot(m["eq"].values, color=colors[i % len(colors)], lw=1.2,
                label=f"{m['name'][:40]} (Sh {m['sharpe']:.2f})")
    ax.set_yscale("log")
    ax.set_title("Top Strategies — Equity Curves", color="white", fontsize=13)
    ax.legend(fontsize=7, loc="upper left")
    ax.tick_params(colors="white")
    for spine in ax.spines.values(): spine.set_color("#333")
    fig.tight_layout()
    fig.savefig(os.path.join(CHART_DIR, "1_top_equity_curves.png"), dpi=150, facecolor=NAVY)
    plt.close()

# Chart: Strategy comparison bar chart
strats_to_plot = [m for m in all_flat if m["trades"] > 20][:20]
fig, ax = plt.subplots(figsize=(16, 8), facecolor=NAVY)
ax.set_facecolor(NAVY)
names = [m["name"][:35] for m in strats_to_plot]
sharpes = [m["sharpe"] for m in strats_to_plot]
colors_bar = [GREEN if s > 0 else RED for s in sharpes]
y_pos = range(len(names))
ax.barh(y_pos, sharpes, color=colors_bar, edgecolor="white", linewidth=0.5)
ax.set_yticks(y_pos)
ax.set_yticklabels(names, fontsize=7, color="white")
ax.axvline(0, color="white", lw=0.5)
ax.set_xlabel("Sharpe Ratio", color="white")
ax.set_title("Strategy Sharpe Ratios — Top 20", color="white", fontsize=13)
ax.tick_params(colors="white")
for spine in ax.spines.values(): spine.set_color("#333")
ax.invert_yaxis()
fig.tight_layout()
fig.savefig(os.path.join(CHART_DIR, "2_sharpe_comparison.png"), dpi=150, facecolor=NAVY)
plt.close()

print("  Charts saved ✓")

# ══════════════════════════════════════════════════════════════════════════════
# GENERATE WORD DOCUMENT
# ══════════════════════════════════════════════════════════════════════════════
print("\nBuilding Word document...")

doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10)

def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

def add_caption(text):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs: r.font.size = Pt(8); r.font.italic = True

title = doc.add_heading("Systematic Alpha Research — BTC Backtest Results", level=0)
for run in title.runs:
    run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Generated: 2026-04-28 | BTC Futures 2019-2026 | 10bps RT | Academic strategy replication")
run.font.size = Pt(8)
run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
doc.add_paragraph("CONFIDENTIAL — For internal use only.").runs[0].font.size = Pt(8)

# Executive Summary
add_heading("1. Executive Summary")
n_positive = len([m for m in all_flat if m.get("sharpe", 0) > 0 and m["trades"] > 20])
n_total = len([m for m in all_flat if m["trades"] > 0])
doc.add_paragraph(
    f"We tested {n_total} configurations across 10 academic strategies on BTC using minute-level futures data "
    f"from 2019 to 2026. Of these, {n_positive} produced positive Sharpe ratios after 10bps round-trip costs. "
    f"The results below are ordered by Sharpe ratio."
)

# Summary table
add_heading("2. Strategy Comparison", level=1)
if os.path.exists(os.path.join(CHART_DIR, "2_sharpe_comparison.png")):
    doc.add_picture(os.path.join(CHART_DIR, "2_sharpe_comparison.png"), width=Inches(6.2))
    add_caption("Figure: Sharpe ratios across all tested strategies (green = positive, red = negative).")

# Top performers
if os.path.exists(os.path.join(CHART_DIR, "1_top_equity_curves.png")):
    doc.add_picture(os.path.join(CHART_DIR, "1_top_equity_curves.png"), width=Inches(6.2))
    add_caption("Figure: Equity curves for strategies with Sharpe > 0.3.")

# Ranked table
add_heading("3. Full Results Table", level=1)
ranked = [m for m in all_flat if m["trades"] > 0]
table_data = [["Rank", "Category", "Strategy", "Sharpe", "CAGR", "MaxDD", "WR", "Trades", "t-stat"]]
for i, m in enumerate(ranked[:40]):
    table_data.append([
        str(i+1), m.get("category", ""), m["name"][:40],
        f"{m['sharpe']:+.2f}", f"{m['cagr']*100:+.1f}%", f"{m['max_dd']*100:.1f}%",
        f"{m['wr']*100:.0f}%", str(m["trades"]), f"{m['t_stat']:+.2f}"
    ])

t = doc.add_table(rows=len(table_data), cols=9, style="Light Grid Accent 1")
t.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, row in enumerate(table_data):
    for j, val in enumerate(row):
        t.rows[i].cells[j].text = val
        for p in t.rows[i].cells[j].paragraphs:
            for r in p.runs:
                r.font.size = Pt(7)
                if i == 0: r.bold = True

# ── Per-Strategy Sections ────────────────────────────────────────────────────
strategy_sections = {
    "tsmom": ("4. Time Series Momentum (Moskowitz et al., 2012)",
              "Long when past N-period return is positive, short when negative. Tested with and without vol targeting (20% target vol scaled by 60d realized vol)."),
    "reversal": ("5. Short-Term Reversal (Jegadeesh/Lehmann, 1990)",
                 "Contrarian: buy after drops, sell after rises. Tested lookbacks of 1-14 days with hold periods of 1-5 days."),
    "sessions": ("6. Night & Day — Session Returns (Cliff et al., 2008)",
                 "Decompose BTC returns by trading session (Asia/US/Overnight). Test buying specific sessions."),
    "overreaction": ("7. Contrarian Overreaction (DeBondt & Thaler, 1985)",
                     "After extreme daily moves (measured by z-score), fade the move. Test z-thresholds 1.0-2.5 with hold periods 1-5 days."),
    "funding": ("8. Funding Rate Carry & Signals",
                "Use perpetual swap funding rate as a signal. Long when shorts are paying (negative FR), short when longs are paying. Tests z-score thresholds."),
    "calendar": ("9. Calendar Effects (French, 1980; Ariel, 1987)",
                 "Day-of-week and turn-of-month effects in BTC returns."),
    "high52": ("10. 52-Week High Momentum (George & Hwang, 2004)",
               "Proximity to 52-week high as momentum signal."),
    "halving": ("11. BTC Halving Cycle Seasonality",
                "Returns by phase of the ~4-year halving cycle."),
    "expiry": ("12. Options Expiry Effects (Ni et al., 2005)",
               "Returns around monthly Deribit BTC options expiry dates."),
}

for cat, (section_title, description) in strategy_sections.items():
    doc.add_page_break()
    add_heading(section_title)
    doc.add_paragraph(description)

    if cat in all_strategy_results:
        results_list = all_strategy_results[cat]
        results_sorted = sorted(results_list, key=lambda x: x.get("sharpe", -999), reverse=True)

        sub_table = [["Strategy", "Sharpe", "CAGR", "MaxDD", "WR", "Trades", "t-stat"]]
        for m in results_sorted:
            if m["trades"] == 0: continue
            sub_table.append([
                m["name"][:45], f"{m['sharpe']:+.2f}", f"{m['cagr']*100:+.1f}%",
                f"{m['max_dd']*100:.1f}%", f"{m['wr']*100:.0f}%",
                str(m["trades"]), f"{m['t_stat']:+.2f}"
            ])

        if len(sub_table) > 1:
            t = doc.add_table(rows=min(len(sub_table), 20), cols=7, style="Light Grid Accent 1")
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for i in range(min(len(sub_table), 20)):
                for j, val in enumerate(sub_table[i]):
                    t.rows[i].cells[j].text = val
                    for p in t.rows[i].cells[j].paragraphs:
                        for r in p.runs:
                            r.font.size = Pt(8)
                            if i == 0: r.bold = True

        # Finding summary
        best = results_sorted[0] if results_sorted else None
        if best and best["trades"] > 0:
            verdict = "POSITIVE EDGE" if best["sharpe"] > 0.3 else "MARGINAL" if best["sharpe"] > 0 else "NO EDGE"
            doc.add_paragraph(
                f"Verdict: {verdict}. Best configuration: {best['name']} "
                f"(Sharpe {best['sharpe']:+.2f}, CAGR {best['cagr']*100:+.1f}%, "
                f"t-stat {best['t_stat']:+.2f})."
            )

# ── Data Requirements for Untested Strategies ────────────────────────────────
doc.add_page_break()
add_heading("13. Strategies Requiring External Data")
doc.add_paragraph(
    "The following strategies from the compendium could not be tested with available data. "
    "Below are the specific data sources needed for each."
)

external_data_needs = [
    ("2. VPIN / Flow Toxicity", "Trade-level (tick) data with buyer/seller taker flags", "Tardis.dev or Kaiko (BTC perpetual futures tick data, ~$500/mo)"),
    ("5. Attention / Google Trends", "Google Trends SVI data, Twitter mention counts", "Google Trends API (free), Twitter/X API ($100/mo basic)"),
    ("13. Post-Event Drift", "Crypto event calendar, protocol upgrade dates", "Messari, CoinGecko events API"),
    ("14. Media Sentiment", "Crypto news feeds with NLP sentiment", "The TIE ($), CryptoPanic API (free), Santiment ($)"),
    ("15. Social Media Crowds", "LunarCrush or social sentiment data", "LunarCrush API ($299/mo), Santiment ($)"),
    ("16. Value & Momentum (cross-section)", "Daily prices + on-chain fundamentals for 30+ tokens", "Glassnode ($), CoinMetrics ($), DefiLlama (free)"),
    ("19. Investor Sentiment Composite", "Stablecoin supply, Fear & Greed, OI data", "CoinGlass ($), Alternative.me (free), DefiLlama (free)"),
    ("20. Disposition Effect", "On-chain UTXO data, SOPR, NUPL", "Glassnode ($799/mo Pro), CryptoQuant ($)"),
    ("26. Max Effect / Lottery", "Cross-section of token returns, market cap data", "CoinGecko API (free), CoinMarketCap ($)"),
    ("29. Fund Flows / Dumb Money", "Exchange inflow/outflow data", "Glassnode ($), CryptoQuant ($)"),
    ("30. Insider / Whale Tracking", "Wallet attribution, whale alerts", "Arkham Intelligence ($), Nansen ($)"),
    ("31-32. Flash Crash / Predatory Trading", "Real-time liquidation feeds, OB depth", "CoinGlass ($), exchange WebSocket APIs"),
    ("33. Information Cascades", "Social media propagation data", "Twitter/X API, Reddit API, Telegram monitoring"),
    ("41. Network Effects / Metcalfe", "Active address counts, transaction data", "Glassnode ($), Blockchain.com API (free)"),
    ("42. On-Chain Fundamentals", "MVRV, NVT, SOPR, realized cap", "Glassnode ($799/mo), CryptoQuant ($)"),
    ("43. Stablecoin Supply", "USDT/USDC supply by chain, exchange flows", "DefiLlama (free), Glassnode ($)"),
    ("44. Exchange Reserves", "Exchange BTC/ETH balance data", "CryptoQuant ($199/mo), Glassnode ($)"),
    ("45. Miner Behavior", "Hash rate, difficulty, miner outflows, Puell Multiple", "Glassnode ($), Blockchain.com (free)"),
    ("46-47. DeFi Yield / MEV", "DeFi protocol rates, MEV relay data", "DefiLlama (free), Flashbots relay (free)"),
    ("49. Liquidation Cascades", "Multi-exchange OI + liquidation data", "CoinGlass ($49/mo), exchange APIs"),
    ("50. Token Unlocks", "Vesting schedules, unlock dates", "Token Unlocks (free), CryptoRank ($)"),
]

ext_table = [["Strategy", "Data Needed", "Source & Cost"]]
for strat, data, source in external_data_needs:
    ext_table.append([strat, data[:60], source[:60]])

t = doc.add_table(rows=len(ext_table), cols=3, style="Light Grid Accent 1")
t.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, row in enumerate(ext_table):
    for j, val in enumerate(row):
        t.rows[i].cells[j].text = val
        for p in t.rows[i].cells[j].paragraphs:
            for r in p.runs:
                r.font.size = Pt(7)
                if i == 0: r.bold = True

doc.add_paragraph(
    "Priority data acquisitions: (1) Glassnode Pro — unlocks strategies 20, 41-45 (on-chain signals). "
    "(2) CoinGlass — unlocks strategies 31-32, 49 (liquidation/OI signals). "
    "(3) Tardis.dev — unlocks strategy 2 (VPIN, highest-ranked untested strategy)."
)

# Save
output_path = os.path.join(BASE, "Compendium_BTC_Backtest_Results.docx")
doc.save(output_path)
print(f"\nDocument saved: {output_path}")
print("Done!")
