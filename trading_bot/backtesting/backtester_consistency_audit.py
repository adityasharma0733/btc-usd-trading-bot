"""
Backtester consistency audit.

This script does NOT modify the backtester.

It independently checks a sample of completed TEST trades for:

1. Signal conditions
2. Entry timing
3. ATR-based stop
4. ATR-based target
5. Exit candle
6. Stop/target ordering
7. Gross P&L
8. Entry/exit fees
9. Net P&L
10. R multiple

Current audit target:
    trading_bot/backtesting/results/trades_test.csv

This is an audit of the current BOTH-DIRECTIONS / FUNDING-OFF TEST run.
"""

from pathlib import Path

import pandas as pd


# ============================================================
# CONFIG
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

FEATURES_FILE = BASE_DIR / "data" / "BTCUSD_1h_features.csv"
TRADES_FILE = BASE_DIR / "backtesting" / "results" / "trades_test.csv"

CONTRACT_VALUE_BTC = 0.001
TICK_SIZE = 0.50
TAKER_FEE = 0.0005
SLIPPAGE = 0.0001

ATR_MULTIPLIER = 1.0
REWARD_RISK = 3.0

TOLERANCE_PRICE = 1.0
TOLERANCE_MONEY = 0.01
TOLERANCE_R = 0.01

SAMPLE_SIZE = 10


# ============================================================
# HELPERS
# ============================================================

def find_row_by_time(df, timestamp):
    matches = df[df["time"] == timestamp]

    if matches.empty:
        return None

    return matches.iloc[0]


def approximately_equal(a, b, tolerance):
    return abs(float(a) - float(b)) <= tolerance


def print_check(name, passed, details=""):
    status = "PASS" if passed else "FAIL"

    if details:
        print(f"  [{status}] {name}: {details}")
    else:
        print(f"  [{status}] {name}")


# ============================================================
# LOAD DATA
# ============================================================

print("=" * 70)
print("BACKTESTER CONSISTENCY AUDIT")
print("=" * 70)

if not FEATURES_FILE.exists():
    raise FileNotFoundError(f"Features file not found: {FEATURES_FILE}")

if not TRADES_FILE.exists():
    raise FileNotFoundError(f"Trades file not found: {TRADES_FILE}")

features = pd.read_csv(FEATURES_FILE)
trades = pd.read_csv(TRADES_FILE)

features["time"] = pd.to_datetime(features["time"], utc=True)
trades["entry_time"] = pd.to_datetime(trades["entry_time"], utc=True)
trades["exit_time"] = pd.to_datetime(trades["exit_time"], utc=True)

features = features.sort_values("time").reset_index(drop=True)
trades = trades.sort_values("entry_time").reset_index(drop=True)

print()
print(f"Features loaded : {len(features)} rows")
print(f"Trades loaded   : {len(trades)} rows")
print(f"Sample size     : {min(SAMPLE_SIZE, len(trades))}")

print()
print("Audit configuration:")
print(f"  Contract value : {CONTRACT_VALUE_BTC}")
print(f"  Tick size      : {TICK_SIZE}")
print(f"  Taker fee      : {TAKER_FEE}")
print(f"  Slippage       : {SLIPPAGE}")
print(f"  ATR multiplier : {ATR_MULTIPLIER}")
print(f"  Reward/Risk    : {REWARD_RISK}")


# ============================================================
# BASIC FILE CHECK
# ============================================================

required_trade_columns = [
    "entry_time",
    "exit_time",
    "direction",
    "entry_price",
    "exit_price",
    "stop",
    "target",
    "contracts",
    "entry_fee",
    "exit_fee",
    "gross_pnl",
    "funding_net",
    "funding_events",
    "net_pnl",
    "R",
    "exit_reason",
    "capital_after_trade",
]

missing_columns = [
    column
    for column in required_trade_columns
    if column not in trades.columns
]

if missing_columns:
    raise ValueError(
        f"Missing trade columns: {missing_columns}"
    )

print()
print("=" * 70)
print("BASIC DATA CHECK")
print("=" * 70)

print_check(
    "Trade columns",
    len(missing_columns) == 0,
)

print_check(
    "No duplicate entry timestamps",
    not trades["entry_time"].duplicated().any(),
)

print_check(
    "No missing entry prices",
    not trades["entry_price"].isna().any(),
)

print_check(
    "No missing exit prices",
    not trades["exit_price"].isna().any(),
)


# ============================================================
# AUDIT SAMPLE
# ============================================================

sample = trades.head(SAMPLE_SIZE)

overall_pass = True

print()
print("=" * 70)
print("TRADE-BY-TRADE AUDIT")
print("=" * 70)

for trade_number, trade in enumerate(sample.itertuples(index=False), start=1):

    print()
    print("-" * 70)
    print(f"TRADE {trade_number}")
    print("-" * 70)

    entry_time = trade.entry_time
    exit_time = trade.exit_time
    direction = str(trade.direction).upper()

    entry_price = float(trade.entry_price)
    exit_price = float(trade.exit_price)

    recorded_stop = float(trade.stop)
    recorded_target = float(trade.target)

    contracts = int(trade.contracts)

    recorded_entry_fee = float(trade.entry_fee)
    recorded_exit_fee = float(trade.exit_fee)

    recorded_gross = float(trade.gross_pnl)
    recorded_net = float(trade.net_pnl)
    recorded_r = float(trade.R)

    exit_reason = str(trade.exit_reason).upper()

    print(f"Direction   : {direction}")
    print(f"Entry time  : {entry_time}")
    print(f"Exit time   : {exit_time}")
    print(f"Contracts   : {contracts}")
    print(f"Entry price : {entry_price}")
    print(f"Exit price  : {exit_price}")
    print(f"Stop        : {recorded_stop}")
    print(f"Target      : {recorded_target}")
    print(f"Exit reason : {exit_reason}")

    # --------------------------------------------------------
    # 1. Find entry candle
    # --------------------------------------------------------

    entry_candle = find_row_by_time(features, entry_time)

    if entry_candle is None:
        print_check(
            "Entry candle exists",
            False,
            f"{entry_time} not found",
        )
        overall_pass = False
        continue

    print_check("Entry candle exists", True)

    # --------------------------------------------------------
    # 2. Find signal candle
    #
    # The strategy enters at the NEXT candle open.
    # Therefore signal candle should be immediately before entry.
    # --------------------------------------------------------

    previous_rows = features[
        features["time"] < entry_time
    ]

    if previous_rows.empty:
        print_check(
            "Signal candle exists",
            False,
        )
        overall_pass = False
        continue

    signal_candle = previous_rows.iloc[-1]

    signal_time = signal_candle["time"]

    print(f"Signal time : {signal_time}")

    # Check that signal candle is exactly one hour before entry.
    time_difference = entry_time - signal_time

    signal_timing_ok = time_difference == pd.Timedelta(hours=1)

    print_check(
        "Signal → entry = 1 hour",
        signal_timing_ok,
        f"{time_difference}",
    )

    if not signal_timing_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 3. Signal condition
    # --------------------------------------------------------

    close = float(signal_candle["close"])
    ema20 = float(signal_candle["ema_20"])
    ema50 = float(signal_candle["ema_50"])
    ema200 = float(signal_candle["ema_200"])
    adx = float(signal_candle["adx"])

    long_condition = (
        ema20 > ema50
        and close > ema20
        and adx > 20
    )

    short_condition = (
        ema20 < ema50
        and close < ema20
        and close < ema200
        and adx > 20
    )

    if direction == "LONG":
        signal_ok = long_condition

    elif direction == "SHORT":
        signal_ok = short_condition

    else:
        signal_ok = False

    print_check(
        "Signal direction conditions",
        signal_ok,
        (
            f"close={close:.2f}, "
            f"EMA20={ema20:.2f}, "
            f"EMA50={ema50:.2f}, "
            f"EMA200={ema200:.2f}, "
            f"ADX={adx:.2f}"
        ),
    )

    if not signal_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 4. ATR / stop distance
    # --------------------------------------------------------

    atr = float(signal_candle["atr_14"])

    expected_stop_distance = atr * ATR_MULTIPLIER

    if direction == "LONG":
        raw_stop = entry_price - expected_stop_distance
        raw_target = entry_price + (
            expected_stop_distance * REWARD_RISK
        )

    elif direction == "SHORT":
        raw_stop = entry_price + expected_stop_distance
        raw_target = entry_price - (
            expected_stop_distance * REWARD_RISK
        )

    else:
        raw_stop = None
        raw_target = None

    if raw_stop is not None:

        stop_distance_ok = approximately_equal(
            abs(entry_price - recorded_stop),
            expected_stop_distance,
            TOLERANCE_PRICE,
        )

        target_distance_ok = approximately_equal(
            abs(recorded_target - entry_price),
            expected_stop_distance * REWARD_RISK,
            TOLERANCE_PRICE,
        )

        print_check(
            "ATR stop distance",
            stop_distance_ok,
            (
                f"expected={expected_stop_distance:.4f}, "
                f"recorded={abs(entry_price - recorded_stop):.4f}"
            ),
        )

        print_check(
            "3R target distance",
            target_distance_ok,
            (
                f"expected={expected_stop_distance * REWARD_RISK:.4f}, "
                f"recorded={abs(recorded_target - entry_price):.4f}"
            ),
        )

        if not stop_distance_ok or not target_distance_ok:
            overall_pass = False

    # --------------------------------------------------------
    # 5. Entry price sanity check
    # --------------------------------------------------------

    raw_open = float(entry_candle["open"])

    if direction == "LONG":
        expected_entry_approx = raw_open * (1 + SLIPPAGE)
    else:
        expected_entry_approx = raw_open * (1 - SLIPPAGE)

    entry_difference = abs(
        entry_price - expected_entry_approx
    )

    entry_price_ok = entry_difference <= TICK_SIZE

    print_check(
        "Entry price matches next candle open",
        entry_price_ok,
        (
            f"raw_open={raw_open:.2f}, "
            f"expected≈{expected_entry_approx:.2f}, "
            f"recorded={entry_price:.2f}, "
            f"difference={entry_difference:.4f}"
        ),
    )

    if not entry_price_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 6. Find first possible exit candle
    #
    # The backtester enters at entry_time.
    # Exit checking starts from the following candle.
    # --------------------------------------------------------

    exit_candidates = features[
        (features["time"] > entry_time)
        & (features["time"] <= exit_time)
    ]

    if exit_candidates.empty:

        print_check(
            "Exit candle exists",
            False,
        )

        overall_pass = False
        continue

    exit_found = False
    expected_exit_time = None
    expected_exit_reason = None

    for _, candle in exit_candidates.iterrows():

        candle_high = float(candle["high"])
        candle_low = float(candle["low"])
        candle_time = candle["time"]

        if direction == "LONG":

            hit_stop = candle_low <= recorded_stop
            hit_target = candle_high >= recorded_target

        else:

            hit_stop = candle_high >= recorded_stop
            hit_target = candle_low <= recorded_target

        if hit_stop or hit_target:

            expected_exit_time = candle_time

            # Main backtester uses STOP FIRST
            # when both levels occur on the same candle.
            if hit_stop:
                expected_exit_reason = "STOP"
            else:
                expected_exit_reason = "TARGET"

            exit_found = True
            break

    exit_time_ok = (
        exit_found
        and expected_exit_time == exit_time
    )

    print_check(
        "First exit candle",
        exit_time_ok,
        (
            f"expected={expected_exit_time}, "
            f"recorded={exit_time}"
        ),
    )

    if not exit_time_ok:
        overall_pass = False

    reason_ok = (
        exit_found
        and expected_exit_reason == exit_reason
    )

    print_check(
        "Exit reason",
        reason_ok,
        (
            f"expected={expected_exit_reason}, "
            f"recorded={exit_reason}"
        ),
    )

    if not reason_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 7. Gross P&L
    # --------------------------------------------------------

    if direction == "LONG":

        expected_gross = (
            (exit_price - entry_price)
            * CONTRACT_VALUE_BTC
            * contracts
        )

    else:

        expected_gross = (
            (entry_price - exit_price)
            * CONTRACT_VALUE_BTC
            * contracts
        )

    gross_ok = approximately_equal(
        expected_gross,
        recorded_gross,
        TOLERANCE_MONEY,
    )

    print_check(
        "Gross P&L",
        gross_ok,
        (
            f"expected={expected_gross:.6f}, "
            f"recorded={recorded_gross:.6f}"
        ),
    )

    if not gross_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 8. Fees
    # --------------------------------------------------------

    entry_notional = (
        entry_price
        * CONTRACT_VALUE_BTC
        * contracts
    )

    exit_notional = (
        exit_price
        * CONTRACT_VALUE_BTC
        * contracts
    )

    expected_entry_fee = (
        entry_notional * TAKER_FEE
    )

    expected_exit_fee = (
        exit_notional * TAKER_FEE
    )

    entry_fee_ok = approximately_equal(
        expected_entry_fee,
        recorded_entry_fee,
        TOLERANCE_MONEY,
    )

    exit_fee_ok = approximately_equal(
        expected_exit_fee,
        recorded_exit_fee,
        TOLERANCE_MONEY,
    )

    print_check(
        "Entry fee",
        entry_fee_ok,
        (
            f"expected={expected_entry_fee:.6f}, "
            f"recorded={recorded_entry_fee:.6f}"
        ),
    )

    print_check(
        "Exit fee",
        exit_fee_ok,
        (
            f"expected={expected_exit_fee:.6f}, "
            f"recorded={recorded_exit_fee:.6f}"
        ),
    )

    if not entry_fee_ok or not exit_fee_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 9. Net P&L
    #
    # Current audit is funding-OFF, so funding should be zero.
    # --------------------------------------------------------

    funding_net = float(trade.funding_net)

    funding_ok = approximately_equal(
        funding_net,
        0.0,
        TOLERANCE_MONEY,
    )

    print_check(
        "Funding is zero",
        funding_ok,
        f"funding_net={funding_net:.6f}",
    )

    if not funding_ok:
        overall_pass = False

    expected_net = (
        expected_gross
        - expected_entry_fee
        - expected_exit_fee
    )

    net_ok = approximately_equal(
        expected_net,
        recorded_net,
        TOLERANCE_MONEY,
    )

    print_check(
        "Net P&L",
        net_ok,
        (
            f"expected={expected_net:.6f}, "
            f"recorded={recorded_net:.6f}"
        ),
    )

    if not net_ok:
        overall_pass = False

    # --------------------------------------------------------
    # 10. R multiple
    # --------------------------------------------------------

    initial_risk_per_contract = (
        abs(entry_price - recorded_stop)
        * CONTRACT_VALUE_BTC
    )

    total_initial_risk = (
        initial_risk_per_contract
        * contracts
    )

    if total_initial_risk > 0:

        expected_r = expected_net / total_initial_risk

        r_ok = approximately_equal(
            expected_r,
            recorded_r,
            TOLERANCE_R,
        )

        print_check(
            "R multiple",
            r_ok,
            (
                f"expected={expected_r:.6f}, "
                f"recorded={recorded_r:.6f}"
            ),
        )

        if not r_ok:
            overall_pass = False


# ============================================================
# FINAL RESULT
# ============================================================

print()
print("=" * 70)
print("AUDIT RESULT")
print("=" * 70)

if overall_pass:
    print()
    print("PASS")
    print()
    print(
        "The sampled trades are internally consistent with "
        "the expected backtester mechanics."
    )
else:
    print()
    print("CHECKS FAILED")
    print()
    print(
        "At least one sampled trade does not match the "
        "expected mechanics."
    )
    print(
        "This does NOT automatically mean the backtester is wrong."
    )
    print(
        "Some differences can come from tick rounding, "
        "slippage implementation, or boundary handling."
    )

print()
print("Audit complete.")