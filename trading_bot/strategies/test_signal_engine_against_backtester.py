"""
Compare the standalone signal engine with the
signal rules used by the verified backtester.

This test does NOT modify either file.
"""

import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals


FEATURES_FILE = "trading_bot/data/BTCUSD_1h_features.csv"


# ============================================================
# LOAD DATA
# ============================================================

data = pd.read_csv(FEATURES_FILE)

data["time"] = pd.to_datetime(
    data["time"],
    utc=True
)


# ============================================================
# GENERATE SIGNALS FROM SIGNAL ENGINE
# ============================================================

engine_data = generate_signals(data)

engine_signals = engine_data["signal"]


# ============================================================
# RECREATE VERIFIED BACKTESTER SIGNAL LOGIC
# ============================================================

reference_data = data.copy()

reference_data["reference_signal"] = 0


# LONG
long_condition = (
    (reference_data["ema_20"] > reference_data["ema_50"])
    &
    (reference_data["close"] > reference_data["ema_20"])
    &
    (reference_data["adx"] > 20)
)


# SHORT
short_condition = (
    (reference_data["ema_20"] < reference_data["ema_50"])
    &
    (reference_data["close"] < reference_data["ema_20"])
    &
    (reference_data["close"] < reference_data["ema_200"])
    &
    (reference_data["adx"] > 20)
)


reference_data.loc[
    long_condition,
    "reference_signal"
] = 1

reference_data.loc[
    short_condition,
    "reference_signal"
] = -1


reference_signals = reference_data["reference_signal"]


# ============================================================
# COMPARE
# ============================================================

comparison = (
    engine_signals
    != reference_signals
)

mismatches = reference_data[comparison].copy()

mismatch_count = len(mismatches)


# ============================================================
# RESULTS
# ============================================================

print("=" * 70)
print("SIGNAL ENGINE vs VERIFIED BACKTESTER")
print("=" * 70)

print()
print(f"Total candles : {len(data)}")
print(f"Mismatches    : {mismatch_count}")

print()

if mismatch_count == 0:

    print("PASS")
    print()
    print(
        "Signal engine produces exactly the same "
        "signals as the verified backtester."
    )

else:

    print("FAIL")
    print()
    print(
        "Signal engine and backtester signal logic "
        "do not match."
    )

    print()
    print("First mismatches:")

    print(
        mismatches[
            [
                "time",
                "close",
                "ema_20",
                "ema_50",
                "ema_200",
                "adx",
            ]
        ].head(20).to_string(index=False)
    )
