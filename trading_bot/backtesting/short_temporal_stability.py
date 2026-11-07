"""
SHORT temporal stability analysis.

Purpose:
Divide the dataset into chronological periods and measure
whether SHORT signal behavior deteriorated gradually or
changed sharply between TRAIN and TEST.

Research only.
No strategy parameters are changed.
"""

import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals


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
# GENERATE SIGNALS
# ============================================================

data = generate_signals(data)


# ============================================================
# FUTURE RETURNS
# ============================================================

data["future_6h"] = (
    data["close"].shift(-6) / data["close"] - 1
) * 100

data["future_12h"] = (
    data["close"].shift(-12) / data["close"] - 1
) * 100

data["future_24h"] = (
    data["close"].shift(-24) / data["close"] - 1
) * 100

data["future_48h"] = (
    data["close"].shift(-48) / data["close"] - 1
) * 100


# ============================================================
# PRE-SIGNAL RETURNS
# ============================================================

data["past_24h"] = (
    data["close"] / data["close"].shift(24) - 1
) * 100

data["past_48h"] = (
    data["close"] / data["close"].shift(48) - 1
) * 100


# ============================================================
# SHORT SIGNALS
# ============================================================

short = data[data["signal"] == -1].copy()

short["short_6h"] = -short["future_6h"]
short["short_12h"] = -short["future_12h"]
short["short_24h"] = -short["future_24h"]
short["short_48h"] = -short["future_48h"]


# ============================================================
# CREATE SIX CHRONOLOGICAL PERIODS
# ============================================================

start = data["time"].min()
end = data["time"].max()

total_hours = (
    end - start
).total_seconds() / 3600

period_length = total_hours / 6

period_edges = [
    start + pd.Timedelta(hours=period_length * i)
    for i in range(7)
]


def assign_period(timestamp):

    for i in range(6):

        if (
            timestamp >= period_edges[i]
            and timestamp < period_edges[i + 1]
        ):
            return f"P{i + 1}"

    if timestamp == period_edges[-1]:
        return "P6"

    return None


short["period"] = short["time"].apply(assign_period)


# ============================================================
# PERIOD DATE RANGES
# ============================================================

print()
print("=" * 115)
print("SHORT TEMPORAL STABILITY ANALYSIS")
print("=" * 115)

print()

print("PERIODS:")

for i in range(6):

    print(
        f"P{i + 1}: "
        f"{period_edges[i]} → "
        f"{period_edges[i + 1] - pd.Timedelta(hours=1)}"
    )


# ============================================================
# SUMMARY
# ============================================================

summary = (
    short.groupby("period")
    .agg(
        signals=("signal", "count"),

        avg_short_6h=("short_6h", "mean"),
        avg_short_12h=("short_12h", "mean"),
        avg_short_24h=("short_24h", "mean"),
        avg_short_48h=("short_48h", "mean"),

        positive_24h=(
            "short_24h",
            lambda x: (x > 0).mean() * 100
        ),

        positive_48h=(
            "short_48h",
            lambda x: (x > 0).mean() * 100
        ),

        avg_past_24h=("past_24h", "mean"),
        avg_past_48h=("past_48h", "mean"),
    )
    .reset_index()
)


# ============================================================
# DISPLAY
# ============================================================

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)
pd.set_option("display.float_format", "{:.4f}".format)


print()
print("-" * 115)
print("SHORT PERFORMANCE BY CHRONOLOGICAL PERIOD")
print("-" * 115)

print(
    summary.to_string(index=False)
)


# ============================================================
# TRAIN / TEST MARKER
# ============================================================

print()
print("=" * 115)
print("TRAIN / TEST CONTEXT")
print("=" * 115)

print(
    """
The chronological periods are not used to optimize the strategy.

The purpose is to observe whether SHORT behavior:

1. remains relatively stable,
2. gradually deteriorates,
3. or changes sharply around the TRAIN → TEST boundary.

The final period is not automatically considered
better or worse; it is simply later in time.
"""
)

print("=" * 115)
