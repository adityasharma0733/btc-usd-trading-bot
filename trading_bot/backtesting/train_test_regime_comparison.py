"""
TRAIN vs TEST regime comparison by direction.

Purpose:
Compare LONG and SHORT signal behavior separately
across TRAIN and unseen TEST data.

This is a research script only.
It does NOT modify the main backtester or strategy.
"""

import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals
from trading_bot.strategies.regime_engine import classify_regime


# ============================================================
# CONFIGURATION
# ============================================================

DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"
TRAIN_RATIO = 0.70


# ============================================================
# LOAD DATA
# ============================================================

data = pd.read_csv(DATA_FILE)

data["time"] = pd.to_datetime(data["time"], utc=True)

data = data.sort_values("time").reset_index(drop=True)


# ============================================================
# GENERATE STRATEGY SIGNALS
# ============================================================

data = generate_signals(data)


# ============================================================
# GENERATE MARKET REGIMES
# ============================================================

data = classify_regime(data)


# ============================================================
# TRAIN / TEST SPLIT
# ============================================================

split_index = int(len(data) * TRAIN_RATIO)

train = data.iloc[:split_index].copy()
test = data.iloc[split_index:].copy()


# ============================================================
# FUTURE 24H RETURN
# ============================================================

data["future_24h_return"] = (
    data["close"].shift(-24) / data["close"] - 1
) * 100

train["future_24h_return"] = data.loc[
    train.index, "future_24h_return"
]

test["future_24h_return"] = data.loc[
    test.index, "future_24h_return"
]


# ============================================================
# SIGNAL-ONLY DATA
# ============================================================

train_signals = train[train["signal"] != 0].copy()
test_signals = test[test["signal"] != 0].copy()


# ============================================================
# SIGNAL DIRECTION
# ============================================================

train_signals["direction"] = train_signals["signal"].map({
    1: "LONG",
    -1: "SHORT"
})

test_signals["direction"] = test_signals["signal"].map({
    1: "LONG",
    -1: "SHORT"
})


# ============================================================
# SIGNAL-DIRECTIONAL 24H RETURN
# ============================================================

def calculate_signal_return(row):
    """
    Calculate future return in the direction of the signal.

    LONG:
        normal future return

    SHORT:
        inverse future return
    """

    future_return = row["future_24h_return"]

    if row["signal"] == 1:
        return future_return

    if row["signal"] == -1:
        return -future_return

    return None


train_signals["signal_return_24h"] = train_signals.apply(
    calculate_signal_return,
    axis=1
)

test_signals["signal_return_24h"] = test_signals.apply(
    calculate_signal_return,
    axis=1
)


# ============================================================
# REGIME + DIRECTION SUMMARY
# ============================================================

def regime_direction_summary(df):
    """
    Create regime-level statistics separately for LONG and SHORT.
    """

    summary = (
        df.groupby(["regime", "direction"])
        .agg(
            signals=("signal", "count"),

            avg_signal_return_24h=(
                "signal_return_24h",
                "mean"
            ),

            median_signal_return_24h=(
                "signal_return_24h",
                "median"
            ),

            positive_rate=(
                "signal_return_24h",
                lambda x: (x > 0).mean() * 100
            ),
        )
        .reset_index()
    )

    return summary


train_summary = regime_direction_summary(train_signals)
test_summary = regime_direction_summary(test_signals)


# ============================================================
# MERGE TRAIN AND TEST
# ============================================================

comparison = pd.merge(
    train_summary,
    test_summary,
    on=["regime", "direction"],
    how="outer",
    suffixes=("_train", "_test")
)


# ============================================================
# DISPLAY SETTINGS
# ============================================================

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)
pd.set_option("display.float_format", "{:.4f}".format)


# ============================================================
# HEADER
# ============================================================

print()
print("=" * 110)
print("TRAIN vs TEST REGIME COMPARISON BY DIRECTION")
print("=" * 110)

print()
print(
    f"TRAIN: {train['time'].min()} → {train['time'].max()}"
)

print(
    f"TEST : {test['time'].min()} → {test['time'].max()}"
)

print()
print(f"TRAIN signals: {len(train_signals)}")
print(f"TEST signals : {len(test_signals)}")

print()
print(
    "TRAIN LONG signals :",
    len(train_signals[train_signals["direction"] == "LONG"])
)

print(
    "TRAIN SHORT signals:",
    len(train_signals[train_signals["direction"] == "SHORT"])
)

print(
    "TEST LONG signals  :",
    len(test_signals[test_signals["direction"] == "LONG"])
)

print(
    "TEST SHORT signals :",
    len(test_signals[test_signals["direction"] == "SHORT"])
)


# ============================================================
# FULL COMPARISON
# ============================================================

print()
print("-" * 110)
print("FULL REGIME + DIRECTION COMPARISON")
print("-" * 110)

print(comparison.to_string(index=False))


# ============================================================
# SHORT-ONLY COMPARISON
# ============================================================

short_comparison = comparison[
    comparison["direction"] == "SHORT"
].copy()

print()
print("=" * 110)
print("SHORT-ONLY REGIME COMPARISON")
print("=" * 110)

print()
print(short_comparison.to_string(index=False))


# ============================================================
# LONG-ONLY COMPARISON
# ============================================================

long_comparison = comparison[
    comparison["direction"] == "LONG"
].copy()

print()
print("=" * 110)
print("LONG-ONLY REGIME COMPARISON")
print("=" * 110)

print()
print(long_comparison.to_string(index=False))


# ============================================================
# INTERPRETATION GUIDE
# ============================================================

print()
print("=" * 110)
print("INTERPRETATION GUIDE")
print("=" * 110)

print(
    """
avg_signal_return_24h:
    Average 24-hour return in the direction of the signal.

positive_rate:
    Percentage of signals whose 24-hour directional return was positive.

The important comparison is:

    SAME REGIME
        +
    SAME DIRECTION
        +
    TRAIN vs TEST

We are NOT selecting a regime yet.

We are only checking whether the behavior of the
same regime and same signal direction remains stable
between TRAIN and unseen TEST data.
"""
)

print("=" * 110)
