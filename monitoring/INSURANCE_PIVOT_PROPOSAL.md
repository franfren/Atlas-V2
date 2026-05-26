# Insurance Pivot Proposal — Tail-Hedge Overlay for the Long Book

**Date:** 2026-05-25
**Authors:** Folivavelez (IC chair), with Atlas research process
**Status:** PROPOSAL — pending IC §C vote

---

## Why we are pivoting

Across 14 distinct short-mechanism designs tested over 7 sessions (F8–F38, plus
the W7/W8 downgrades), **zero standalone short strategies have produced
positive expected returns in BTC at the daily timeframe.** The IC directive
from 2026-05-25 was explicit: *"Let's exhaust all chances of a shorting only
positive returning strategy. If we can't find one, then we'll switch to an
insurance based system instead."* The short hunt is now exhausted (see
`Learnings.md` direction-asymmetries section for the full taxonomy of failures
and `*INDEX.md` for the F-row roster).

The structural read of those 14 failures: BTC's positive drift, the lack of
clean "ceiling" mechanisms (unlike floor-mechanisms for longs), and the
post-IBIT regime shift mean that any signal-driven short is fighting both
drift and a moving distribution. We can stop searching.

This proposal reframes the same problem — *reduce left-tail risk in the long
book* — as **insurance**: we accept a known, bounded negative expected return
in exchange for left-tail protection. The evaluation metric changes from
standalone Sharpe to **drawdown reduction per unit of premium spent.**

---

## What "insurance" means in this context

An insurance overlay is a **defined-cost** position whose payoff is convex in
adverse moves of the underlying long book. The canonical instrument is a
rolling OTM put on BTC; alternatives include put spreads (caps the cost),
call-spread collars (offsets premium against give-up), and VIX-call overlays
(macro-vol proxy for crypto tail).

The defining differences vs. a short strategy:

| Property                  | Short strategy                  | Insurance overlay                |
|---------------------------|---------------------------------|----------------------------------|
| Expected return           | Must be ≥ 0                     | Expected to be **negative**      |
| Evaluation metric         | Sharpe, t-stat, hedge-alpha     | $ MDD reduction per $ premium    |
| Position duration         | Event-driven (mins–weeks)       | Always-on, rolled monthly        |
| Sizing decision           | Strategy-internal               | Set by book-level VaR target     |
| Failure mode              | Lose money & no protection      | Lose money but PROTECTED         |
| Approval gate             | Phase 1 + 2 + IC §C             | Cost-effectiveness ratio + IC §C |

The key conceptual shift: **the overlay is a cost line on the P&L, not a
strategy.** We accept that it bleeds in normal markets in exchange for being
loud in tail events.

---

## Three candidate designs to test (Phase 1)

All three would be backtested on Deribit DVOL/IV term-structure history
(2021-03-24 → today, ~5 years) using Black-Scholes pricing on observed IV.

### I1 — Rolling 1m 25-delta put

Buy a 1-month, 25-delta BTC put each month-end; close at the next month-end
(or roll). Sized to **2% of book NAV per month** as the premium cap.

- **Pros:** simple, deepest options liquidity at 1m tenor, well-understood
  Greeks profile.
- **Cons:** 25-delta is moderately rich on premium; daily-mark vega bleed will
  be lumpy.

### I2 — Rolling 3m 10-delta put

Buy a 3-month, 10-delta (far OTM) BTC put quarterly; close at expiry. Sized
to **3% of book NAV per quarter.**

- **Pros:** much cheaper per dollar of payoff (deep OTM); convexity stronger
  in true tail events.
- **Cons:** sample of "tail events" in the 5y window is small (n ≈ 3–4
  meaningful events); harder to size given lumpiness.

### I3 — Put spread collar

Buy 1m 25-delta put, sell 1m 50-delta call AND sell 1m 10-delta put. Net
premium target: **zero or small credit.**

- **Pros:** no carrying cost in normal markets (or small credit).
- **Cons:** caps the LONG-book upside via the short call; caps the protection
  via the short far put; the collar **only protects against moderate
  drawdowns, not true tails.** May not be appropriate for the actual risk
  we want to insure.

---

## Evaluation criteria (replaces standalone Sharpe gate)

For an insurance overlay to be approved at IC §C, it must:

1. **Cost discipline.** Annualized premium spend ≤ 5% of book NAV. Higher
   costs require explicit IC override.
2. **Protection effectiveness.** In the worst 5% of book drawdown days
   historically, the overlay must reduce daily P&L draw by at least 50% of
   the premium-equivalent. Formalized as `overlay_pnl_in_tail / annual_premium ≥ 10`.
3. **No-tail behavior is acceptable.** Overlay can return -100% of premium
   in calm periods; this is by design, not a failure.
4. **Combined Sharpe stability.** Long book + overlay 5y rolling-90d Sharpe
   must not degrade by more than 0.30 vs. naked book. (Catches overlays
   whose carry cost outweighs even moderate drawdown reduction.)
5. **Liquidity check.** Strikes used must have ≥ $5M open interest at
   selection time, on average across the backtest. Avoids fitting to thin
   instruments.

**Tier framework (analogous to short-strategy tiers):**

- **Tier A (deploy):** clears all five gates AND reduces book MaxDD by ≥ 25%
  across both the IS (2021-2024) and OOS (Nov-2024–present) subwindows.
- **Tier B (watchlist):** clears all five gates AND reduces MDD by ≥ 10%.
- **Tier C (shelve):** misses any cost-discipline or protection gate, OR
  combined Sharpe drops more than 0.30.

---

## Operational integration with current book

Currently A1 (BTC Combined OR) and A2 (Fear Flush) are approved, allocated
via ERC at ~50/50 weights. The insurance overlay would be a **third sleeve**
sized externally from ERC — its weight is set by the book-NAV VaR target,
not by inverse-vol contribution. Specifically:

- Overlay notional sized to: `target_tail_protection_pct × book_NAV / (worst_historical_1m_drawdown_pct)`.
  Default `target_tail_protection_pct = 30%` → recover 30% of a -50% tail.
- The overlay's daily P&L flows through to the consolidated portfolio P&L
  in `monitoring/PORTFOLIO_REPORT`, but its weight is not re-optimized by ERC.
- Premium expense recorded as a separate line item; reported as annualized
  drag on book Sharpe.

---

## Decision requested from IC

Vote on:
1. **Approve pivot in principle.** Cease standalone short-strategy testing;
   adopt insurance overlay as the next research workstream.
2. **Approve candidate set.** I1, I2, I3 to be Phase 1 tested under the
   evaluation criteria above.
3. **Approve evaluation framework.** Tier A/B/C definitions, cost discipline
   cap (5% annual), and book-VaR-based sizing.

If approved, the next deliverable is Phase 1 backtests of I1/I2/I3 against
5 years of Deribit IV term-structure history.

---

## Open questions for the IC

- **Cost cap.** Is 5% annual the right ceiling, or higher (say 8%) acceptable
  if it buys materially better tail protection?
- **Asset scope.** Should the overlay protect ONLY the BTC long sleeve, or
  the whole book? (A2 Fear Flush is BTC-overnight, so the answer is
  effectively "the whole book" today.)
- **Approval frequency.** Re-evaluate the overlay quarterly, semi-annually,
  or only when a regime gate trips?

Once the IC decides direction, we proceed to Phase 1 backtests.
