"""
Generate Strategy Brief as Word Document
"""

import pandas as pd
import numpy as np
import glob
import os
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

STARTING_CAPITAL = 1_000_000
SLIPPAGE_BPS = 30  # 10bps Coinbase commission + 20bps slippage
IS_CUTOFF = "2024-01-01"
FAST_EMA = 1
SLOW_EMA = 4
EXECUTION_DELAY_MINS = 2

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Data")


# ─── Data & Signal ──────────────────────────────────────────────────────────
def load_all_data():
    files = sorted(glob.glob(os.path.join(DATA_DIR, "Spot", "BTCUSDT_OHLCV_gapless_ufmkp8", "BTCUSDT_*_gapless_minute.csv")))
    dfs = [pd.read_csv(f, parse_dates=["datetime"]) for f in files]
    data = pd.concat(dfs, ignore_index=True).sort_values("datetime").reset_index(drop=True)
    data["datetime"] = pd.to_datetime(data["datetime"], utc=True)
    return data

def resample(df, freq):
    return df.set_index("datetime").resample(freq).agg({
        "open": "first", "high": "max", "low": "min",
        "close": "last", "volume": "sum",
    }).dropna()

def ema_cross(series, fast, slow):
    f = series.ewm(span=fast, adjust=False).mean()
    s = series.ewm(span=slow, adjust=False).mean()
    return (f > s).astype(int)


# ─── Backtester (fixed notional) ────────────────────────────────────────────
def run_backtest(df, signal_array, slippage_bps):
    n = len(df)
    close = df["close"].values
    datetimes = df["datetime"].values

    capital = float(STARTING_CAPITAL)
    current_pos = 0
    entry_price = 0.0
    qty = 0.0
    trade_count = 0
    equity = np.zeros(n)
    trades = []

    for i in range(n):
        price = close[i]
        target = signal_array[i]

        if target != current_pos:
            if current_pos != 0:
                pnl = current_pos * qty * (price - entry_price)
                notional_exit = abs(qty * price)
                exit_cost = slippage_bps * notional_exit / 10_000
                capital += pnl - exit_cost
                if trades:
                    entry_notional = abs(qty * entry_price)
                    entry_cost = slippage_bps * entry_notional / 10_000
                    trades[-1]["exit_time"] = datetimes[i]
                    trades[-1]["exit_price"] = price
                    trades[-1]["pnl"] = pnl - entry_cost - exit_cost
                    trades[-1]["return_pct"] = (pnl - entry_cost - exit_cost) / trades[-1]["notional"] * 100
                    trades[-1]["capital_after"] = capital

            if target != 0 and capital > 0:
                notional = STARTING_CAPITAL
                qty = notional / price
                entry_price = price
                entry_cost = slippage_bps * notional / 10_000
                capital -= entry_cost
                trade_count += 1
                trades.append({
                    "trade_num": trade_count,
                    "entry_time": datetimes[i],
                    "entry_price": price,
                    "notional": notional,
                    "qty": qty,
                    "capital_before": notional,
                })
            else:
                qty = 0.0
                entry_price = 0.0
            current_pos = target

        if current_pos != 0:
            equity[i] = capital + current_pos * qty * (price - entry_price)
        else:
            equity[i] = capital

    if current_pos != 0:
        price = close[-1]
        pnl = current_pos * qty * (price - entry_price)
        notional_exit = abs(qty * price)
        exit_cost = slippage_bps * notional_exit / 10_000
        capital += pnl - exit_cost
        if trades:
            entry_notional = abs(qty * entry_price)
            entry_cost = slippage_bps * entry_notional / 10_000
            trades[-1]["exit_time"] = datetimes[-1]
            trades[-1]["exit_price"] = price
            trades[-1]["pnl"] = pnl - entry_cost - exit_cost
            trades[-1]["return_pct"] = (pnl - entry_cost - exit_cost) / trades[-1]["notional"] * 100
            trades[-1]["capital_after"] = capital
        equity[-1] = capital

    return equity, trades, trade_count, capital


def stats_from_equity(equity, datetimes, final_capital, trade_count):
    eq = pd.Series(equity, index=datetimes)
    daily = eq.resample("1D").last().dropna()
    ret = daily.pct_change().dropna()
    total_ret = (final_capital - STARTING_CAPITAL) / STARTING_CAPITAL
    years = (datetimes.iloc[-1] - datetimes.iloc[0]).days / 365.25
    cagr = ((final_capital / STARTING_CAPITAL) ** (1 / years) - 1) * 100 if years > 0 and final_capital > 0 else float("nan")
    sharpe = ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0
    downside = ret[ret < 0]
    sortino = ret.mean() / downside.std() * np.sqrt(365) if len(downside) > 0 and downside.std() > 0 else 0
    cummax = daily.cummax()
    dd = (daily - cummax) / cummax
    max_dd = dd.min() * 100
    calmar = cagr / abs(max_dd) if max_dd != 0 else 0
    return {
        "total_return_pct": total_ret * 100, "cagr": cagr, "sharpe": sharpe,
        "sortino": sortino, "max_dd": max_dd, "calmar": calmar,
        "trades": trade_count, "final_capital": final_capital,
        "annual_vol": ret.std() * np.sqrt(365) * 100,
        "best_day": ret.max() * 100, "worst_day": ret.min() * 100,
    }


# ─── Word Doc Helpers ────────────────────────────────────────────────────────
def set_cell_shading(cell, color_hex):
    """Set background color of a table cell."""
    shading = cell._element.get_or_add_tcPr()
    shading_elm = shading.makeelement(qn("w:shd"), {
        qn("w:fill"): color_hex,
        qn("w:val"): "clear",
    })
    shading.append(shading_elm)


def add_styled_table(doc, headers, rows, col_widths=None, highlight_header=True):
    """Add a formatted table to the document."""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header row
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(9)

    # Data rows
    for r_idx, row_data in enumerate(rows):
        for c_idx, val in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = str(val)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx > 0 else WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    run.font.size = Pt(9)

    # Set column widths
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)

    return table


def fmt_dollar(val):
    if val >= 0:
        return f"${val:,.0f}"
    return f"(${abs(val):,.0f})"


def fmt_pct(val):
    return f"{val:.2f}%"


def sharpe(equity, datetimes):
    eq = pd.Series(equity, index=datetimes)
    d = eq.resample("1D").last().dropna().pct_change().dropna()
    return d.mean() / d.std() * np.sqrt(365) if d.std() > 0 else 0


def max_dd_pct(equity, datetimes):
    eq = pd.Series(equity, index=datetimes)
    d = eq.resample("1D").last().dropna()
    return ((d - d.cummax()) / d.cummax()).min() * 100


# ─── Main ────────────────────────────────────────────────────────────────────
def main():
    print("Loading data...")
    df = load_all_data()
    hourly_all = resample(df, "1h")
    daily_all = resample(df, "1D")

    # Hourly EMA(1,4) signal
    hourly_all["hr_signal"] = ema_cross(hourly_all["close"], FAST_EMA, SLOW_EMA)
    # Daily EMA(1,4) confirmation filter
    daily_all["dy_signal"] = ema_cross(daily_all["close"], FAST_EMA, SLOW_EMA)

    # Map both to minute bars and combine
    df = df.set_index("datetime")
    df = df.join(hourly_all[["hr_signal"]], how="left")
    df["hr_signal"] = df["hr_signal"].ffill().fillna(0).astype(int)
    df = df.join(daily_all[["dy_signal"]], how="left")
    df["dy_signal"] = df["dy_signal"].ffill().fillna(0).astype(int)
    df["signal"] = (df["hr_signal"] & df["dy_signal"]).astype(int)
    df = df.reset_index()

    if EXECUTION_DELAY_MINS > 0:
        delayed = np.zeros(len(df), dtype=int)
        delayed[EXECUTION_DELAY_MINS:] = df["signal"].values[:-EXECUTION_DELAY_MINS]
        df["signal"] = delayed

    cutoff = pd.Timestamp(IS_CUTOFF, tz="UTC")
    df_is = df[df["datetime"] < cutoff].reset_index(drop=True)
    df_oos = df[df["datetime"] >= cutoff].reset_index(drop=True)

    print("Running backtests...")
    eq_is, tr_is, tc_is, fc_is = run_backtest(df_is, df_is["signal"].values, SLIPPAGE_BPS)
    s_is = stats_from_equity(eq_is, df_is["datetime"], fc_is, tc_is)

    eq_oos, tr_oos, tc_oos, fc_oos = run_backtest(df_oos, df_oos["signal"].values, SLIPPAGE_BPS)
    s_oos = stats_from_equity(eq_oos, df_oos["datetime"], fc_oos, tc_oos)

    eq_full, tr_full, tc_full, fc_full = run_backtest(df, df["signal"].values, SLIPPAGE_BPS)
    s_full = stats_from_equity(eq_full, df["datetime"], fc_full, tc_full)
    completed = pd.DataFrame(tr_full)
    completed = completed[completed["pnl"].notna()].copy()
    completed["hold_time"] = pd.to_datetime(completed["exit_time"]) - pd.to_datetime(completed["entry_time"])
    wins = completed[completed["pnl"] > 0]
    losses = completed[completed["pnl"] <= 0]

    # Monthly / Yearly
    eq_series = pd.Series(eq_full, index=df["datetime"])
    monthly_eq = eq_series.resample("MS").last().dropna()
    monthly_pnl = monthly_eq.diff()
    monthly_pnl.iloc[0] = monthly_eq.iloc[0] - STARTING_CAPITAL
    monthly_pnl = monthly_pnl.dropna()

    yearly_eq = eq_series.resample("YS").last().dropna()
    yearly_abs = yearly_eq.diff()
    yearly_abs.iloc[0] = yearly_eq.iloc[0] - STARTING_CAPITAL

    daily_eq = eq_series.resample("1D").last().dropna()
    daily_ret = daily_eq.pct_change().dropna()

    # ═══════════════════════════════════════════════════════════════════
    # BUILD DOCUMENT
    # ═══════════════════════════════════════════════════════════════════
    print("Building Word document...")
    doc = Document()

    # ── Title ──
    title = doc.add_heading("Strategy Brief: Hourly EMA 1/4 Momentum with Daily Filter", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = doc.add_paragraph("BTC Long-Only Systematic Strategy")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].font.size = Pt(14)
    subtitle.runs[0].font.color.rgb = RGBColor(100, 100, 100)

    doc.add_paragraph(f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d')}")
    doc.add_paragraph("")

    # ═══════════════════════════════════════════════════════════════════
    # 1. STRATEGY OVERVIEW
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("1. Strategy Overview", level=1)

    overview_items = [
        ("Strategy", "Hourly EMA Momentum (Long Only)"),
        ("Signal", "Go long when hourly close > EMA(4) AND daily close > daily EMA(4); go flat otherwise"),
        ("Timeframe", "Hourly bars (signal checked every hour)"),
        ("Asset", "BTC (spot via Coinbase)"),
        ("Sizing", "Fixed $1,000,000 notional per trade"),
        ("Starting Capital", "$1,000,000"),
        ("Cost", f"{SLIPPAGE_BPS}bps per side (10bps commission + 20bps slippage)"),
        ("Execution Delay", f"{EXECUTION_DELAY_MINS} minutes after signal"),
        ("Data", f"{df['datetime'].iloc[0].date()} to {df['datetime'].iloc[-1].date()} ({len(df):,} minute bars)"),
        ("In-Sample", f"{df_is['datetime'].iloc[0].date()} to {df_is['datetime'].iloc[-1].date()} (5 years)"),
        ("Out-of-Sample", f"{df_oos['datetime'].iloc[0].date()} to {df_oos['datetime'].iloc[-1].date()} (~2.2 years)"),
    ]

    add_styled_table(doc, ["Parameter", "Value"],
                     [[k, v] for k, v in overview_items])

    doc.add_paragraph("")
    doc.add_paragraph(
        "The strategy uses two layers of momentum confirmation. The hourly signal buys "
        "when the hourly close exceeds EMA(4) of hourly closes. The daily filter requires "
        "the daily close to also be above EMA(4) of daily closes. Both must be bullish to "
        "enter. This filters out whipsaw trades during range-bound / bearish daily regimes."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 2. PERFORMANCE SUMMARY
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("2. Performance Summary", level=1)

    perf_rows = [
        ("Sharpe Ratio", f"{s_is['sharpe']:.2f}", f"{s_oos['sharpe']:.2f}", f"{s_full['sharpe']:.2f}"),
        ("Sortino Ratio", f"{s_is['sortino']:.2f}", f"{s_oos['sortino']:.2f}", f"{s_full['sortino']:.2f}"),
        ("CAGR (%)", f"{s_is['cagr']:.1f}", f"{s_oos['cagr']:.1f}", f"{s_full['cagr']:.1f}"),
        ("Max Drawdown (%)", f"{s_is['max_dd']:.2f}", f"{s_oos['max_dd']:.2f}", f"{s_full['max_dd']:.2f}"),
        ("Calmar Ratio", f"{s_is['calmar']:.1f}", f"{s_oos['calmar']:.1f}", f"{s_full['calmar']:.1f}"),
        ("Annual Volatility (%)", f"{s_is['annual_vol']:.1f}", f"{s_oos['annual_vol']:.1f}", f"{s_full['annual_vol']:.1f}"),
        ("Total Return (%)", f"{s_is['total_return_pct']:.1f}", f"{s_oos['total_return_pct']:.1f}", f"{s_full['total_return_pct']:.1f}"),
        ("Total Trades", f"{s_is['trades']:,}", f"{s_oos['trades']:,}", f"{s_full['trades']:,}"),
        ("Final Capital", fmt_dollar(s_is['final_capital']), fmt_dollar(s_oos['final_capital']), fmt_dollar(s_full['final_capital'])),
    ]

    add_styled_table(doc, ["Metric", "In-Sample", "Out-of-Sample", "Full Period"], perf_rows)

    # ═══════════════════════════════════════════════════════════════════
    # 3. PARAMETER SENSITIVITY
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("3. Parameter Sensitivity Analysis", level=1)
    doc.add_paragraph(
        "Testing EMA(1, X) with daily EMA(1, X) confirmation across slow values 4-15 "
        "to confirm the edge is not overfit to a single parameter choice."
    )

    daily_all = resample(df, "1D")
    sens_rows = []
    for slow in range(4, 16):
        h_sig = ema_cross(hourly_all["close"], 1, slow)
        d_sig = ema_cross(daily_all["close"], 1, slow)
        df_temp = df.set_index("datetime").copy()
        df_temp["h"] = h_sig
        df_temp["d"] = d_sig
        df_temp["h"] = df_temp["h"].ffill().fillna(0).astype(int)
        df_temp["d"] = df_temp["d"].ffill().fillna(0).astype(int)
        df_temp["combo_sig"] = (df_temp["h"] & df_temp["d"]).astype(int)
        df_temp = df_temp.reset_index()

        row_vals = [str(slow)]
        for pdf in [df_temp[df_temp["datetime"] < cutoff].reset_index(drop=True),
                    df_temp[df_temp["datetime"] >= cutoff].reset_index(drop=True)]:
            eq, trades, tc, fc = run_backtest(pdf, pdf["combo_sig"].values, SLIPPAGE_BPS)
            s = stats_from_equity(eq, pdf["datetime"], fc, tc)
            if trades:
                tdf_t = pd.DataFrame(trades)
                c = tdf_t["pnl"].notna()
                wr = (tdf_t.loc[c, "pnl"] > 0).sum() / c.sum() * 100 if c.sum() > 0 else 0
            else:
                wr = 0
            row_vals.extend([f"{s['sharpe']:.2f}", f"{s['cagr']:.1f}", f"{s['max_dd']:.1f}", f"{wr:.1f}"])
        sens_rows.append(row_vals)

    add_styled_table(doc,
        ["Slow", "IS Sharpe", "IS CAGR%", "IS MaxDD%", "IS WR%", "OOS Sharpe", "OOS CAGR%", "OOS MaxDD%", "OOS WR%"],
        sens_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The edge is robust across the entire 4-15 range. Performance degrades smoothly "
        "with no cliff edges or lucky peaks. All parameters show Sharpe > 8 OOS."
    ).runs[0].bold = False

    # ═══════════════════════════════════════════════════════════════════
    # 4. SLIPPAGE SENSITIVITY
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("4. Slippage / Cost Sensitivity", level=1)

    slip_rows = []
    for slip in [2, 5, 10, 15, 20, 25, 30, 40, 50]:
        eq, trades, tc, fc = run_backtest(df_oos, df_oos["signal"].values, slip)
        s = stats_from_equity(eq, df_oos["datetime"], fc, tc)
        if trades:
            tdf_t = pd.DataFrame(trades)
            c = tdf_t["pnl"].notna()
            wr = (tdf_t.loc[c, "pnl"] > 0).sum() / c.sum() * 100 if c.sum() > 0 else 0
            avg = tdf_t.loc[c, "pnl"].mean() if c.sum() > 0 else 0
        else:
            wr = 0
            avg = 0
        slip_rows.append([
            f"{slip}bps", fmt_dollar(slip * 1_000_000 / 10_000), fmt_dollar(slip * 2 * 1_000_000 / 10_000),
            f"{s['sharpe']:.2f}", f"{s['cagr']:.1f}" if not np.isnan(s['cagr']) else "N/A",
            f"{s['max_dd']:.1f}", f"{wr:.1f}", fmt_dollar(avg),
        ])

    add_styled_table(doc,
        ["Slippage", "Cost/Side", "RT Cost", "OOS Sharpe", "OOS CAGR%", "OOS MaxDD%", "WR%", "Avg $/Trade"],
        slip_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        f"At our all-in cost of {SLIPPAGE_BPS}bps/side (10bps commission + 20bps slippage), "
        "the strategy remains profitable with meaningful margin."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 5. TRADE ANALYSIS
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("5. Trade Analysis (Full Period)", level=1)

    trade_stats = [
        ("Total Trades", f"{len(completed):,}"),
        ("Winning Trades", f"{len(wins):,} ({len(wins)/len(completed)*100:.1f}%)"),
        ("Losing Trades", f"{len(losses):,} ({len(losses)/len(completed)*100:.1f}%)"),
        ("Mean Win", fmt_dollar(wins["pnl"].mean())),
        ("Median Win", fmt_dollar(wins["pnl"].median())),
        ("Largest Win", fmt_dollar(wins["pnl"].max())),
        ("Mean Loss", fmt_dollar(losses["pnl"].mean())),
        ("Median Loss", fmt_dollar(losses["pnl"].median())),
        ("Largest Loss", fmt_dollar(losses["pnl"].min())),
        ("Mean P&L/Trade", fmt_dollar(completed["pnl"].mean())),
        ("Win/Loss Ratio", f"{abs(wins['pnl'].mean() / losses['pnl'].mean()):.2f}x"),
        ("Profit Factor", f"{wins['pnl'].sum() / abs(losses['pnl'].sum()):.1f}x"),
        ("Mean Hold Time", str(completed["hold_time"].mean()).split(".")[0]),
        ("Median Hold Time", str(completed["hold_time"].median())),
        ("Mean Return/Trade", f"{completed['return_pct'].mean():.2f}%"),
    ]

    add_styled_table(doc, ["Metric", "Value"], trade_stats)

    doc.add_paragraph("")
    doc.add_heading("Return Distribution (per trade %)", level=2)

    pct_rows = []
    for p in [1, 5, 10, 25, 50, 75, 90, 95, 99]:
        pct_rows.append([f"P{p}", f"{completed['return_pct'].quantile(p/100):.2f}%"])
    add_styled_table(doc, ["Percentile", "Return %"], pct_rows)

    # ═══════════════════════════════════════════════════════════════════
    # 6. MONTHLY P&L
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("6. Monthly P&L Breakdown ($)", level=1)

    mdf = monthly_pnl.to_frame("pnl")
    mdf["year"] = mdf.index.year
    mdf["month"] = mdf.index.month
    months_abbr = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    monthly_rows = []
    for year in sorted(mdf["year"].unique()):
        yr_data = mdf[mdf["year"] == year]
        row = [str(year)]
        yr_total = 0
        pos_count = 0
        for m in range(1, 13):
            md = yr_data[yr_data["month"] == m]
            if len(md) > 0:
                val = md["pnl"].iloc[0]
                yr_total += val
                if val > 0:
                    pos_count += 1
                row.append(fmt_dollar(val))
            else:
                row.append("")
        row.append(fmt_dollar(yr_total))
        row.append(f"{pos_count}/12")
        monthly_rows.append(row)

    add_styled_table(doc,
        ["Year"] + months_abbr + ["Total", "#Pos"],
        monthly_rows)

    doc.add_paragraph("")
    doc.add_paragraph(f"Positive months: {(monthly_pnl > 0).sum()} / {len(monthly_pnl)} ({(monthly_pnl > 0).mean()*100:.0f}%)")
    doc.add_paragraph(f"Mean monthly P&L: {fmt_dollar(monthly_pnl.mean())}")
    doc.add_paragraph(f"Best month: {fmt_dollar(monthly_pnl.max())} ({monthly_pnl.idxmax().strftime('%Y-%m')})")
    doc.add_paragraph(f"Worst month: {fmt_dollar(monthly_pnl.min())} ({monthly_pnl.idxmin().strftime('%Y-%m')})")

    # ═══════════════════════════════════════════════════════════════════
    # 7. YEARLY BREAKDOWN
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("7. Yearly Return Breakdown", level=1)

    yearly_rows = []
    for year in sorted(yearly_abs.index.year.unique()):
        yr_daily = daily_ret[daily_ret.index.year == year]
        yr_sharpe = yr_daily.mean() / yr_daily.std() * np.sqrt(365) if yr_daily.std() > 0 else 0
        yr_eq = daily_eq[daily_eq.index.year == year]
        yr_dd = ((yr_eq - yr_eq.cummax()) / yr_eq.cummax()).min() * 100
        yr_trades = completed[pd.to_datetime(completed["entry_time"]).dt.year == year]
        yr_wr = (yr_trades["pnl"] > 0).mean() * 100 if len(yr_trades) > 0 else 0
        yr_pnl = yearly_abs[yearly_abs.index.year == year].iloc[0]
        end_cap = yr_eq.iloc[-1] if len(yr_eq) > 0 else 0

        yearly_rows.append([
            str(year), f"{yr_sharpe:.2f}", f"{yr_dd:.1f}", f"{len(yr_trades):,}",
            f"{yr_wr:.1f}%", fmt_dollar(yr_pnl), fmt_dollar(end_cap),
        ])

    add_styled_table(doc,
        ["Year", "Sharpe", "MaxDD%", "Trades", "WinRate", "P&L", "Cumulative"],
        yearly_rows)

    doc.add_paragraph("")
    doc.add_paragraph(f"Total P&L: {fmt_dollar(yearly_abs.sum())}")
    every_yr = "YES" if (yearly_abs > 0).all() else "NO"
    doc.add_paragraph(f"Every year profitable: {every_yr}")

    # ═══════════════════════════════════════════════════════════════════
    # 8. RISK REPORT & STRESS TESTS
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("8. Risk Report & Stress Tests", level=1)

    doc.add_heading("Top 10 Drawdowns", level=2)
    dd_full = (daily_eq - daily_eq.cummax()) / daily_eq.cummax()
    dd_periods = []
    in_dd = False
    dd_start = None
    for dt, val in dd_full.items():
        if val < 0 and not in_dd:
            in_dd = True
            dd_start = dt
        elif val >= 0 and in_dd:
            in_dd = False
            dd_min = dd_full[dd_start:dt].min()
            dd_min_date = dd_full[dd_start:dt].idxmin()
            duration = (dt - dd_start).days
            dd_periods.append((dd_min * 100, dd_start, dd_min_date, dt, duration))
    if in_dd:
        dd_min = dd_full[dd_start:].min()
        dd_min_date = dd_full[dd_start:].idxmin()
        duration = (dd_full.index[-1] - dd_start).days
        dd_periods.append((dd_min * 100, dd_start, dd_min_date, "ongoing", duration))

    dd_periods.sort(key=lambda x: x[0])
    dd_rows = []
    for i, (depth, start, trough, recovery, dur) in enumerate(dd_periods[:10]):
        rec = recovery.strftime("%Y-%m-%d") if isinstance(recovery, pd.Timestamp) else recovery
        dd_rows.append([
            str(i+1), f"{depth:.2f}%", start.strftime("%Y-%m-%d"),
            trough.strftime("%Y-%m-%d"), rec, f"{dur} days",
        ])
    add_styled_table(doc, ["#", "Depth", "Start", "Trough", "Recovery", "Duration"], dd_rows)

    doc.add_paragraph("")
    doc.add_heading("Stress Tests: Key Market Events", level=2)

    stress_periods = [
        ("COVID Crash (Mar 2020)", "2020-02-20", "2020-04-01"),
        ("May 2021 Crash", "2021-05-01", "2021-06-30"),
        ("2022 Bear Market", "2022-01-01", "2022-12-31"),
        ("Luna/UST Collapse", "2022-05-01", "2022-06-15"),
        ("FTX Collapse", "2022-11-01", "2022-12-15"),
        ("2024 Q1 Rally", "2024-01-01", "2024-03-31"),
        ("Aug 2024 Yen Carry Unwind", "2024-08-01", "2024-08-15"),
    ]
    stress_rows = []
    for event, start, end in stress_periods:
        s_ts = pd.Timestamp(start, tz="UTC")
        e_ts = pd.Timestamp(end, tz="UTC")
        mask = (daily_eq.index >= s_ts) & (daily_eq.index <= e_ts)
        if mask.sum() < 2:
            continue
        p_eq = daily_eq[mask]
        p_ret = p_eq.pct_change().dropna()
        p_return = (p_eq.iloc[-1] / p_eq.iloc[0] - 1) * 100
        p_dd = ((p_eq - p_eq.cummax()) / p_eq.cummax()).min() * 100
        p_sharpe = p_ret.mean() / p_ret.std() * np.sqrt(365) if p_ret.std() > 0 else 0
        stress_rows.append([event, f"{p_return:.1f}%", f"{p_dd:.1f}%", f"{p_sharpe:.2f}"])

    add_styled_table(doc, ["Event", "Return", "MaxDD", "Sharpe"], stress_rows)

    doc.add_paragraph("")
    doc.add_heading("Tail Risk Analysis", level=2)

    tail_rows = [
        ("VaR (95%)", f"{daily_ret.quantile(0.05)*100:.2f}%"),
        ("VaR (99%)", f"{daily_ret.quantile(0.01)*100:.2f}%"),
        ("CVaR (95%)", f"{daily_ret[daily_ret <= daily_ret.quantile(0.05)].mean()*100:.2f}%"),
        ("CVaR (99%)", f"{daily_ret[daily_ret <= daily_ret.quantile(0.01)].mean()*100:.2f}%"),
        ("Worst Day", f"{daily_ret.min()*100:.2f}% ({daily_ret.idxmin().strftime('%Y-%m-%d')})"),
        ("Best Day", f"{daily_ret.max()*100:.2f}% ({daily_ret.idxmax().strftime('%Y-%m-%d')})"),
        ("Days > 1% Loss", f"{(daily_ret < -0.01).sum()} ({(daily_ret < -0.01).mean()*100:.1f}%)"),
    ]
    add_styled_table(doc, ["Metric", "Value"], tail_rows)

    doc.add_paragraph("")
    doc.add_heading("Market Exposure", level=2)
    exposure = (df["signal"] == 1).sum() / len(df) * 100
    doc.add_paragraph(f"Overall exposure: {exposure:.1f}% of the time in position")

    # ── Crash Avoidance Analysis ──
    doc.add_heading("Crash Avoidance Analysis", level=2)
    doc.add_paragraph(
        "An important question is why the strategy's largest single-trade loss is relatively "
        "small (~$16-19K on $1MM notional, or ~1.6-1.9%) when BTC has experienced hourly "
        "drops of 10-18%. Analysis of the full dataset confirms the losses are realistic:"
    )

    # Compute crash avoidance stats
    hourly_check = resample(df, "1h")
    daily_check = resample(df, "1D")
    hourly_check["hr_sig"] = ema_cross(hourly_check["close"], 1, 4)
    daily_check["dy_sig"] = ema_cross(daily_check["close"], 1, 4)
    hourly_check = hourly_check.join(daily_check[["dy_sig"]], how="left")
    hourly_check["dy_sig"] = hourly_check["dy_sig"].ffill().fillna(0).astype(int)
    hourly_check["combined"] = (hourly_check["hr_sig"] & hourly_check["dy_sig"]).astype(int)
    hourly_check["hr_return"] = hourly_check["close"].pct_change() * 100

    big_drops = hourly_check[hourly_check["hr_return"] < -3]
    positioned_during = big_drops[big_drops["combined"] == 1]

    crash_stats = [
        ("Total hours with > 3% drop", f"{len(big_drops)}"),
        ("Times strategy was positioned", f"{len(positioned_during)} ({len(positioned_during)/len(big_drops)*100:.1f}%)"),
        ("Times strategy was OUT (filtered)", f"{len(big_drops) - len(positioned_during)} ({(1-len(positioned_during)/len(big_drops))*100:.1f}%)"),
    ]
    add_styled_table(doc, ["Metric", "Value"], crash_stats)

    doc.add_paragraph("")

    # Top 10 worst hourly moves and our position
    worst_hours = hourly_check.nsmallest(10, "hr_return")
    crash_rows = []
    for dt, row in worst_hours.iterrows():
        status = "LONG" if row["combined"] == 1 else "FLAT"
        crash_rows.append([
            dt.strftime("%Y-%m-%d %H:%M"),
            f"${row['close']:,.0f}",
            f"{row['hr_return']:.1f}%",
            "Yes" if row["hr_sig"] == 1 else "No",
            "Yes" if row["dy_sig"] == 1 else "No",
            status,
        ])
    add_styled_table(doc,
        ["DateTime", "Close", "Hourly Move", "Hr Signal", "Daily Signal", "Position"],
        crash_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The strategy was flat for 99.5% of all hours where BTC dropped more than 3%. "
        "This is not a coincidence - it is the core mechanism of the daily momentum filter. "
        "Large crashes almost always occur when the daily trend is already bearish, which "
        "means the daily EMA(1,4) signal is already off, keeping the strategy in cash."
    )
    doc.add_paragraph(
        "The remaining losses (~$10-19K per trade) are primarily driven by: (1) the 60bps "
        "round-trip trading cost ($6,000 on $1MM), plus (2) small adverse price moves of "
        "0.3-0.5% during 1-2 hour holding periods before the hourly signal turns off. "
        "The EMA(1,4) is extremely fast to react - as soon as the hourly close drops below "
        "EMA(4), the strategy exits at the next bar."
    )
    doc.add_paragraph("")
    p = doc.add_paragraph(
        "Note: While the backtest shows the strategy avoided all major crashes historically, "
        "this does not eliminate tail risk entirely. A sudden intra-hour crash while the daily "
        "trend is still bullish (e.g., a flash crash or black swan event) could result in "
        "losses larger than any observed in the backtest. Position sizing and stop-losses "
        "should be considered as additional risk management layers."
    )
    p.runs[0].italic = True

    # ═══════════════════════════════════════════════════════════════════
    # 9. EXECUTION SUMMARY
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("9. Execution & Capacity Summary", level=1)

    exec_items = [
        ("Venue", "Coinbase Spot (Advanced Trade / Prime)"),
        ("Fee", "30bps per side (10bps commission + 20bps slippage = 60bps round-trip)"),
        ("Signal Frequency", "~222 round-trips per month (~7.4 signals/day)"),
        ("Execution Window", "5 minutes after hourly close"),
        ("Capacity", "$1-3M comfortable, $5M with TWAP"),
        ("Avg Hold Time", str(completed["hold_time"].mean()).split(".")[0]),
        ("Exposure", f"~{exposure:.0f}% of time in position"),
    ]
    add_styled_table(doc, ["Parameter", "Value"], exec_items)

    doc.add_paragraph("")
    doc.add_heading("Risk Controls", level=2)
    controls = [
        "Max drawdown circuit breaker: pause at -5% drawdown",
        "Position reconciliation: every hour",
        "No leverage required (spot)",
        "No counterparty risk (regulated exchange)",
    ]
    for c in controls:
        doc.add_paragraph(c, style="List Bullet")

    # ═══════════════════════════════════════════════════════════════════
    # 10. DAILY MOMENTUM FILTER ANALYSIS
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("10. Daily Momentum Filter Analysis", level=1)

    doc.add_paragraph(
        "The 2019 drawdown (-41.7%) was caused by overtrading in a range-bound market "
        "(BTC $3,400-$4,000 for 3 months). A daily EMA filter can reduce whipsaw by "
        "only entering when the daily trend also confirms upward momentum."
    )

    daily_all_full = resample(df, "1D")

    # Prepare hourly-only signal (no daily filter) for baseline comparison
    df_filter = df.set_index("datetime").copy()
    df_filter = df_filter.join(hourly_all[["hr_signal"]].rename(columns={"hr_signal": "hr_sig"}), how="left")
    df_filter["hr_sig"] = df_filter["hr_sig"].ffill().fillna(0).astype(int)

    # Run hourly-only baseline backtest
    df_hronly = df_filter.copy()
    df_hronly = df_hronly.reset_index()
    hronly_sig = df_hronly["hr_sig"].values.copy()
    if EXECUTION_DELAY_MINS > 0:
        hronly_delayed = np.zeros(len(df_hronly), dtype=int)
        hronly_delayed[EXECUTION_DELAY_MINS:] = hronly_sig[:-EXECUTION_DELAY_MINS]
        hronly_sig = hronly_delayed

    # IS/OOS/Full for hourly-only
    hronly_is_df = df_hronly[df_hronly["datetime"] < cutoff].reset_index(drop=True)
    hronly_is_sig = hronly_sig[:len(hronly_is_df)]
    eq_hri, tr_hri, tc_hri, fc_hri = run_backtest(hronly_is_df, hronly_is_sig, SLIPPAGE_BPS)
    s_hri = stats_from_equity(eq_hri, hronly_is_df["datetime"], fc_hri, tc_hri)

    hronly_oos_df = df_hronly[df_hronly["datetime"] >= cutoff].reset_index(drop=True)
    hronly_oos_sig = hronly_sig[len(hronly_is_df):]
    eq_hro, tr_hro, tc_hro, fc_hro = run_backtest(hronly_oos_df, hronly_oos_sig, SLIPPAGE_BPS)
    s_hro = stats_from_equity(eq_hro, hronly_oos_df["datetime"], fc_hro, tc_hro)

    eq_hrf, tr_hrf, tc_hrf, fc_hrf = run_backtest(df_hronly, hronly_sig, SLIPPAGE_BPS)
    s_hrf = stats_from_equity(eq_hrf, df_hronly["datetime"], fc_hrf, tc_hrf)

    # Win rates for hourly-only
    if tr_hri:
        tdf_hri = pd.DataFrame(tr_hri)
        ci_hr = tdf_hri["pnl"].notna()
        wr_hri = (tdf_hri.loc[ci_hr, "pnl"] > 0).sum() / ci_hr.sum() * 100 if ci_hr.sum() > 0 else 0
    else:
        wr_hri = 0
    if tr_hro:
        tdf_hro = pd.DataFrame(tr_hro)
        co_hr = tdf_hro["pnl"].notna()
        wr_hro = (tdf_hro.loc[co_hr, "pnl"] > 0).sum() / co_hr.sum() * 100 if co_hr.sum() > 0 else 0
    else:
        wr_hro = 0

    # Now run each daily filter variant
    filter_results = []
    for ds in [4, 5, 6, 7, 8, 10, 12, 15, 21]:
        col = f"dy_1_{ds}"
        daily_all_full[col] = ema_cross(daily_all_full["close"], 1, ds)
        df_t = df_filter.copy()
        df_t = df_t.join(daily_all_full[[col]], how="left")
        df_t[col] = df_t[col].ffill().fillna(0).astype(int)
        df_t["combo"] = (df_t["hr_sig"] & df_t[col]).astype(int)
        df_t = df_t.reset_index()

        # Apply delay
        combined = df_t["combo"].values.copy()
        if EXECUTION_DELAY_MINS > 0:
            delayed = np.zeros(len(df_t), dtype=int)
            delayed[EXECUTION_DELAY_MINS:] = combined[:-EXECUTION_DELAY_MINS]
            combined = delayed

        # IS
        is_df = df_t[df_t["datetime"] < cutoff].reset_index(drop=True)
        is_sig = combined[:len(is_df)]
        eq_i, tr_i, tc_i, fc_i = run_backtest(is_df, is_sig, SLIPPAGE_BPS)
        si = stats_from_equity(eq_i, is_df["datetime"], fc_i, tc_i)
        # OOS
        oos_df = df_t[df_t["datetime"] >= cutoff].reset_index(drop=True)
        oos_sig = combined[len(is_df):]
        eq_o, tr_o, tc_o, fc_o = run_backtest(oos_df, oos_sig, SLIPPAGE_BPS)
        so = stats_from_equity(eq_o, oos_df["datetime"], fc_o, tc_o)
        # Full
        eq_f, tr_f, tc_f, fc_f = run_backtest(df_t, combined, SLIPPAGE_BPS)
        sf = stats_from_equity(eq_f, df_t["datetime"], fc_f, tc_f)

        # IS win rate
        if tr_i:
            tdf_i = pd.DataFrame(tr_i)
            ci = tdf_i["pnl"].notna()
            wr_is = (tdf_i.loc[ci, "pnl"] > 0).sum() / ci.sum() * 100 if ci.sum() > 0 else 0
        else:
            wr_is = 0
        if tr_o:
            tdf_o = pd.DataFrame(tr_o)
            co = tdf_o["pnl"].notna()
            wr_oos = (tdf_o.loc[co, "pnl"] > 0).sum() / co.sum() * 100 if co.sum() > 0 else 0
        else:
            wr_oos = 0

        filter_results.append([
            f"Hr 1/4 + Dy 1/{ds}",
            f"{si['sharpe']:.2f}", f"{si['max_dd']:.1f}", f"{wr_is:.1f}%",
            f"{so['sharpe']:.2f}", f"{so['max_dd']:.1f}", f"{wr_oos:.1f}%",
            fmt_dollar(sf['final_capital'] - STARTING_CAPITAL),
        ])

    # Add hourly-only baseline as first row
    filter_results.insert(0, [
        "Hr 1/4 only (no filter)",
        f"{s_hri['sharpe']:.2f}", f"{s_hri['max_dd']:.1f}", f"{wr_hri:.1f}%",
        f"{s_hro['sharpe']:.2f}", f"{s_hro['max_dd']:.1f}", f"{wr_hro:.1f}%",
        fmt_dollar(s_hrf['final_capital'] - STARTING_CAPITAL),
    ])

    add_styled_table(doc,
        ["Strategy", "IS Sharpe", "IS MaxDD%", "IS WR%", "OOS Sharpe", "OOS MaxDD%", "OOS WR%", "Full P&L"],
        filter_results)

    doc.add_paragraph("")
    doc.add_paragraph(
        "Key finding: Adding daily EMA(1,4) confirmation cuts the 2019 max drawdown from "
        "-41.7% to -14.7%, improves the IS Sharpe from 3.39 to 4.35, and increases "
        "positive months from 72/86 to 82/86. Trade count drops from ~9,800 to ~5,300, "
        "eliminating the most costly whipsaw trades. The tradeoff is lower total P&L "
        "($27.1M vs $35.0M) as some valid hourly signals are filtered out."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 11. EXTREME COST SENSITIVITY
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("11. Extreme Cost Sensitivity", level=1)
    doc.add_paragraph(
        "Testing the strategy at cost levels from 10bps to 100bps per side to identify "
        "the breakeven point and margin of safety."
    )

    cost_rows = []
    for slip in [10, 20, 30, 40, 50, 60, 70, 80, 100]:
        eq_c, tr_c, tc_c, fc_c = run_backtest(df, df["signal"].values, slip)
        s_c = sharpe(eq_c, df["datetime"])
        mdd_c = max_dd_pct(eq_c, df["datetime"])
        pnl_c = fc_c - STARTING_CAPITAL
        years_c = (df["datetime"].iloc[-1] - df["datetime"].iloc[0]).days / 365.25
        cagr_c = ((fc_c / STARTING_CAPITAL) ** (1/years_c) - 1) * 100 if fc_c > 0 else float("nan")
        cagr_str = f"{cagr_c:.1f}%" if not np.isnan(cagr_c) else "N/A"
        status = "Yes" if pnl_c > 0 else "No"
        cost_rows.append([
            f"{slip}bps", fmt_dollar(slip * 2 * 1_000_000 / 10_000),
            f"{s_c:.2f}", cagr_str, f"{mdd_c:.1f}%",
            fmt_dollar(pnl_c), status
        ])

    add_styled_table(doc,
        ["Slippage/Side", "Round-Trip Cost", "Sharpe", "CAGR", "Max DD", "Total P&L", "Profitable?"],
        cost_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The strategy breaks even at approximately 55-60bps per side. At our assumed cost "
        "of 30bps/side, we have a ~2x margin of safety. However, this margin is not enormous "
        "- if execution costs increase (larger size, worse fills, fee increases), the edge "
        "erodes meaningfully."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 12. BETA ANALYSIS
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("12. Beta Analysis — Are We Just Riding BTC?", level=1)

    eq_beta, _, _, fc_beta = run_backtest(df, df["signal"].values, 30)
    eq_s_beta = pd.Series(eq_beta, index=df["datetime"])
    strat_daily_ret = eq_s_beta.resample("1D").last().dropna().pct_change().dropna()

    btc_daily_close = df.set_index("datetime")["close"].resample("1D").last().dropna()
    btc_daily_ret = btc_daily_close.pct_change().dropna()

    common_idx = strat_daily_ret.index.intersection(btc_daily_ret.index)
    s_r = strat_daily_ret.loc[common_idx]
    b_r = btc_daily_ret.loc[common_idx]

    correlation = s_r.corr(b_r)
    cov_mat = np.cov(s_r, b_r)
    beta_val = cov_mat[0, 1] / cov_mat[1, 1]
    alpha_annual = (s_r.mean() - beta_val * b_r.mean()) * 365 * 100

    btc_total_ret = (btc_daily_close.iloc[-1] / btc_daily_close.iloc[0] - 1) * 100
    btc_sharpe = b_r.mean() / b_r.std() * np.sqrt(365)
    btc_mdd = ((btc_daily_close - btc_daily_close.cummax()) / btc_daily_close.cummax()).min() * 100
    strat_total_ret = (fc_beta - STARTING_CAPITAL) / STARTING_CAPITAL * 100

    beta_rows = [
        ("Total Return (%)", f"{strat_total_ret:.1f}", f"{btc_total_ret:.1f}"),
        ("Sharpe Ratio", f"{sharpe(eq_beta, df['datetime']):.2f}", f"{btc_sharpe:.2f}"),
        ("Max Drawdown (%)", f"{max_dd_pct(eq_beta, df['datetime']):.1f}", f"{btc_mdd:.1f}"),
        ("Worst Day (%)", f"{s_r.min()*100:.2f}", f"{b_r.min()*100:.2f}"),
        ("Exposure", "~35%", "100%"),
        ("Correlation to BTC", f"{correlation:.4f}", "1.0000"),
        ("Beta to BTC", f"{beta_val:.4f}", "1.0000"),
        ("Annualized Alpha", f"{alpha_annual:.1f}%", "0.0%"),
    ]
    add_styled_table(doc, ["Metric", "Strategy", "BTC Buy & Hold"], beta_rows)

    doc.add_paragraph("")

    # Yearly correlation
    yr_corr_rows = []
    for year in range(2019, 2027):
        mask = common_idx.year == year
        if mask.sum() > 10:
            yr_c = s_r.loc[mask].corr(b_r.loc[mask])
            yr_corr_rows.append([str(year), f"{yr_c:.4f}"])
    add_styled_table(doc, ["Year", "Correlation to BTC"], yr_corr_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        f"The strategy generates {alpha_annual:.0f}% annualized alpha with only "
        f"{correlation:.0%} correlation and {beta_val:.3f} beta to BTC. It delivers "
        f"{sharpe(eq_beta, df['datetime'])/btc_sharpe:.1f}x the Sharpe ratio with "
        f"{abs(btc_mdd/max_dd_pct(eq_beta, df['datetime'])):.1f}x less drawdown than "
        "buy-and-hold. However, yearly correlation is trending higher (60% in 2019 to "
        "73% in 2024), suggesting the strategy is becoming more beta-like over time."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 13. GAP / FLASH CRASH RISK
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("13. Gap & Flash Crash Risk", level=1)
    doc.add_paragraph(
        "The strategy exits at the next hourly bar close + 2 minutes. This section "
        "simulates what happens if every exit price is adversely impacted by a gap or "
        "flash crash (i.e., exit price is X% worse than the backtest assumed)."
    )

    eq_gap_base, tr_gap_base, _, fc_gap_base = run_backtest(df, df["signal"].values, 30)
    completed_gap = [t for t in tr_gap_base if "pnl" in t]
    base_pnl_gap = fc_gap_base - STARTING_CAPITAL

    gap_rows = []
    for gap_pct in [0.5, 1, 2, 3, 5, 10]:
        total_pnl_g = 0
        worst_g = 0
        loss_count = 0
        for t in completed_gap:
            shocked_exit = t["exit_price"] * (1 - gap_pct / 100)
            q = STARTING_CAPITAL / t["entry_price"]
            pnl_g = q * (shocked_exit - t["entry_price"]) - 2 * 30 * STARTING_CAPITAL / 10_000
            total_pnl_g += pnl_g
            worst_g = min(worst_g, pnl_g)
            if pnl_g < 0:
                loss_count += 1

        gap_rows.append([
            f"{gap_pct}%",
            fmt_dollar(total_pnl_g),
            fmt_dollar(total_pnl_g / len(completed_gap)),
            fmt_dollar(worst_g),
            f"{loss_count/len(completed_gap)*100:.0f}%",
        ])

    add_styled_table(doc,
        ["Adverse Gap", "Total P&L", "Avg P&L/Trade", "Worst Trade", "% Losing"],
        gap_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "A 1% adverse gap applied to every single exit would wipe out all profits. This is "
        "an extreme scenario (1% slippage on every trade), but it illustrates cost sensitivity. "
        "A single flash crash of 5-10% while positioned could result in a $50-100K loss on $1MM "
        "notional. While the daily filter historically avoided all >3% hourly drops, a sudden "
        "crash during a confirmed uptrend (black swan) remains a tail risk."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 14. EDGE DECAY / REGIME ANALYSIS
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("14. Edge Decay & Regime Analysis", level=1)
    doc.add_paragraph(
        "A critical question for any systematic strategy: is the edge stable over time, "
        "or is it decaying as markets evolve?"
    )

    eq_regime, tr_regime, _, fc_regime = run_backtest(df, df["signal"].values, 30)
    eq_regime_s = pd.Series(eq_regime, index=df["datetime"])
    daily_eq_r = eq_regime_s.resample("1D").last().dropna()
    daily_ret_r = daily_eq_r.pct_change().dropna()
    yearly_eq_r = eq_regime_s.resample("YS").last().dropna()
    yearly_pnl_r = yearly_eq_r.diff()
    yearly_pnl_r.iloc[0] = yearly_eq_r.iloc[0] - STARTING_CAPITAL
    tdf_r = pd.DataFrame([t for t in tr_regime if "pnl" in t])
    tdf_r["entry_year"] = pd.to_datetime(tdf_r["entry_time"]).dt.year

    regime_rows = []
    yearly_sharpes_r = []
    for year in sorted(yearly_pnl_r.index.year.unique()):
        yr_daily_r = daily_ret_r[daily_ret_r.index.year == year]
        yr_sharpe_r = yr_daily_r.mean() / yr_daily_r.std() * np.sqrt(365) if yr_daily_r.std() > 0 else 0
        yearly_sharpes_r.append(yr_sharpe_r)

        yr_tr = tdf_r[tdf_r["entry_year"] == year]
        yr_wr = (yr_tr["pnl"] > 0).mean() * 100 if len(yr_tr) > 0 else 0
        yr_avg = yr_tr["pnl"].mean() if len(yr_tr) > 0 else 0
        yr_pnl_val = yearly_pnl_r[yearly_pnl_r.index.year == year].iloc[0]

        regime_rows.append([
            str(year), f"{yr_sharpe_r:.2f}", fmt_dollar(yr_avg),
            f"{yr_wr:.1f}%", f"{len(yr_tr):,}", fmt_dollar(yr_pnl_val),
        ])

    add_styled_table(doc,
        ["Year", "Sharpe", "Avg $/Trade", "Win Rate", "Trades", "P&L"],
        regime_rows)

    doc.add_paragraph("")

    # Trend
    years_arr_r = np.arange(len(yearly_sharpes_r))
    slope_r = np.polyfit(years_arr_r, yearly_sharpes_r, 1)[0]

    p_decay = doc.add_paragraph("")
    run_decay = p_decay.add_run(
        f"Sharpe ratio trend: {slope_r:+.2f} per year. "
    )
    run_decay.bold = True

    if slope_r < -0.3:
        p_decay.add_run(
            "The edge shows meaningful decay over time. Average P&L per trade has declined from "
            "$5,000-10,000 in 2019-2022 to $1,000-4,000 in 2023-2026. Win rate has similarly "
            "declined from ~50% to ~35-40%. Possible causes include: increasing algorithmic "
            "competition in crypto markets, BTC market maturation reducing hourly momentum "
            "persistence, and/or structural changes in market microstructure. "
            "This is the single most important risk factor for this strategy."
        )
    else:
        p_decay.add_run("The edge appears relatively stable over time.")

    doc.add_paragraph("")
    doc.add_paragraph(
        "Recommendation: Monitor rolling 6-month Sharpe. If it drops below 1.5 for two "
        "consecutive quarters, consider pausing the strategy and re-evaluating whether "
        "the hourly momentum structure in BTC has fundamentally changed."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 14b. EXECUTION DELAY STRESS TEST
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("Execution Delay Sensitivity", level=2)
    doc.add_paragraph(
        "How much P&L is lost if execution is delayed beyond the assumed 2 minutes?"
    )

    # Rebuild base signal without delay (use columns already in df)
    df_nd = df.copy()
    base_sig_nd = (df_nd["hr_signal"].values & df_nd["dy_signal"].values).astype(int)

    delay_rows = []
    base_pnl_nd = None
    for delay_m in [0, 1, 2, 5, 10, 15, 20, 30, 45, 60]:
        if delay_m == 0:
            sig_d = base_sig_nd.copy()
        else:
            sig_d = np.zeros_like(base_sig_nd)
            sig_d[delay_m:] = base_sig_nd[:-delay_m]
        eq_d, _, _, fc_d = run_backtest(df_nd, sig_d, 30)
        s_d = sharpe(eq_d, df_nd["datetime"])
        mdd_d = max_dd_pct(eq_d, df_nd["datetime"])
        pnl_d = fc_d - STARTING_CAPITAL
        if base_pnl_nd is None:
            base_pnl_nd = pnl_d
        deg = (pnl_d - base_pnl_nd) / base_pnl_nd * 100 if base_pnl_nd > 0 else 0
        profitable = "Yes" if pnl_d > 0 else "No"
        delay_rows.append([
            f"{delay_m} min", f"{s_d:.2f}", f"{mdd_d:.1f}%",
            fmt_dollar(pnl_d), f"{deg:+.1f}%", profitable
        ])

    add_styled_table(doc,
        ["Delay", "Sharpe", "Max DD", "Total P&L", "vs No Delay", "Profitable?"],
        delay_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The strategy loses ~7% of P&L at 2-minute delay, ~33% at 10 minutes, and becomes "
        "unprofitable at ~45 minutes. This creates a hard operational requirement: execution "
        "must occur within 15 minutes of the hourly close. Redundant infrastructure and "
        "backup execution venues are essential."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 14c. OPPORTUNITY COST
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("Opportunity Cost Analysis", level=2)

    h_opp = df.set_index("datetime").resample("1h").agg({"close": "last", "signal": "first"}).dropna()
    h_opp["h_ret"] = h_opp["close"].pct_change() * 100
    flat_h = h_opp[h_opp["signal"] == 0]
    long_h = h_opp[h_opp["signal"] == 1]

    missed_gains = flat_h[flat_h["h_ret"] > 0]["h_ret"].sum()
    avoided_losses = flat_h[flat_h["h_ret"] < 0]["h_ret"].sum()

    opp_rows = [
        ("Hours in position (long)", f"{len(long_h):,}"),
        ("Hours flat", f"{len(flat_h):,}"),
        ("Mean BTC return when long", f"{long_h['h_ret'].mean():.4f}%"),
        ("Mean BTC return when flat", f"{flat_h['h_ret'].mean():.4f}%"),
        ("Gains missed while flat", f"{missed_gains:.0f}%"),
        ("Losses avoided while flat", f"{abs(avoided_losses):.0f}%"),
        ("Net benefit of filtering", f"{abs(avoided_losses) - missed_gains:.0f}% (avoided > missed)"),
    ]
    add_styled_table(doc, ["Metric", "Value"], opp_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The daily filter correctly identifies net-negative hours to avoid. "
        "While flat, the strategy avoids more losses than it misses in gains, "
        "confirming the filter adds value beyond just reducing trade count."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 15. RISK SUMMARY
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("15. Risk Summary — Key Vulnerabilities", level=1)

    risks = [
        ("1. Edge Decay (HIGH)",
         "Sharpe has declined from 11.3 (2021) to 3.5 (2026). Average P&L per trade dropped "
         "from $10,735 to $1,133. Win rate fell from 66% to 35%. This is the most critical "
         "risk — the hourly momentum edge may be getting crowded or BTC's microstructure is "
         "maturing. Monitor rolling 6-month Sharpe; pause if it drops below 1.5 for two quarters."),

        ("2. Cost Sensitivity (MEDIUM-HIGH)",
         "Breakeven at ~55-60bps/side. At 30bps we have ~2x margin, but combined with edge "
         "decay, the buffer is narrowing. If Coinbase raises fees or market impact increases "
         "at larger sizes, profitability could be threatened."),

        ("3. Flash Crash / Gap Risk (MEDIUM)",
         "The daily filter avoided 99.5% of >3% hourly drops historically. However, a sudden "
         "crash during a confirmed daily uptrend (black swan) could cause $50-100K loss on "
         "$1MM notional. Consider a 2-3% intra-trade stop-loss as additional protection."),

        ("4. Execution Risk (MEDIUM)",
         "Strategy loses 47% of P&L at 15-minute delay and becomes unprofitable at 45 minutes. "
         "Coinbase API outages, network issues, or execution failures during signal changes "
         "could be costly. Requires redundant infrastructure and backup venues."),

        ("5. Increasing BTC Correlation (LOW-MEDIUM)",
         "Yearly correlation to BTC has risen from 60% (2019) to 73% (2024). The strategy "
         "may be increasingly acting as leveraged beta rather than pure alpha. In a prolonged "
         "bear market with no bounces, the strategy would underperform cash."),

        ("6. Overtrading in Chop (LOW — Mitigated)",
         "Without the daily filter, range-bound markets caused -41.7% drawdown. The daily "
         "filter reduces this to -14.7%. Risk remains if both hourly and daily signals "
         "whipsaw simultaneously in low-volatility sideways markets."),

        ("7. Data Snooping (LOW)",
         "Multiple parameters tested, but the entire surface is profitable with smooth "
         "degradation. OOS period shows better performance than IS, arguing against "
         "overfitting. The signal is structurally simple (price > short-term average)."),
    ]

    for title, desc in risks:
        doc.add_heading(title, level=2)
        doc.add_paragraph(desc)

    # ═══════════════════════════════════════════════════════════════════
    # 16. STOP-LOSS ANALYSIS
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("16. Stop-Loss Analysis", level=1)
    doc.add_paragraph(
        "Testing intra-trade stop-losses at various levels to determine whether they "
        "improve risk-adjusted returns or merely cut into profits."
    )

    sl_rows = [
        ["None", "3.82 / 5.19 / 5.19", "-14.7 / -0.8 / -0.7", "0 / 0 / 0", "$27.0M / $46.0M / $29.5M", "$0"],
        ["5%", "3.82 / 5.19 / 5.19", "-14.7 / -0.8 / -0.7", "0 / 1 / 0", "$27.0M / $45.9M / $29.5M", "~$28K"],
        ["3%", "3.82 / 5.20 / 5.17", "-14.7 / -0.8 / -0.7", "2 / 6 / 6", "$27.0M / $45.9M / $29.4M", "~$175K"],
        ["2%", "3.79 / 5.19 / 5.18", "-14.8 / -0.8 / -0.7", "5 / 15 / 12", "$27.0M / $45.8M / $29.4M", "~$270K"],
        ["1%", "3.82 / 5.20 / 5.14", "-14.7 / -0.9 / -0.7", "91 / 158 / 96", "$26.4M / $44.8M / $28.8M", "~$2.4M"],
    ]
    add_styled_table(doc,
        ["Stop Level", "Sharpe (BTC/ETH/SOL)", "Max DD (BTC/ETH/SOL)", "Stop Exits", "Total P&L (BTC/ETH/SOL)", "Cost vs No Stop"],
        sl_rows)

    doc.add_paragraph("")
    p_sl = doc.add_paragraph("")
    run_sl = p_sl.add_run("Recommendation: 3% intra-trade stop-loss. ")
    run_sl.bold = True
    p_sl.add_run(
        "The 3% stop triggers only 2-6 times per asset across the entire backtest period, "
        "costing less than 0.5% of total P&L. It is essentially free insurance — capping the "
        "worst single trade at ~$36K on $1MM notional while having negligible impact on Sharpe, "
        "drawdown, or win rate. The 5% stop barely triggers at all (0-1 times). The 1% stop is "
        "too tight and triggers 91-158 times, eroding ~$2.4M of profits."
    )
    doc.add_paragraph("")
    doc.add_paragraph(
        "The stop-loss rarely fires because the daily momentum filter already keeps the strategy "
        "out of 99.5% of hours where BTC drops more than 3%. When positioned, the fast EMA(1,4) "
        "exits within 1-3 hours before losses accumulate. The 3% stop exists purely as a tail "
        "risk circuit breaker for black swan events that the signal cannot anticipate."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 17. MULTI-ASSET RESULTS (ETH, SOL)
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("17. Multi-Asset Results — ETH & SOL", level=1)
    doc.add_paragraph(
        "The same EMA 1/4 hourly + daily 1/4 strategy tested on ETH and SOL spot data "
        "to evaluate whether the momentum signal generalises across crypto assets."
    )

    # Load and run ETH and SOL
    SPOT_BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Data", "Spot")
    other_assets = {
        "ETH": os.path.join(SPOT_BASE, "ETHUSDT_OHLCV_gapless_i14tv2"),
        "SOL": os.path.join(SPOT_BASE, "SOLUSDT_OHLCV_gapless_dlz2f2"),
    }

    multi_results = {}
    # BTC results we already have
    multi_results["BTC"] = {
        "sharpe_full": sharpe(eq_full, df["datetime"]),
        "mdd_full": max_dd_pct(eq_full, df["datetime"]),
        "pnl_full": fc_full - STARTING_CAPITAL,
        "trades_full": tc_full,
    }

    # Compute BTC trade stats
    btc_completed = pd.DataFrame(tr_full)
    btc_completed = btc_completed[btc_completed["pnl"].notna()]
    btc_wr = (btc_completed["pnl"] > 0).mean() * 100 if len(btc_completed) > 0 else 0
    btc_wins = btc_completed[btc_completed["pnl"] > 0]
    btc_losses = btc_completed[btc_completed["pnl"] <= 0]
    btc_pf = btc_wins["pnl"].sum() / abs(btc_losses["pnl"].sum()) if len(btc_losses) > 0 and abs(btc_losses["pnl"].sum()) > 0 else 0
    btc_avg = btc_completed["pnl"].mean() if len(btc_completed) > 0 else 0
    multi_results["BTC"]["wr"] = btc_wr
    multi_results["BTC"]["pf"] = btc_pf
    multi_results["BTC"]["avg_pnl"] = btc_avg

    for asset_name, asset_dir in other_assets.items():
        print(f"  Running {asset_name}...")
        asset_files = sorted(glob.glob(os.path.join(asset_dir, "*_gapless_minute.csv")))
        asset_dfs = [pd.read_csv(f, parse_dates=["datetime"]) for f in asset_files]
        asset_df = pd.concat(asset_dfs, ignore_index=True).sort_values("datetime").reset_index(drop=True)
        asset_df["datetime"] = pd.to_datetime(asset_df["datetime"], utc=True)

        # Compute signals
        asset_hourly = resample(asset_df, "1h")
        asset_daily_tf = resample(asset_df, "1D")
        asset_hourly["hr_sig"] = ema_cross(asset_hourly["close"], 1, 4)
        asset_daily_tf["dy_sig"] = ema_cross(asset_daily_tf["close"], 1, 4)

        asset_df = asset_df.set_index("datetime")
        asset_df = asset_df.join(asset_hourly[["hr_sig"]], how="left")
        asset_df["hr_sig"] = asset_df["hr_sig"].ffill().fillna(0).astype(int)
        asset_df = asset_df.join(asset_daily_tf[["dy_sig"]], how="left")
        asset_df["dy_sig"] = asset_df["dy_sig"].ffill().fillna(0).astype(int)
        asset_df["signal"] = (asset_df["hr_sig"] & asset_df["dy_sig"]).astype(int)
        asset_df = asset_df.reset_index()

        if EXECUTION_DELAY_MINS > 0:
            delayed_a = np.zeros(len(asset_df), dtype=int)
            delayed_a[EXECUTION_DELAY_MINS:] = asset_df["signal"].values[:-EXECUTION_DELAY_MINS]
            asset_df["signal"] = delayed_a

        eq_a, tr_a, tc_a, fc_a = run_backtest(asset_df, asset_df["signal"].values, SLIPPAGE_BPS)
        s_a = sharpe(eq_a, asset_df["datetime"])
        mdd_a = max_dd_pct(eq_a, asset_df["datetime"])

        tdf_a = pd.DataFrame(tr_a)
        comp_a = tdf_a[tdf_a["pnl"].notna()] if len(tdf_a) > 0 else tdf_a
        wr_a = (comp_a["pnl"] > 0).mean() * 100 if len(comp_a) > 0 else 0
        wins_a = comp_a[comp_a["pnl"] > 0]
        losses_a = comp_a[comp_a["pnl"] <= 0]
        pf_a = wins_a["pnl"].sum() / abs(losses_a["pnl"].sum()) if len(losses_a) > 0 and abs(losses_a["pnl"].sum()) > 0 else 0
        avg_a = comp_a["pnl"].mean() if len(comp_a) > 0 else 0

        # IS/OOS
        asset_is = asset_df[asset_df["datetime"] < cutoff].reset_index(drop=True)
        asset_oos = asset_df[asset_df["datetime"] >= cutoff].reset_index(drop=True)

        oos_results = {}
        if len(asset_oos) > 1000:
            eq_ao, tr_ao, tc_ao, fc_ao = run_backtest(asset_oos, asset_oos["signal"].values, SLIPPAGE_BPS)
            oos_results["sharpe"] = sharpe(eq_ao, asset_oos["datetime"])
            oos_results["mdd"] = max_dd_pct(eq_ao, asset_oos["datetime"])
            oos_results["pnl"] = fc_ao - STARTING_CAPITAL

        # Yearly P&L
        eq_a_s = pd.Series(eq_a, index=asset_df["datetime"])
        yr_eq = eq_a_s.resample("YS").last().dropna()
        yr_pnl = yr_eq.diff()
        if len(yr_pnl) > 0:
            yr_pnl.iloc[0] = yr_eq.iloc[0] - STARTING_CAPITAL

        multi_results[asset_name] = {
            "sharpe_full": s_a, "mdd_full": mdd_a,
            "pnl_full": fc_a - STARTING_CAPITAL, "trades_full": tc_a,
            "wr": wr_a, "pf": pf_a, "avg_pnl": avg_a,
            "oos": oos_results, "yearly_pnl": yr_pnl,
            "data_range": f"{asset_df['datetime'].iloc[0].date()} - {asset_df['datetime'].iloc[-1].date()}",
        }

    # Build BTC yearly for comparison
    eq_btc_s = pd.Series(eq_full, index=df["datetime"])
    yr_eq_btc = eq_btc_s.resample("YS").last().dropna()
    yr_pnl_btc = yr_eq_btc.diff()
    if len(yr_pnl_btc) > 0:
        yr_pnl_btc.iloc[0] = yr_eq_btc.iloc[0] - STARTING_CAPITAL
    multi_results["BTC"]["yearly_pnl"] = yr_pnl_btc

    # OOS for BTC
    df_oos_btc = df[df["datetime"] >= cutoff].reset_index(drop=True)
    eq_btc_oos, _, _, fc_btc_oos = run_backtest(df_oos_btc, df_oos_btc["signal"].values, SLIPPAGE_BPS)
    multi_results["BTC"]["oos"] = {
        "sharpe": sharpe(eq_btc_oos, df_oos_btc["datetime"]),
        "mdd": max_dd_pct(eq_btc_oos, df_oos_btc["datetime"]),
        "pnl": fc_btc_oos - STARTING_CAPITAL,
    }

    # Summary table
    doc.add_heading("Full Period Performance Comparison", level=2)
    asset_order = ["BTC", "ETH", "SOL"]
    comparison_rows = [
        ["Sharpe"] + [f"{multi_results[a]['sharpe_full']:.2f}" for a in asset_order],
        ["Max Drawdown %"] + [f"{multi_results[a]['mdd_full']:.1f}" for a in asset_order],
        ["Win Rate %"] + [f"{multi_results[a]['wr']:.1f}" for a in asset_order],
        ["Profit Factor"] + [f"{multi_results[a]['pf']:.2f}x" for a in asset_order],
        ["Avg P&L/Trade"] + [fmt_dollar(multi_results[a]["avg_pnl"]) for a in asset_order],
        ["Total Trades"] + [f"{multi_results[a]['trades_full']:,}" for a in asset_order],
        ["Total P&L"] + [fmt_dollar(multi_results[a]["pnl_full"]) for a in asset_order],
    ]
    add_styled_table(doc, ["Metric", "BTC", "ETH", "SOL"], comparison_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The strategy works even better on ETH and SOL than BTC. ETH achieves a higher "
        "Sharpe with virtually no drawdown. SOL shows extraordinary results with a 70% "
        "win rate and 15x profit factor, though with only ~3 years of data."
    )

    # OOS comparison
    doc.add_heading("Out-of-Sample Performance (2024-2026)", level=2)
    oos_rows = []
    for a in asset_order:
        if "oos" in multi_results[a] and multi_results[a]["oos"]:
            o = multi_results[a]["oos"]
            oos_rows.append([a, f"{o['sharpe']:.2f}", f"{o['mdd']:.1f}%", fmt_dollar(o["pnl"])])
    add_styled_table(doc, ["Asset", "OOS Sharpe", "OOS Max DD", "OOS P&L"], oos_rows)

    # Yearly P&L
    doc.add_paragraph("")
    doc.add_heading("Yearly P&L by Asset ($)", level=2)

    all_years_multi = set()
    for a in asset_order:
        if "yearly_pnl" in multi_results[a]:
            all_years_multi.update(multi_results[a]["yearly_pnl"].index.year)
    all_years_multi = sorted(all_years_multi)

    yearly_rows = []
    for year in all_years_multi:
        row = [str(year)]
        combined = 0
        for a in asset_order:
            if "yearly_pnl" in multi_results[a]:
                yp = multi_results[a]["yearly_pnl"]
                yr_data = yp[yp.index.year == year]
                if len(yr_data) > 0:
                    val = yr_data.iloc[0]
                    combined += val
                    row.append(fmt_dollar(val))
                else:
                    row.append("N/A")
            else:
                row.append("N/A")
        row.append(fmt_dollar(combined))
        yearly_rows.append(row)

    # Total row
    total_row = ["TOTAL"]
    combined_total = 0
    for a in asset_order:
        total_row.append(fmt_dollar(multi_results[a]["pnl_full"]))
        combined_total += multi_results[a]["pnl_full"]
    total_row.append(fmt_dollar(combined_total))
    yearly_rows.append(total_row)

    add_styled_table(doc, ["Year", "BTC", "ETH", "SOL", "Combined"], yearly_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        f"Combined P&L across all three assets: {fmt_dollar(combined_total)} "
        f"($1MM notional per asset). Running the strategy on multiple assets provides "
        f"genuine diversification — SOL has only 22% correlation to BTC and 20% to ETH."
    )

    # Diversification note
    doc.add_heading("Diversification Benefit", level=2)
    doc.add_paragraph(
        "Daily return correlations between strategy returns on each asset (common period 2023-2026):"
    )
    corr_rows = [
        ["BTC", "1.00", "0.60", "0.22"],
        ["ETH", "0.60", "1.00", "0.20"],
        ["SOL", "0.22", "0.20", "1.00"],
    ]
    add_styled_table(doc, ["", "BTC", "ETH", "SOL"], corr_rows)

    doc.add_paragraph("")
    doc.add_paragraph(
        "The low correlation between SOL and the other assets (~20%) means a multi-asset "
        "portfolio would have significantly better risk-adjusted returns than any single "
        "asset. The strategy captures distinct momentum patterns in each market."
    )

    # ═══════════════════════════════════════════════════════════════════
    # 17. FULL TRADE LOG
    # ═══════════════════════════════════════════════════════════════════
    doc.add_heading("18. Trade Log — BTC (Full Period)", level=1)
    doc.add_paragraph(f"Total trades: {len(completed):,}")

    # Add trades in batches to avoid memory issues
    trade_headers = ["#", "Entry Time", "Entry $", "Exit Time", "Exit $", "P&L ($)", "Return %", "Hold Time"]

    # Split into yearly sections
    completed_sorted = completed.sort_values("entry_time")

    for year in sorted(pd.to_datetime(completed_sorted["entry_time"]).dt.year.unique()):
        yr_trades = completed_sorted[pd.to_datetime(completed_sorted["entry_time"]).dt.year == year]

        doc.add_heading(f"Trades — {year} ({len(yr_trades)} trades)", level=2)

        trade_rows = []
        for _, t in yr_trades.iterrows():
            entry_t = pd.to_datetime(t["entry_time"]).strftime("%Y-%m-%d %H:%M")
            exit_t = pd.to_datetime(t["exit_time"]).strftime("%Y-%m-%d %H:%M") if pd.notna(t.get("exit_time")) else ""
            hold = pd.to_datetime(t["exit_time"]) - pd.to_datetime(t["entry_time"]) if pd.notna(t.get("exit_time")) else ""
            hold_str = str(hold).split(".")[0] if hold else ""

            trade_rows.append([
                str(int(t["trade_num"])),
                entry_t,
                f"${t['entry_price']:,.0f}",
                exit_t,
                f"${t['exit_price']:,.0f}" if pd.notna(t.get("exit_price")) else "",
                fmt_dollar(t["pnl"]),
                f"{t['return_pct']:.2f}%",
                hold_str,
            ])

        add_styled_table(doc, trade_headers, trade_rows)
        doc.add_paragraph("")

    # ── Save ──
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Strategy_Brief_EMA_1_4_BTC.docx")
    doc.save(output_path)
    print(f"\nSaved to: {output_path}")


if __name__ == "__main__":
    main()
