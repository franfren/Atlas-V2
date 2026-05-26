"""
portfolio_admit.py — run the admission test for a candidate strategy.

Usage:
    python3 portfolio_admit.py <portfolio_config> <candidate_pnl_source> [name]

Examples:
    # W5 watchlist candidate vs production portfolio
    python3 portfolio_admit.py production csv:w5_cftc_cot_daily_pnl.csv "W5 CFTC COT"

    # W9 candidate vs aspirational portfolio
    python3 portfolio_admit.py aspirational csv:w9_v1b_volume_capitulation_bull_daily_pnl.csv "W9 V1b"

    # Harness proxy as candidate
    python3 portfolio_admit.py production harness:btc_overnight_proxy "Always-long BTC"

Prints metrics-only report per IC 2026-05-23 decision (no automated verdict).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _portfolio import load_portfolio_from_config
from _portfolio_admission import admission_test, print_admission_report


def main(argv):
    if len(argv) < 3:
        print("Usage: python3 portfolio_admit.py <portfolio_config> <candidate_pnl_source> [name]")
        return 1
    config_arg = argv[1]
    candidate_src = argv[2]
    candidate_name = argv[3] if len(argv) >= 4 else os.path.basename(candidate_src)

    candidates = [
        config_arg,
        os.path.join("portfolio_configs", config_arg),
        os.path.join("portfolio_configs", f"{config_arg}.json"),
    ]
    config_path = next((c for c in candidates if os.path.exists(c)), None)
    if config_path is None:
        print(f"Config not found: tried {candidates}")
        return 1

    p = load_portfolio_from_config(config_path)
    result = admission_test(p, candidate_src, candidate_name=candidate_name)
    print_admission_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
