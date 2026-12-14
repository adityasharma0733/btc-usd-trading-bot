# Manual Demo scripts. These call the Demo exchange (some place real orders)
# when imported or run, so pytest must never collect them.
collect_ignore_glob = [
    "trading_bot/data/test_delta_demo*.py",
    "trading_bot/data/data/*",
    "trading_bot/execution/test_demo_*.py",
    "trading_bot/execution/test_position_reconciliation.py",
    # Analysis script, not a test: runs at import and clashes with the
    # same-named file in backtesting/.
    "trading_bot/data/test_funding_calculation.py",
]
