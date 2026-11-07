"""
Test for the central signal engine.

This test verifies that the signal engine can load the
feature dataset and generate LONG / SHORT / NO-TRADE signals.
"""

import pandas as pd
from pathlib import Path

from trading_bot.strategies.signal_engine import generate_signals


# ============================================================
# PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    PROJECT_ROOT
    / "trading_bot"
    / "data"
    / "BTCUSD_1h_features.csv"
)


# ============================================================
# LOAD FEATURE DATA
# ============================================================

print("=" * 55)
print("SIGNAL ENGINE TEST")
print("=" * 55)

print("\nLoading:")
print(DATA_FILE)

data = pd.read_csv(DATA_FILE)

data["time"] = pd.to_datetime(
    data["time"],
    utc=True
)


# ============================================================
# REMOVE INDICATOR WARM-UP ROWS
# ============================================================

required_columns = [
    "ema_20",
    "ema_50",
    "ema_200",
    "rsi_14",
    "atr_14",
    "adx"
]

data = data.dropna(
    subset=required_columns
).reset_index(drop=True)


# ============================================================
# GENERATE SIGNALS
# ============================================================

result = generate_signals(data)


# ============================================================
# SIGNAL STATISTICS
# ============================================================

long_signals = (
    result["signal"] == 1
).sum()

short_signals = (
    result["signal"] == -1
).sum()

no_signals = (
    result["signal"] == 0
).sum()


print("\nCandles after indicator warm-up:")
print(len(result))

print("\nSignal counts:")
print("LONG      :", long_signals)
print("SHORT     :", short_signals)
print("NO SIGNAL :", no_signals)


# ============================================================
# SHOW RECENT SIGNALS
# ============================================================

print("\nLast 10 candles:")

print(
    result[
        [
            "time",
            "close",
            "ema_20",
            "ema_50",
            "ema_200",
            "adx",
            "signal"
        ]
    ].tail(10)
)


print("\n" + "=" * 55)
print("SIGNAL ENGINE TEST COMPLETE")
print("=" * 55)