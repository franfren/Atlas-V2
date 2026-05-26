# Implementation Guide — 4H EMA 1/3 Momentum Strategy

## Overview

Build a production signal engine that trades BTC, ETH, and SOL spot on Coinbase. The strategy checks a 4-hour momentum signal and executes trades automatically.

---

## Strategy Logic

### Signal (checked every 4 hours at bar close + 2 minutes)

The strategy uses a single EMA crossover on 4-hour bars:

- **4h bars close at:** 00:00, 04:00, 08:00, 12:00, 16:00, 20:00 UTC
- **EMA(1)** = the 4h bar's close price (just the latest close)
- **EMA(3)** = 3-period exponential moving average of 4h closes

**If 4h close > EMA(3) → GO LONG (buy)**
**If 4h close ≤ EMA(3) → GO FLAT (sell any position)**

No daily filter needed — the 4h timeframe naturally smooths out the noise.

### EMA Formula

```
multiplier = 2 / (span + 1) = 2 / 4 = 0.5
EMA = close * multiplier + prev_EMA * (1 - multiplier)
```

For EMA(3): multiplier = 0.5. The EMA is heavily weighted to recent prices.

### Position Sizing

- Fixed notional per asset (configurable, default $1,000,000 per asset)
- Long only — no shorting
- 100% of allocation deployed when signal is ON

### Stop-Loss

- **3% intra-trade stop-loss** per position
- If the price drops 3% below entry price at any point, exit immediately
- Stop price = entry_price * 0.97
- Check every 5 minutes via stop-loss monitor (see below)

### Execution Timing

- Signal is computed at the **close of each 4h bar**
- Execution happens **1 minute after** bar close
- Check times: 00:01, 04:01, 08:01, 12:01, 16:01, 20:01 UTC
- **Critical:** execution must happen within 15 minutes of bar close
- If execution fails, retry immediately with alerts

---

## Assets

| Asset | Coinbase Product ID | Default Notional |
|-------|-------------------|-----------------|
| BTC | BTC-USD | $1,000,000 |
| ETH | ETH-USD | $1,000,000 |
| SOL | SOL-USD | $1,000,000 |

All three assets run independently with their own signal, position, and stop-loss.

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│                 CRON SCHEDULER                   │
│    Runs at 00:02, 04:02, 08:02, 12:02,          │
│            16:02, 20:02 UTC                      │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────┐
│              SIGNAL ENGINE                       │
│                                                  │
│  1. Fetch 4h candles (last 10) per asset         │
│  2. Compute EMA(3) on 4h closes                  │
│  3. Signal = close > EMA(3)                      │
│  4. Compare signal to current position           │
│  5. If signal changed → execute trade            │
│  6. Check stop-loss on open positions            │
│  7. Check performance gates                      │
│  8. Log everything                               │
│                                                  │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────┐
│            COINBASE ADVANCED TRADE API            │
│                                                  │
│  - GET /products/{id}/candles (4h bars)           │
│  - GET /products/{id} (current price)            │
│  - POST /orders (market buy/sell)                │
│  - GET /accounts (balances)                      │
│                                                  │
└─────────────────────────────────────────────────┘
```

### Stop-Loss Monitor (runs every 5 minutes)

A separate lightweight process that:
- Runs every 5 minutes via cron (`*/5 * * * *`)
- Checks current price for each open position
- If price is down 3%+ from entry → immediate market sell + CRITICAL alert
- Does NOT compute signals or enter trades — only exits

```bash
# Crontab entries
1 */4 * * * /usr/bin/python3 /path/to/signal_engine.py >> /path/to/signal_engine.log 2>&1
*/5 * * * * /usr/bin/python3 /path/to/stop_loss_monitor.py >> /path/to/signal_engine.log 2>&1
```

Note: `1 */4 * * *` runs at 00:01, 04:01, 08:01, 12:01, 16:01, 20:01 — exactly 1 minute after each 4h bar close.

---

## Coinbase API Details

### SDK
```bash
pip install coinbase-advanced-py
```

### Authentication (CDP API Key — recommended)
```python
from coinbase.rest import RESTClient

client = RESTClient(
    api_key="organizations/xxx/apiKeys/yyy",
    api_secret="-----BEGIN EC PRIVATE KEY-----\n..."
)
```

Create CDP API key at: https://portal.cdp.coinbase.com

### Key API Calls

**Fetch 4h candles:**
```python
candles = client.get_candles(
    product_id="BTC-USD",
    start=str(start_unix),
    end=str(end_unix),
    granularity="FOUR_HOUR"  # or construct from ONE_HOUR if FOUR_HOUR not available
)
# Returns newest first — reverse for chronological order
```

Note: If Coinbase doesn't support `FOUR_HOUR` granularity directly, fetch `ONE_HOUR` candles and aggregate into 4h bars by grouping every 4 consecutive hourly candles.

**Market buy (by USD amount):**
```python
import uuid
order = client.market_order_buy(
    client_order_id=str(uuid.uuid4()),
    product_id="BTC-USD",
    quote_size="1000000.00"
)
```

**Market sell (by quantity):**
```python
order = client.market_order_sell(
    client_order_id=str(uuid.uuid4()),
    product_id="BTC-USD",
    base_size="15.12345678"
)
```

### Rate Limits
- 10 requests/second for authenticated endpoints
- 8 orders/second

---

## Slippage Controls

### Pre-Trade Volume Check
- Fetch last 24 hours of hourly volume for the asset
- Calculate what % of average 4h volume our order represents
- **If participation > 2%, skip the entry** and alert
- Configuration: `MAX_PARTICIPATION_PCT = 2.0`

### Post-Trade Slippage Check (Two Tiers)
- After every fill, compare fill price to signal-time price
- **> 20bps:** WARNING alert (trade still executes)
- **> 40bps on ENTRY:** immediately reverse the trade (sell back), CRITICAL alert
- **> 40bps on EXIT:** trade completes (can't stay stuck), CRITICAL alert
- Log every trade's slippage to `trade_log.csv`
- Configuration: `SLIPPAGE_ALERT_BPS = 20`, `SLIPPAGE_HARD_LIMIT_BPS = 40`

---

## Performance Monitoring & Auto-Pause

### Auto-Pause Gates

| Gate | Threshold | Scope | Action |
|------|-----------|-------|--------|
| Rolling Sharpe | < 1.5 over 90 days | Portfolio-wide | Pause entire strategy |
| Consecutive Losses | > 10 per asset (backtest max was 6) | Per asset | Disable that asset only |
| Monthly Loss | > 5% of notional | Portfolio-wide | Pause entire strategy |
| Cumulative Drawdown | > 10% from peak P&L | Portfolio-wide | Pause entire strategy |

When a portfolio-level gate triggers:
1. Strategy sets `paused: true` in state file
2. Sends CRITICAL alert
3. All trading stops until manually reviewed

When an asset-level gate triggers (consecutive losses):
1. That asset is added to `disabled_assets` list
2. CRITICAL alert sent
3. Other assets continue trading normally
4. To re-enable: remove from `disabled_assets` in `signal_state.json`

---

## State File (signal_state.json)

```json
{
  "positions": {
    "BTC-USD": {
      "qty": 15.12345678,
      "entry_price": 66125.50,
      "entry_time": "2026-03-25T04:02:00+00:00",
      "order_id": "uuid-of-entry-order",
      "signal_price": 66100.00
    }
  },
  "starting_capital": 3000000,
  "cumulative_pnl": 150000,
  "peak_pnl": 180000,
  "monthly_pnl": {"2026-03": 25000},
  "consecutive_losses": {"BTC-USD": 0, "ETH-USD": 2, "SOL-USD": 0},
  "disabled_assets": [],
  "trade_history": [],
  "last_run": "2026-03-25T04:02:05+00:00",
  "total_trades": 47,
  "paused": false,
  "pause_reason": null
}
```

---

## Alerting

Set webhook URL: `export ALERT_WEBHOOK_URL="https://hooks.slack.com/services/..."`

### Alert Levels

| Level | When | Examples |
|-------|------|---------|
| **INFO** | Normal trade activity | Entry/exit executed, profitable trade closed |
| **WARNING** | Attention needed | Stop-loss triggered, high slippage (>20bps), entry skipped, losing trade |
| **CRITICAL** | Immediate action | Strategy auto-paused, execution failure, slippage >40bps, asset disabled |

---

## Risk Controls Summary

| Control | Value | Action |
|---------|-------|--------|
| Intra-trade stop-loss | 3% | Market sell via 5-min monitor |
| Max execution delay | 15 minutes | Alert if late |
| Volume participation limit | 2% of 4h volume | Skip entry, alert |
| Slippage alert | 20bps | WARNING alert |
| Slippage hard limit | 40bps | Reverse entry / CRITICAL alert on exit |
| Rolling Sharpe floor | 1.5 (90-day) | Auto-pause strategy |
| Max consecutive losses | 10 per asset | Disable that asset only |
| Max monthly loss | 5% of notional | Auto-pause strategy |
| Max drawdown from peak | 10% | Auto-pause strategy |

---

## Deployment

### Crontab Setup
```bash
# Signal engine — runs at 2 minutes past every 4th hour
1 */4 * * * /usr/bin/python3 /path/to/signal_engine.py >> /path/to/signal_engine.log 2>&1

# Stop-loss monitor — runs every 5 minutes
*/5 * * * * /usr/bin/python3 /path/to/stop_loss_monitor.py >> /path/to/signal_engine.log 2>&1
```

**Latency is not critical** — this is a 4-hour strategy. Any cloud VPS is fine. The key requirement is **reliability** (never miss a run), not speed.

---

## Testing Checklist

Before going live:

- [ ] Dry-run mode works (`python3 signal_engine.py --dry-run`)
- [ ] API authentication works (can fetch candles and balances)
- [ ] EMA(3) calculation matches: verify against manual calculation on 4h bars
- [ ] 4h bar aggregation is correct (if building from 1h candles)
- [ ] Market buy works with minimum size ($10-100)
- [ ] Market sell works with minimum size
- [ ] State file persists correctly across runs
- [ ] Stop-loss monitor triggers correctly (test with 0.01% stop on a small position)
- [ ] Volume check correctly blocks entry when participation is too high
- [ ] Slippage logging works in `trade_log.csv`
- [ ] Slippage alert fires at 20bps threshold
- [ ] Slippage hard reject fires at 40bps (entry reversed)
- [ ] Auto-pause triggers on consecutive losses (test with limit=2)
- [ ] Asset-level disable works (only disables that asset, others continue)
- [ ] Webhook alerts arrive in Slack/Discord
- [ ] Performance metrics update correctly in state file
- [ ] Pause/resume mechanism works
- [ ] Position reconciliation detects mismatches
- [ ] Run for 48-72 hours in paper-trade mode (log signals but don't execute)

---

## Reference Implementation

Working reference implementations are provided:
- `signal_engine.py` — main signal engine (update for 4h bars)
- `stop_loss_monitor.py` — 5-minute stop-loss companion

---

## Key Numbers for Context

| Metric | BTC | ETH | SOL |
|--------|-----|-----|-----|
| Backtest Sharpe | 5.81 | 6.18 | 5.50 |
| Backtest CAGR | 68.4% | 77.8% | 208.6% |
| Max Drawdown | -1.4% | -0.6% | -0.5% |
| Avg trades/year | ~380 | ~370 | ~360 |
| Avg hold time | ~8-12 hours | ~8-12 hours | ~8-12 hours |
| Win Rate | 70.9% | 81.3% | 87.8% |
| Profit Factor | 19.4x | 43.7x | 85.2x |
| Positive Months | 86/86 | 86/86 | 38/38 |
| Max Consecutive Losses | 6 | 6 | 5 |
| Cost assumption | 30bps/side (10bps fee + 20bps slippage) |
| Stop-loss | 3% (rarely triggers — backtest max loss ~1%) |
| Signal checks/day | 6 (every 4 hours) |
| 4h bar offset sensitive? | No — all offsets produce similar results |
