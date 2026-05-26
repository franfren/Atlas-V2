# Strategy Catalog — Short Briefs

One-paragraph summary of every strategy in the catalog. For the at-a-glance status table see `INDEX.md`. For full detail click into the individual brief file.

---

## APPROVED — deployed

> NOTE: Detailed metrics + summaries should be filled in from the deployed-brief docx files in the main directory. The 2-line stubs below capture status only.

### A1. BTC Overnight (Combined OR)
**Date deployed**: 2026-03
**Brief**: `BTC_Combined_OR_Brief.docx` — current/approved version. V4 (`BTC_Overnight_V4_Brief.docx`) is the immediately prior iteration with a single 2-4PM filter. V2/V3/Draft1 are earlier versions.

Mean-reversion strategy on BTC CME futures exploiting mechanical selling pressure from ETF Authorized Participants (APs) into the 4PM NYSE close. Spec: Mon-Thu only, signal fires when EITHER (9:30AM-4PM ET return < -0.5%) OR (2-4PM ET return < -0.5%) — the OR logic of the two windows; entry at 4:00 PM ET close, exit at 6:30 PM ET (2.5h hold); 1.5x leverage; 3 bps/leg cost. ~91 trades/yr (43% of Mon-Thu days fire). Combined OR fires on ~14% more days than V4's single-window filter, capturing both broad-based session-down days and afternoon-specific selloffs. 7.1-year backtest: t-stat 3.23, 70% positive months.

### A2. Fear Flush
**Date deployed**: 2026-05-19
**Brief**: `Fear_Flush_v2_Strategy_Brief.docx` (v2 supersedes the v1 brief)

Vol-spike mean-reversion on BTC — enters long after capitulation-style intraday vol events and exits as IV / price normalize.

---

## WATCHLIST — passed prelim but not yet deployed; eligible for re-eval

### W1. Uncertainty Lift
**Asset**: ETH / NatGas (cross-asset pre-event IV lift)
**Date added**: _TBD_
**Brief**: `Uncertainty_Lift_Strategy_Brief.docx`

Pre-event implied-vol lift strategy — captures the systematic rise in IV ahead of known event windows. Tested on ETH and NatGas. Currently on watchlist pending decision on deployment.

### W2. Basis Momentum (D1) — watchlist, deployment flag removed 2026-05-20

**Asset**: BTC futures basis (term-premium momentum), with ETH cross-asset (re-audited 2026-05-20)
**Date added**: 2026-05-19
**BTC IS Sharpe (post-audit)**: **+0.78** (extended, 4.32 yr) — was +1.06 pre-audit
**BTC OOS Sharpe (post-audit)**: **−1.41** — was −1.28 pre-audit
**ETH IS Sharpe §5b (post-audit)**: **+0.54** (2.95 yr), t=+0.95 — was +0.98 / t=+1.72 pre-audit. **Falls below ETH B&H (+0.66) and below the §5b ≥1.0 t-stat bar.**
**ETH OOS Sharpe (post-audit, new data point)**: **+1.10** (0.99 yr), CAGR +46%, MaxDD −4.5%, t=+1.20 — strongly beats ETH B&H (−0.20).
**Next review**: 2026-11-19

Momentum on the BTC futures-spot basis (term premium). Long BTC (or ETH) when basis trends up, exit when basis normalizes.

**2026-05-20 BTC lookahead audit — deployment flag removed.** Empirical check of Velo's daily timestamp convention (vs minute-bar BTC closes) confirmed the row labeled `T 00:00 UTC` contains the EOD-of-day-T snapshot, realized at `T+1 00:00 UTC`. D1 as originally coded reads `basis_z[t]` at the 18:00 UTC observation hour — a 6-hour same-day leak. The fix is `basis_z.shift(1)` (use yesterday's published row at 18:00 today). Audit results (basis_d1_lookahead_audit.py): BTC IS Sharpe +1.16 → **+0.78**, CAGR +67% → +37%, MaxDD −16% → −28%, t-stat +2.43 → +1.69. BTC OOS essentially unchanged (still −1.41). Option B (move execution to 00:00 UTC for fresher data) was tested and is **worse** than Option A — Sharpe +0.69 IS, MaxDD −45% — so the 18:00 obs hour is retained.

**2026-05-20 ETH §5b re-audit — mixed picture.** Same shift=1 audit applied to ETH (basis_d1_lookahead_audit_eth.py). The IS "STRONG EVIDENCE" claim **does not survive**: Sharpe drops +0.98 → +0.54 (now below ETH B&H +0.66, failing the §5b "beats B&H" bar), t-stat drops +1.72 → +0.95 (just below the §5b ≥1.0 cross-asset bar), MaxDD nearly doubles (−21% → −38%). However, **ETH OOS under the safe convention is strongly positive** — Sharpe +1.10, CAGR +46%, MaxDD only −4.5%, t-stat +1.20, beating ETH B&H (−0.20) by a wide margin. The OOS result is actually slightly better post-audit than pre-audit. Net read: cross-asset IS support weakens materially, but ETH OOS provides a new positive data point that partially supports the brief's "regime-specific OOS failure" hypothesis (BTC OOS bad regime, ETH OOS good regime — same period).

**Where this leaves D1.** Under honest accounting: BTC has weak-positive IS edge that fails OOS, ETH has weak-positive IS that PASSES OOS. The deployment case is genuinely mixed — neither "deploy on BTC" nor "deploy on ETH" cleanly emerges. Recommend keeping on watchlist with no inclusion flag; revisit at next review (2026-11-19) with additional OOS data and consider whether ETH-only inclusion is supportable.

**Brief**: `Basis_Momentum_D1_Brief.md` (audit banner added 2026-05-20)

### W3. Liquidation Reversal
**Asset**: BTC perp
**Date added**: 2026-05-19
**IS Sharpe**: +1.21
**OOS Sharpe**: -1.55 — failed Phase 2 strict ratio test
**Next review**: 2026-11-19

Contrarian long after large long-liquidation spike (z(long_liq) > 1.5 on 60-day rolling window), 5-day fixed hold. Passes 5 of 6 must-pass on IS only (t-stat short of HLZ). Full 4-year backtest is profitable: **+88.6% total return vs BTC B&H +65.0%, Sharpe 0.68 vs 0.39, MaxDD -25.8% vs -55.8%**, 28% time in market. The OOS failure is concentrated in 2026 YTD (5 months, 6 trades). Statistical test on OOS win-rate degradation: p=2.8% — suggestive of regime shift but not conclusive given small OOS sample. **§5b cross-asset (ETH, added 2026-05-19): mechanism replicates on ETH in-sample (IS Sharpe 0.54, t=1.04, sign-consistent with BTC); ETH ALSO went negative in the same OOS window — two assets failing synchronously is regime-shaped, not curve-fit-shaped.** **Not shelved** because the full-sample picture is genuinely profitable, the OOS sample is too small to be definitive, and the cross-asset evidence supports regime-driven (recoverable) failure over curve-fit failure.

**Brief**: `Liquidation_Reversal_BTC_Brief.md`

### W5. CFTC COT Leveraged-Money Positioning (Tier B — 2026-05-22 stability amendment)
**Asset**: BTC (mechanism is BTC-specific per §5b on ETH)
**Date added**: 2026-05-20
**Stability**: cube min Sharpe +0.50 (31% of base, positive across all 27 cells); **Bonferroni-PASS** at corrected bar 3.11 (achieved 4.22 — only watchlist strategy to clear Bonferroni)
**BTC IS Sharpe**: +1.60 (t=+4.22, strongest of session)
**BTC OOS Sharpe**: -1.44 (failed Phase 2 strict ratio test)
**ETH §5b**: FAILS (Sharpe -0.16, t=+0.24) — correctly narrows deployment to BTC-only
**§6b 1-week shift**: Sharpe drops +1.60 → +0.46 (signal short-lived, not data-leak — signal/PnL are different observables)
**Next review**: 2026-11-20

Contrarian on weekly CFTC TFF "Leveraged Money" (hedge funds, CTAs) net positioning in CME BTC futures. When net positioning hits |z|>1 on trailing 26-week window: fade the crowded side, hold 10 trading days. CFTC publication lag (Tuesday report → Friday T+3 publish) modeled explicitly. Cleared 6 of 8 must-pass on IS (MDD -35% just over 30% bar, H2/H1 0.75 just under 0.9). Strongest t-stat of any candidate this session and the only one to Bonferroni-pass (27 variants → bar 3.39; achieved 4.22). **The §5b ETH cross-asset (separately tested as NC6) cleanly fails** — CME ETH is ~7× smaller than CME BTC, the TradFi institutional flow signal is BTC-microstructure-specific. The OOS failure is harder to explain by regime alone (win-rate collapsed from 66% to 26%, very clean sign flip). Hypothesis: post-IBIT (Jan 2024), TradFi flow into BTC now goes through ETF creation/redemption baskets rather than CME futures, so CME positioning became a *follower* of spot rather than a *leader* — the mechanism the strategy captured was real but has been displaced by ETF flow.

**Brief**: `CFTC_COT_LevMoney_BTC_Brief.md`

### W6. CFTC Spread — Lev-Money minus Dealer (momentum) (Tier B — 2026-05-22 stability amendment)
**Asset**: BTC (single-asset hypothesis; mechanism is post-IBIT-emergent)
**Date added**: 2026-05-21
**Stability**: cube min Sharpe +0.27 (42% of base, positive across all 27 cells); Bonferroni FAIL at corrected bar 3.68 (achieved 1.79)
**BTC IS Sharpe**: +0.65 (t=+1.79, pre-IBIT-only window 2019-01 → 2023-12-31)
**Phase 2 OOS**: **DEFERRED** (not yet run — see provenance below)
**Next review**: 2027-05-21 (12 months out, post-IBIT data will have grown to ~36 months)

Spread signal in the same mechanism class as W5 (CFTC TFF positioning) but with a critical structural difference: instead of fading the absolute extreme of `lev_money` alone, take the **momentum** direction on the spread `(lev_money_net − dealer_net)` as % of OI. Hypothesis: post-IBIT, dealers became the dominant flow-pivot venue (hedging ETF creation/redemption baskets), so the spread captures speculator-positioning *relative to* passive ETF-hedging flow — not absolute speculator positioning. When speculators are net-longer than dealers (i.e., taking active directional bets beyond just basis-arb), it's leading flow and BTC tends to follow.

**Provenance — important**: hypothesis was generated by inspecting post-IBIT correlations during the 2026-05-21 W5 post-mortem (peeked at the OOS window). To honor §6 protocol despite the peek: (a) IS_END was hard-shifted back from 2024-11-20 → **2023-12-31** so Phase 1 ran on pre-IBIT data ONLY; (b) BOTH directions (contrarian AND momentum) were swept across 214 variants — direction was IS-locked by sweep results, not by knowing the post-IBIT correlation sign; (c) the post-IBIT OOS holdout is RESERVED and was not touched. Locked finalist: spread = `lev_minus_dealer`, z_win=26, thresh=1.0, hold=10, direction=momentum (82 trades, t=1.79, Sharpe 0.65, CAGR +27%, MDD -59%, H2/H1 = **0.90**).

**Why watchlist and not failed**: 3 of 8 must-pass cleared, t-stat 1.79 < HLZ 3.0 is the binding fail. However: (1) H2/H1 = 0.90 is uniquely clean for a failed-prelim strategy — the weak pre-IBIT signal is *durable* across both halves, not concentrated; (2) the IS-locked momentum direction is sign-consistent with the post-IBIT diagnostic correlation (+0.16), ruling out the simplest curve-fit; (3) the mechanism is explicitly hypothesized to be *post-IBIT-emergent* — weak pre-IBIT signal is *consistent with* the hypothesis, not a refutation.

**Why OOS is deferred**: Running Phase 2 OOS today would use ~17 months × weekly cadence ≈ 17 trades on the post-IBIT window — below the §6 sample-size floor of 20 OOS trades, and far below the ~30+ trades needed to differentiate "real mechanism" from "single-window noise." Running now would burn the only clean post-IBIT holdout before the regime has produced an informative sample. Defer to 2027-05 (~36 months of post-IBIT data, ~36 trades) and run as a true single-shot then.

**Brief**: `CFTC_Spread_LevDealer_BTC_Brief.md`

### ~~W8. Bear-Regime Macro Event Short~~ → DOWNGRADED to F28 on 2026-05-22 PM. See F28 below.

#### Hidden — preserved for change-record:
**Asset**: BTC
**Date added**: 2026-05-22
**BTC IS Sharpe**: +0.10 standalone; hedge: corr to book -0.26, marginal Sharpe +0.14, MDD reduction +4.1pp
**BTC OOS Sharpe**: +0.35 standalone (+3.5× IS); hedge: corr -0.29 (held), marginal Sharpe +0.20 (improved) — but **only 9 OOS trades, below §6 sample-size floor of 20**
**Next review**: 2026-11-22

Mirror of W4 (Macro Event × Bull-Filter): SHORT BTC ahead of FOMC+NFP+CPI events when BTC < 200d MA (bear regime). The bear-regime gate is structural (mirrors W4's bull-regime gate); the two strategies never overlap in firing. 2022 +146% standalone return is the year that drove the headline — during the LUNA/FTX cascade, bear-regime macro shorts caught the post-event capitulations. **OOS metrics held or improved across the board, but the 9-trade OOS sample is below the §6 sample-size floor** — results are suggestive but not statistically conclusive. **Hedge-alpha-vs-naive gate (2026-05-22): PASS** (alpha +0.29, asymmetry 0.09) — but correlation is directionally asymmetric (-0.16 win vs -0.26 lose), partly reflecting regime-gate overlap with book-loss windows. Recommended deployment: hedge sleeve at 20-30% of book, paired with W4 for unified bull+bear macro-event coverage. Re-validate at the 2026-11-22 review when more OOS trades have accumulated.

**Brief**: `Bear_Regime_Macro_Short_BTC_Brief.md`

### W9. Volume Capitulation × Bull-Filter (Tier B — 2026-05-22 stability amendment)
**Asset**: BTC
**Date added**: 2026-05-22
**Stability**: cube min Sharpe +0.31 (39% of base, positive across all 27 cells); Bonferroni FAIL at corrected bar 3.46 (achieved 2.45)
**BTC IS Sharpe**: +0.78 (t-stat +2.45, CAGR +23%, MDD -37%, n=33, **H2/H1 = +1.05**)
**Phase 2 OOS**: **DEFERRED** (sample-thin — see below)
**Next review**: 2027-05-22

Long BTC for 7 days after a volume z-score > +1.5 spike on a down-day (close < open), **only when BTC > 200d MA** (bull-regime gate, structural). The bull filter is the W4-style structural refinement that lifted V1 (filed today as F23, t=+1.49) into borderline soft-pass territory. Regime split confirms the mechanism is real: bull Sharpe +2.06 vs bear -1.11 — capitulation washouts in bull regimes are buying opportunities; in bear regimes, the same spike is more often continuation-down. The bull filter does the right thing structurally but cuts trade count from 53 → 33 (below the 50-trade floor). Cleared 4 of 7 Phase 1 must-pass cleanly (H2/H1 1.05, sensitivity ±20% within 29%, alpha +13.1% with beta 0.13, corr-to-book 0.36); missed 3 marginally (trade count, CAGR, MDD all just on the wrong side of the line). **OOS deferred** because current fire rate (~5.5 trades/year in bull regime) would yield only ~8 OOS trades in the 17-month window — below the §6 sample-size floor of 20. Burning the holdout today would not differentiate signal from noise. Re-evaluate at 2027-05-22 with extended IS + meaningful OOS sample.

**Brief**: `Volume_Capitulation_Bull_BTC_Brief.md`

---

## FAILED — shelved with documented reasons

### F1. Amihud Illiquidity Spike
**Asset**: BTC
**Date shelved**: 2026-05-18

When BTC futures become unusually illiquid (Amihud ratio z > +1.5 vs 60d MA), the market is in forced/panic regime — long-bounce setup. Tested 14 variant configurations including direction and threshold sweeps. Sharpe 0.68 (monthly), 95% CI [-0.09, +1.43] (lower bound below zero), MaxDD -42.6%. Failed must-pass on CAGR (24% < 30%), MaxDD (-42.6% > -30%), t-stat (1.97 < 3.0), H2/H1 (0.04× — severe alpha decay) and OOS/IS ratio (-0.24×). Edge appears concentrated in early sample only.

**Brief**: `Amihud_Illiquidity_Brief.md`

### F2. BTC Pure Momentum
**Asset**: BTC
**Date shelved**: 2026-05-18

Generic TSMOM on raw BTC price without filters. Failed prelim — superseded by the more specific momentum work (EMA crossover, Intraday Momentum) that's in the approved list.

**Brief**: `BTC_Momentum_Brief.md`

### F3. Dealer Gamma / Net Delta
**Asset**: BTC (options-implied)
**Date shelved**: 2026-05-18

Trade BTC based on options-dealer aggregate gamma and net delta (positioning indicator from options Greeks). Failed prelim — the dealer-positioning signal didn't translate to a tradable edge on BTC spot.

**Brief**: `Dealer_Gamma_Delta_Brief.md`

### F4. DVOL Term-Structure Calendar
**Asset**: BTC options (1w / 3m calendar)
**Date shelved**: 2026-05-18

IV term-structure slope mean-reversion via straddle calendar. **Cleared full prelim on IV-index P&L proxy** (Sharpe 2.20, weekly t-stat 4.45, all 4 walk-forward folds positive). Tier-1 deep-dive with real-options Black-Scholes simulation revealed proxy was structurally misleading: real Sharpe ≈ 0 because gamma cost from short-front leg dominates the vega alpha. Theta/gamma carry ratio ~1.31× across all calendar tenors, with BTC's negative vol-spot correlation amplifying the gamma loss. Includes a companion record `DVOL_Term_Structure_Brief_PRELIM_superseded.md` documenting the original prelim that was overturned by the deep-dive — useful lesson on proxy-vs-real-PnL gaps.

**Brief**: `DVOL_Term_Structure_Calendar_Brief.md`

### F5. Funding-Rate Mean-Reversion
**Asset**: BTC perp (Binance funding)
**Date shelved**: 2026-05-18

When funding rate z-score is in top/bottom decile, take contrarian directional position via the perp itself — capture funding income + price mean-reversion. Best variant (z90, binary t1.0): IS Sharpe 0.46, CAGR 15%. **α = +19% / β = 0** when it worked (2020-2024). Walk-forward shows clear alpha decay: 0.44 → 0.89 → 1.06 → -0.35 across 4 folds. Most likely a retail-era anomaly that's been arbitraged out as crypto perp markets matured (ETFs, institutional flow).

**Brief**: `Funding_MeanReversion_BTC_Brief.md`

### F6. Cross-Sectional Momentum × DVOL (Long-Short)
**Asset**: Top-50 crypto universe
**Date shelved**: 2026-05-18

Rank top-50 cryptos by N-day momentum, long top decile / short bottom decile, condition exposure on BTC DVOL regime. Best vanilla variant (21-day momentum, no DVOL filter): IS Sharpe 0.77, CAGR 31.8%. **DVOL conditioning does NOT help** — vanilla full-sample beats every DVOL-filtered variant. Strategy fails on OOS/IS ratio (0.47×, just below 0.5 floor), H2/H1 (0.13 — severe decay), and MaxDD (-32%). Universe is also affected by today's-top-50 survivorship bias.

**Brief**: `Momentum_x_DVOL_LongShort_Brief.md`

### F7. RSI Divergence
**Asset**: BTC
**Date shelved**: 2026-05-19

Classic bullish/bearish RSI divergence detection: `price[t] vs price[t-W]` mismatched with `RSI[t] vs RSI[t-W]`, first-touch entry, fixed-hold exit. Best variant (W=30, both directions, H=5): Sharpe 0.78, t-stat 2.38, CAGR 25.4%. **Parameter cliff is the smoking gun** — ±20% perturbation on W gives >175% Sharpe degradation in both directions. W=30 is a lucky single cell, not a robust signal. All W=14 and W=21 variants are negative Sharpe across every direction and hold combo. Confirmation filters (volume, RV, MFI, OBV) tested in follow-up — same parameter cliff persists. 1 of 6 must-pass cleared.

**Brief**: `RSI_Divergence_BTC_Brief.md`

### F8. Skew Term-Structure Inversion Short
**Asset**: BTC options
**Date shelved**: 2026-05-18

Short BTC when the skew term-structure inverts (short-dated put skew exceeds longer-dated). Failed prelim.

**Brief**: `Skew_TS_Inversion_Short_Brief.md`

### F9. Symmetric Fear Flush Short
**Asset**: BTC
**Date shelved**: 2026-05-18

Mirror of the deployed Fear Flush long strategy — short BTC on vol-spike + price-up conditions. The symmetry didn't hold; long-side capitulations are tradable but short-side squeezes aren't (consistent with the Liquidation Reversal asymmetry finding). Failed prelim.

**Brief**: `Symmetric_Fear_Flush_Short_Brief.md`

### F10. VRP / IV Term-Structure Slope
**Asset**: BTC options
**Date shelved**: 2026-05-18

Combine VRP level with IV term-structure slope — both vol-premium dimensions in one signal. Failed prelim. (Note: the related DVOL Term-Structure Calendar work above is the deep-dive that showed why calendar-style implementations of term-structure trades don't work for retail.)

**Brief**: `VRP_IV_Term_Structure_Brief.md`

### F11. Basis Trade V7 — Stress Recovery
**Asset**: BTC + ETH (Binance dated futures)
**Date shelved**: 2026-05-19

Cash-and-carry long position when 3m basis_z dips below −1 (depressed basis = stress = arbitrage capacity reduced); state-based exit when z recovers. Looked exceptional through Phase 1 (BTC IS Sharpe +2.01, t=+7.54), passed §5b cross-asset on ETH (Sharpe +1.65), and **passed Phase 2 single-shot OOS by huge margin** on both assets (BTC OOS Sharpe +4.01 — HIGHER than IS). **A subsequent timing-causality audit revealed the entire signal was a look-ahead artifact**: same-day basis_z used for the day-t entry decision PLUS same-day basis_chg used for day-t MtM = double-count of an already-realized move. With a 1-day signal shift (proper causality), every window flips from strongly positive to actively negative (BTC OOS Sharpe goes from +4.01 to **−5.06**, WR collapses from 97% to 19%). Important meta-lesson: the §6 OOS protocol passed V7 because the bug was symmetric across IS and OOS windows; only the causality audit caught it. **Any strategy where the same observable drives both signal and P&L must run a t−1 audit before deployment.**

**Brief**: `Basis_Trade_V7_Stress_Recovery_Brief.md`

### F12. Stablecoin Net-Flow (USDT+USDC) → BTC
**Asset**: BTC
**Date shelved**: 2026-05-20

Trailing 7-day net-flow z-score of aggregated USDT + USDC supply (DefiLlama free API, fetched today). Long BTC when |z| > threshold. 36 variants tested. Best finalist: t-stat 2.59 < HLZ 3.0, CAGR 23% < 30%, **H2/H1 0.26 (severe alpha decay)**, ±20% sensitivity cliff (thresh+20% → Sharpe -77%). Mechanism real (positive alpha +13.7%, low beta 0.13, win rate 61%) but appears arbitraged out post-2022 — Plan agent's pre-test warning about "crowded since 2022" confirmed. Sweep: `Data/results/phase1_sweeps/c1_stablecoin_sweep.csv`.

### F13. CME Weekend Gap Fill → BTC
**Asset**: BTC (CME signal, BTC spot execution)
**Date shelved**: 2026-05-20

Friday CME close to Monday CME open gap z-scored on trailing window; contrarian fade. Yahoo BTC=F daily fetched today. 27 contrarian variants tested — ALL FAIL (best CAGR ≤ 0). Inverting to MOMENTUM direction (gap continues) marginally clears t-stat 2.2 but only on small samples (n≤46 < 50 floor); best eligible n=126 still has t=2.18, CAGR 22%, MDD -30%. **Key insight (worth a Learnings entry)**: BTC weekend gaps are CONTINUATION signals not mean-reverting, opposite to the traditional CME-gap-fill thesis. Likely because BTC spot trades 24/7 — the visible CME gap is just the manifestation of weekend spot moves that continue into the trading week. Sweep: `Data/results/phase1_sweeps/o2_cme_gap_sweep.csv`.

### F14. Coinbase-Binance Premium → BTC
**Asset**: BTC
**Date shelved**: 2026-05-20

Coinbase USD price minus Binance USDT price in bps, z-scored on trailing window. Directional (premium expansion → long; discount → short). 81 variants tested. Best (z_win=30, thresh=0.75, hold=7): t-stat 1.50, CAGR 19%, MDD -65%. Has real alpha (+28.6% annualized, β 0.07) but no usable signal-to-noise; sensitivity catastrophic (z_win-20% → Sharpe -91%, hold-14% → -76%). Mechanism likely arbitraged by cross-venue HFT post-2022. Sweep: `Data/results/phase1_sweeps/o3_cb_premium_sweep.csv`.

### F15. Crypto Fear & Greed Contrarian → BTC
**Asset**: BTC
**Date shelved**: 2026-05-20

Alternative.me F&G Index 0-100. Tested both level-based bands (e.g., long ≤25, short ≥75) and z-score modes across 90d windows. 56 variants. Best t-stat 0.60, CAGR 2.3%, MDD -77%, **H2/H1 -2.44** (sign flip between halves — mechanism inverted post-2022). F&G is heavily price-momentum-correlated (it includes price as an input) so the "extreme" reading often arrives AFTER the move, and post-ETF era extreme greed is often the START of moves not the end. Mechanism dead. Sweep: `Data/results/phase1_sweeps/nc2_fear_greed_sweep.csv`.

### F16. VIX × MOVE Cross-Asset Vol Regime → BTC
**Asset**: BTC
**Date shelved**: 2026-05-20

Two-mechanism confirmation: when BOTH equity vol (VIX) AND bond vol (MOVE) z-scores exceed +threshold = risk-off (short BTC); when both below -threshold = risk-on (long BTC). 27 variants. Best t-stat 0.67, CAGR -0.5%, MDD -74%. Vol regime is too coarse a signal for BTC direction — BTC has its own vol regime that's only weakly correlated with macro vol. Mechanism class likely unworkable in crypto without additional crypto-internal confirmation. Sweep: `Data/results/phase1_sweeps/nc3_vix_move_sweep.csv`.

### F17. ETH TVL × Price Divergence → ETH
**Asset**: ETH
**Date shelved**: 2026-05-20

DefiLlama Ethereum TVL z-score MINUS ETH log-return z-score (30d trailing). Long when TVL > price (real demand outpacing speculative bid); short when reversed. 27 variants. Best (z_win=60, thresh=1.0, hold=15): t-stat 2.32, CAGR 57%, **MDD -86%, sensitivity catastrophic** (every ±20% perturbation flips Sharpe sign, -107% to -234%). Classic parameter-cliff pattern — the single working cell is luck, not edge. ETH TVL may carry directional info, but a clean signal extraction would require a different framing (perhaps long-only with regime filter). Sweep: `Data/results/phase1_sweeps/nc4_eth_tvl_sweep.csv`.

### F18. BTC Hash Ribbon + Miner Stress → BTC
**Asset**: BTC
**Date shelved**: 2026-05-20

Long BTC when (a) hashrate 30d MA crosses ABOVE 60d MA (miner-recovery signal) AND (b) miner revenue still depressed (7d MA < 30d MA, stress confirmation). Cross-from-below event triggered. Only **10 trades fired** across 6 years (way below 50-trade floor) — too rare to evaluate. Blockchain.com on-chain data is also only 4-day cadence (not daily) which limits MA resolution. The famous "hash ribbon buy" signal that worked 2016-2020 may have been arbitraged or may genuinely require a different mechanism construction (e.g., quarterly post-difficulty-adjustment timing). Sweep: `Data/results/phase1_sweeps/nc5_hash_ribbon_sweep.csv`.

### F20. Funding Squeeze Short → BTC
**Asset**: BTC
**Date shelved**: 2026-05-22

Short BTC when funding rate hits trailing top-decile AND price ≥30-day high (overextended longs ripe for unwind). 81 variants. Best variant: t-stat +0.32 (null standalone), marginal Sharpe contribution to long book only +0.06, MDD reduction +0.5pp. The funding-squeeze + price-extension pattern in BTC is a CONTINUATION signal, not a reversal — high funding during rallies more often persists than mean-reverts (consistent with the F13 CME-weekend-gap learnings). Mechanism doesn't work as a short.

**Sweep**: `Data/results/phase1_sweeps/sh1_funding_squeeze_short_sweep.csv`

### F26. Macro Event × Bull-Filter (formerly W4)
**Asset**: BTC + ETH (§5b passed)
**Date shelved**: 2026-05-22 (downgraded from watchlist after stability amendment)

Originally added to watchlist 2026-05-20 as W4 with case: Phase 2 OOS failed strict ratio test but **§5b ETH cross-asset PASSED strongly** (ETH IS t=+3.05, Sharpe +1.15) — interpreted as regime-driven OOS failure rather than mechanism failure. The 2026-05-22 multi-axis ±20% stability test reveals the locked finalist (pre_days=2, hold=5) is **a knife-edge cell in a catastrophic neighborhood**: base Sharpe +1.09 collapses to **+0.02** at neighbor (pre_days=3, hold=4) — a single-day perturbation. Cube min is 2% of base, far below the 25% Tier B floor. Additionally, the corrected Bonferroni bar for 144 variants is 3.58 (not 4.20 as originally inflated in the brief), so the t-stat 3.09 fails Bonferroni by 0.5. The ETH §5b PASS likely reflects a similarly lucky cell on a similarly fragile ETH neighborhood (not re-tested). **The strength of cross-asset evidence does not rescue a parameter-fragile signal that fails Bonferroni and OOS together** — the §5b passed at one cell, not in a robust region. Mechanism may still be real; this specific parameter lock is not.

**Brief**: `Macro_Event_Composite_Bull_Brief.md` (downgrade banner added)

### F27. VIX Spike Short (formerly W7)
**Asset**: BTC (hedge sleeve)
**Date shelved**: 2026-05-22 (downgraded same day after stability amendment)

Originally added to watchlist 2026-05-22 AM as W7 — the cleanest hedge candidate of the session, with Phase 2 OOS Sharpe +0.62 (vs IS +0.13, ratio +4.8×) AND hedge_alpha gate PASS at +0.56 (only candidate to clear). The 2026-05-22 PM multi-axis ±20% stability test reveals the locked finalist is **a knife-edge cell with multiple negative-Sharpe neighbors**: cube min Sharpe **-0.80** at neighbor (hold=4 vs locked 3), with 3 of 27 cells negative. For a hedge sleeve whose live deployment depends on hitting that specific cell, this fragility is operationally disqualifying — a 1-day drift in the hold parameter flips the strategy from hedge to drag. The Phase 2 OOS pass and hedge_alpha gate pass were real measurements about the locked cell's behavior, but they don't measure whether the locked cell is REPLICABLE under small parameter drift. The new §5 amendment fills that gap. Underlying mechanism (cross-asset vol spillover) may have value if re-derived with a robust parameter region — possible direction: ensemble across hold periods (3, 5, 7 averaged) to dilute the hold-parameter sensitivity.

**Brief**: `VIX_Spike_Short_BTC_Brief.md` (downgrade banner added)

### F28. Bear-Regime Macro Event Short (formerly W8 / W9)
**Asset**: BTC (hedge sleeve)
**Date shelved**: 2026-05-22 (downgraded same day after stability amendment)

Originally added 2026-05-22 AM as W9, later renumbered to W8 after Distribution-Days W8 → F22. Mirror-of-W4 framing: SHORT pre-event when BTC < 200d MA. The 2026-05-22 PM multi-axis ±20% stability test reveals **all 9 cube cells have negative-or-zero Sharpe** — the locked finalist Sharpe +0.10 is the local maximum of an otherwise-negative neighborhood, with cube min -0.46 at neighbor (pre_days=4, hold=6). Combined with the small-sample OOS caveat (9 trades, below §6 floor of 20) and the corrected Bonferroni fail (3.28 vs achieved 0.68), the case is too thin and too fragile. The hedge_alpha gate had passed (+0.29) but the brief noted directional asymmetry partly reflecting regime overlap rather than true hedge selectivity. Confirms the broader Learnings entry: **naive long-strategy inversion does not produce a workable short**, even when the bull-mirror works (W4 also didn't survive the stability test). Both sides of the W4↔W8 mirror failed under the new methodology — mirroring is structurally weaker than originating, not just sign-asymmetric.

**Brief**: `Bear_Regime_Macro_Short_BTC_Brief.md` (downgrade banner added)

### F23. Volume Capitulation Long (V1) → BTC
**Asset**: BTC
**Date shelved**: 2026-05-22

Long BTC after a volume z-score > +1.5 spike on a down-day (close < open). Classic capitulation-bottom thesis: panic selling exhausts itself, marks a near-term low. 48 variants swept (W ∈ {30,60,90,180}, threshold ∈ {1.5,2.0,2.5}, hold ∈ {3,5,7,10}). Best: W=30, th=1.5, hold=10, n=53, t-stat +1.49, Sharpe +0.50, CAGR +17%, MDD -48%, WR 55%. **Right sign but signal-to-noise too weak** — fails HLZ t-bar (1.49 < 3), fails CAGR (17% < 30%), fails MDD (-48% > -30%). The mechanism isn't decaying (some variants have H2/H1 > 1) but the standalone edge is too marginal. May be promotable with multi-mechanism confirmation (e.g., volume capitulation + funding rate extreme + bull-regime gate), but not as standalone.

**Sweep**: `Data/results/phase1_sweeps/v1_volume_capitulation_long_sweep.csv`

### F24. Volume Exhaustion Short bear-gated (V2) → BTC
**Asset**: BTC (hedge sleeve candidate)
**Date shelved**: 2026-05-22

Mirror of V1 designed as a hedge: short BTC after a volume z-score > +1.5 spike on an UP-day (close > open), gated by BTC < 200d MA (bear regime). Volume exhaustion thesis: euphoric distribution at tops should reverse. 48 variants swept. **All variants have NEGATIVE standalone t-stat (-0.7 to -1.9)**. Even with the bear-regime gate, volume spikes on up-days in bear regimes turn out to be continuation/short-squeeze events more often than tops. **First strategy in the catalog to be cleanly rejected by the new `hedge_gate()` methodology** — every variant has hedge alpha vs naive always-short in the range [-0.16, -0.65], well below the +0.10 bar. The gate prevented this from being promoted to watchlist on the basis of correlation-to-book metrics that were mechanical (high TIM short in a bear OOS window). This is the methodology's first real-time save and validates the amendment from earlier today.

**Sweep**: `Data/results/phase1_sweeps/v2_volume_exhaustion_short_sweep.csv`

### F25. Volume Secular Long wide-window (V3) → BTC
**Asset**: BTC
**Date shelved**: 2026-05-22

Same long-capitulation thesis as V1 but with much longer baseline (180-day and 365-day trailing windows) to identify truly historic volume spikes. 32 variants swept. Best: W=180, threshold=3.0, hold=7 — only n=18 trades but WR 72.2%, t-stat +1.19, Sharpe +0.29, CAGR +8.5%. The high win rate is suggestive (5 of 18 lost, 13 of 18 won) but **sample is too thin** to clear trade-count floor and signal-to-noise for confidence. Wide-window secular spikes are too rare (~3 fires/year) for a deployable signal, but **worth a follow-up: bundle long-window volume spikes with short-window funding/skew extremes as a multi-mechanism confirmation strategy.**

**Sweep**: `Data/results/phase1_sweeps/v3_volume_secular_long_sweep.csv`

### F22. Distribution-Days Short → BTC (formerly W8, downgraded same-day)
**Asset**: BTC
**Date shelved**: 2026-05-22 (added to watchlist as W8 same day, downgraded same day after gate diagnostic)

Classic O'Neil distribution-day pattern adapted to BTC: ≥4 down-days with above-MA volume in trailing 25 days → short for 10 days. Initially added to watchlist as W8 on the basis of standalone OOS improvement (Sharpe -0.60 IS → +0.05 OOS) and high MDD reduction (+12.2pp IS, +4.7pp OOS). **Downgraded same day after the hedge-alpha-vs-naive-always-short diagnostic showed hedge alpha = -0.19 (FAIL)** — the strategy's negative correlation to book and MDD reduction were mechanical consequences of high TIM (78%), not selective hedge skill. Naive always-short would have produced +0.17 Sharpe in the OOS window via TIM scaling; W8 produced -0.02. The strategy is essentially a complicated always-short with worse risk-adjusted performance than the naive benchmark. Brief retained as historical reference for the underlying mechanism. **Key methodology lesson**: a high-TIM short in a bear-OOS window will mechanically appear to "hedge" — the gate test (hedge alpha vs naive always-short, with TIM scaling) is required to distinguish selective skill from directional bias.

**Brief**: `Distribution_Days_Short_BTC_Brief.md` (banner added)

### F21. CFTC Lev-Money Extreme-Long Short → BTC
**Asset**: BTC (pre-IBIT IS to avoid W5 hypothesis-from-OOS contamination)
**Date shelved**: 2026-05-22

The short-leg of W5's mechanism but with a much stricter trigger (|z| > 1.5 to 2.5 instead of W5's 1.0). 17 variants. Best variant: only 16 trades fired (extreme positioning is rare), t-stat +1.13, correlation to long book only -0.10, marginal Sharpe +0.09, MDD reduction ~0pp. Fires too rarely for a useful hedge sleeve. Superseded by W5 itself, which holds both the long and short arm of the same mechanism class. The extreme-long short doesn't add enough independent hedge value.

**Sweep**: `Data/results/phase1_sweeps/sh4_cftc_extreme_long_short_sweep.csv`

### F19. CFTC ETH COT Positioning → ETH
**Asset**: ETH
**Date shelved**: 2026-05-20

NC1 mechanism (contrarian on Leveraged-Money positioning z-extreme) applied to CME Ether futures instead of BTC. 21 variants. Best (z_win=104, thresh=1.0, hold=5): only 30 trades < 50 floor, t-stat 0.24, Sharpe -0.16. CME ETH contracts are ~7× smaller than CME BTC (net positioning range ±3.6k vs BTC ±25k), institutional flow signal too weak. Confirms NC1 mechanism is BTC-microstructure-specific — TradFi institutional flow concentrates in CME BTC, not CME ETH. Useful negative result for §5b interpretation of W5 (CFTC COT). Sweep: `Data/results/phase1_sweeps/nc6_cftc_eth_sweep.csv`.

---

## Cross-strategy lessons (recurring patterns)

1. **2025-2026 regime shift**: Three strategies (Funding Mean-Reversion, RSI Divergence, Liquidation Reversal) all show clean performance through 2024 and a sharp drop in 2025-2026. ETF approval and institutional flow have likely arbitraged out several retail-era anomalies. **Any new prelim should stress-test on the 2025-2026 window before burning a fresh OOS holdout.**

2. **Parameter cliffs**: When a single cell in a grid scores meaningfully better than neighbors, that's curve-fit, not edge. Sensitivity check (±20% on every parameter) catches this. The RSI Divergence finalist failed here cleanly.

3. **Proxy vs real P&L**: IV-index based P&L proxies systematically overstate calendar trades by ignoring gamma. Always run real-options simulation before locking on a vol-curve strategy.

4. **Improving H2/H1 is a warning sign, not a positive**: When a strategy is getting *better* over time, ask whether it's getting more selective (concentrating alpha in fewer hotter trades) or more robust. The former is fragility, not durability. Fold-level metrics distinguish them.

5. **Long-side and short-side liquidations are asymmetric**: Long-liq spikes (capitulation) bounce; short-liq spikes (squeezes) often happen at the START of moves, not the end. This held across both the Liquidation Reversal and Symmetric Fear Flush attempts.

6. **Cross-asset validation separates regime failure from curve-fit failure**: Liquidation Reversal's ETH §5b run showed the mechanism replicates in-sample on ETH (sign-consistent, t≥1.0) AND that ETH also went negative in the same OOS window as BTC. Two independent crypto assets failing synchronously with the same locked config is a regime signal, not curve-fit noise. §5b should be standard practice on every Phase 2 evaluation going forward (now codified in the prelim guide).

7. **Signal+P&L double-count is invisible to OOS protocol — must be caught by causality audit**: V7 Basis Trade looked exceptional through Phase 1, §5b cross-asset, AND Phase 2 OOS. A 1-day-signal-shift audit revealed the entire edge was same-day look-ahead (signal used basis_z[t], P&L used basis_chg[t], same observable on both sides). Sharpe flipped from +4.01 to −5.06 OOS. **Pattern to watch**: any strategy where the entry signal AND the daily P&L term reference the *same* underlying observable (e.g., basis trade where both signal AND MtM are functions of basis itself). Causality audit is mandatory for this pattern, regardless of how good OOS looks.

9. **2025-26 regime is brutally hostile to long-biased and mean-reversion strategies** (post-IBIT). Of the 10 candidates run this 2026-05-20 session, 8 failed Phase 1 outright (most with H2/H1 < 0.5 or sign-flipped). The 2 that cleared Phase 1 (Macro Event × Bull, CFTC COT Lev-Money) BOTH failed strict Phase 2 OOS with -0.97× and -0.90× IS/OOS ratios. The OOS window happened to span Dec 2024 → Apr 2026, which included two major regime shifts: (a) post-IBIT TradFi flow rerouted from CME futures to ETF creation/redemption baskets, breaking signals built on CME-futures-as-marginal-venue; (b) post-Trump-policy-cycle macro repricing (Fed cycle change + bond market repricing) broke the "macro-event-drift" structure that worked 2019-24. **Implication**: any new strategy whose IS ends before Q4 2024 should explicitly test on 2025-2026 sub-window before committing serious effort — Learnings entry #1 from the 2026-05-18 session anticipated this but it's now confirmed at scale.

10. **Cross-asset validation cleanly diagnoses regime-vs-curve-fit failure** (third confirmation this session). For Macro Event × Bull: BTC OOS fails (-1.05 Sh) but ETH §5b on the SAME locked rule passes strong (+1.15 Sh, t=+3.05). Two assets with the same mechanism failing IS-strong-then-OOS-flip is curve-fit shaped; one asset failing while the other passes IS strongly is regime/microstructure shaped. For CFTC COT Lev-Money: BTC works in IS (+1.60 Sh) but ETH §5b fails IS (-0.16 Sh) — different pattern, correctly interprets as "mechanism is BTC-microstructure-specific" (CME ETH is 7× smaller). Both interpretations are stronger BECAUSE the §5b cross-asset run was locked at finalist time, not chosen post-IS. **Discipline note**: pre-committing the §5b validator before seeing the run is what gives the result diagnostic power.

11. **Plan-agent pre-test pressure-testing catches doomed mechanisms cheaply** (new discipline this session). Before running Phase 1 on the 10 candidates, I asked a Plan agent to pressure-test the candidate list. It correctly predicted: (a) Stablecoin Net-Flow would have H2/H1 problems post-2022 ("crowded since 2022") — confirmed at H2/H1 0.26; (b) C3 Cross-Exchange Funding Divergence had too-short sample (HL data starts 2023-05) — dropped before testing; (c) MSTR mNAV would face post-ETF cannibalization — deferred; (d) ETH gas signal needed reframing post-Dencun — deferred. None of these were "wrong" calls. Worth doing for every multi-candidate session: cheap, the agent's first-look skepticism catches what the researcher's enthusiasm misses.

8. **Intraday observation hour + daily EOD-labeled data = silent lookahead**: D1 Basis Momentum read `basis_z[t]` at an 18:00 UTC observation hour, with basis data sourced from Velo's `velo_btc_basis_daily.csv`. Empirical check (`basis_d1_lookahead_audit.py`) against minute-bar BTC closes proved Velo's row labeled `T 00:00 UTC` is actually the EOD-of-day-T snapshot — its value is realized at `T+1 00:00 UTC`, not at the label time. So reading `basis_z[t]` at 18:00 UTC day t is a 6-hour same-day leak. The brief's own "no future data" assertion was internally inconsistent (it acknowledged the data was end-of-day, then claimed it could be used intraday). Audit (shift=1) dropped BTC IS Sharpe +1.16 → +0.78 and ETH IS Sharpe +0.98 → +0.54; the "STRONG EVIDENCE" §5b verdict on ETH did not survive. **Pattern to watch**: any strategy that takes a daily-resolution data feed labeled at midnight and reads it at an intraday observation hour using the same calendar date. *Always* verify the data provider's timestamp convention empirically (compare provider close to your minute-bar close at label vs label+24h) — vendor docs are frequently silent on whether bars are start-labeled or end-labeled. Default mitigation is `shift(1)`: use yesterday's published row at today's intraday obs. (Distinct from lesson #7: no signal/P&L double-count required — this fails even for a clean trade with no leverage on the data itself.)
