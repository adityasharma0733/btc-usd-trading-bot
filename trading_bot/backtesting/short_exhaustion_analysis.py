"""
SHORT signal exhaustion analysis.

Purpose:
Study whether SHORT signals tend to occur after a large
downward move, and whether those signals subsequently
continue downward or reverse.

This is research only.
It does NOT modify the trading strategy or backtester.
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
# GENERATE STRATEGY SIGNALS
# ============================================================

data = generate_signals(data)


# ============================================================
# PRE-SIGNAL RETURNS
# ============================================================

data["past_6h_return"] = (
    data["close"] / data["close"].shift(6) - 1
) * 100

data["past_12h_return"] = (
    data["close"] / data["close"].shift(12) - 1
) * 100

data["past_24h_return"] = (
    data["close"] / data["close"].shift(24) - 1
) * 100

data["past_48h_return"] = (
    data["close"] / data["close"].shift(48) - 1
) * 100


# ============================================================
# POST-SIGNAL RETURNS
# ============================================================

data["future_6h_return"] = (
    data["close"].shift(-6) / data["close"] - 1
) * 100

data["future_12h_return"] = (
    data["close"].shift(-12) / data["close"] - 1
) * 100

data["future_24h_return"] = (
    data["close"].shift(-24) / data["close"] - 1
) * 100

data["future_48h_return"] = (
    data["close"].shift(-48) / data["close"] - 1
) * 100


# ============================================================
# SHORT-DIRECTIONAL FUTURE RETURNS
# ============================================================

# For a SHORT:
#
# price falling = positive
# price rising  = negative

data["short_future_6h"] = -data["future_6h_return"]
data["short_future_12h"] = -data["future_12h_return"]
data["short_future_24h"] = -data["future_24h_return"]
data["short_future_48h"] = -data["future_48h_return"]


# ============================================================
# TRAIN / TEST SPLIT
# ============================================================

split_index = int(len(data) * TRAIN_RATIO)

train = data.iloc[:split_index].copy()
test = data.iloc[split_index:].copy()


# ============================================================
# SHORT SIGNALS ONLY
# ============================================================

train_short = train[
    train["signal"] == -1
].copy()

test_short = test[
    test["signal"] == -1
].copy()


# ============================================================
# BUCKET FUNCTIONS
# ============================================================

def decline_bucket(value):
    """
    Bucket the magnitude of the previous decline.

    Example:
        -0.5%  -> small decline
        -2.0%  -> moderate decline
        -4.0%  -> large decline
        -8.0%  -> very large decline
    """

    if value > -1:
        return ">-1%"

    if value > -2:
        return "-1 to -2%"

    if value > -3:
        return "-2 to -3%"

    if value > -5:
        return "-3 to -5%"

    return "< -5%"


# ============================================================
# APPLY BUCKETS
# ============================================================

for df in [train_short, test_short]:

    df["past_6h_bucket"] = df[
        "past_6h_return"
    ].apply(decline_bucket)

    df["past_12h_bucket"] = df[
        "past_12h_return"
    ].apply(decline_bucket)

    df["past_24h_bucket"] = df[
        "past_24h_return"
    ].apply(decline_bucket)

    df["past_48h_bucket"] = df[
        "past_48h_return"
    ].apply(decline_bucket)


# ============================================================
# SUMMARY FUNCTION
# ============================================================

def summarize(df, bucket_column, future_column):
    """
    Calculate future SHORT-directional performance
    for each pre-signal decline bucket.
    """

    result = (
        df.groupby(bucket_column)
        .agg(
            signals=(future_column, "count"),

            avg_short_return=(
                future_column,
                "mean"
            ),

            median_short_return=(
                future_column,
                "median"
            ),

            positive_rate=(
                future_column,
                lambda x: (x > 0).mean() * 100
            ),
        )
        .reset_index()
    )

    return result


# ============================================================
# HEADER
# ============================================================

print()
print("=" * 115)
print("SHORT SIGNAL EXHAUSTION ANALYSIS")
print("=" * 115)

print()

print(
    f"TRAIN: {train['time'].min()} → {train['time'].max()}"
)

print(
    f"TEST : {test['time'].min()} → {test['time'].max()}"
)

print()

print(f"TRAIN SHORT signals: {len(train_short)}")
print(f"TEST SHORT signals : {len(test_short)}")


# ============================================================
# TRAIN — 6H
# ============================================================

print()
print("-" * 115)
print("TRAIN — PREVIOUS 6H DECLINE vs FUTURE 6H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        train_short,
        "past_6h_bucket",
        "short_future_6h"
    ).to_string(index=False)
)


# ============================================================
# TRAIN — 12H
# ============================================================

print()
print("-" * 115)
print("TRAIN — PREVIOUS 12H DECLINE vs FUTURE 12H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        train_short,
        "past_12h_bucket",
        "short_future_12h"
    ).to_string(index=False)
)


# ============================================================
# TRAIN — 24H
# ============================================================

print()
print("-" * 115)
print("TRAIN — PREVIOUS 24H DECLINE vs FUTURE 24H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        train_short,
        "past_24h_bucket",
        "short_future_24h"
    ).to_string(index=False)
)


# ============================================================
# TRAIN — 48H
# ============================================================

print()
print("-" * 115)
print("TRAIN — PREVIOUS 48H DECLINE vs FUTURE 48H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        train_short,
        "past_48h_bucket",
        "short_future_48h"
    ).to_string(index=False)
)


# ============================================================
# TEST — 6H
# ============================================================

print()
print("=" * 115)
print("TEST — PREVIOUS 6H DECLINE vs FUTURE 6H SHORT RETURN")
print("=" * 115)

print(
    summarize(
        test_short,
        "past_6h_bucket",
        "short_future_6h"
    ).to_string(index=False)
)


# ============================================================
# TEST — 12H
# ============================================================

print()
print("-" * 115)
print("TEST — PREVIOUS 12H DECLINE vs FUTURE 12H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        test_short,
        "past_12h_bucket",
        "short_future_12h"
    ).to_string(index=False)
)


# ============================================================
# TEST — 24H
# ============================================================

print()
print("-" * 115)
print("TEST — PREVIOUS 24H DECLINE vs FUTURE 24H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        test_short,
        "past_24h_bucket",
        "short_future_24h"
    ).to_string(index=False)
)


# ============================================================
# TEST — 48H
# ============================================================

print()
print("-" * 115)
print("TEST — PREVIOUS 48H DECLINE vs FUTURE 48H SHORT RETURN")
print("-" * 115)

print(
    summarize(
        test_short,
        "past_48h_bucket",
        "short_future_48h"
    ).to_string(index=False)
)


# ============================================================
# INTERPRETATION
# ============================================================

print()
print("=" * 115)
print("INTERPRETATION")
print("=" * 115)

print(
    """
For SHORT signals:

    Positive short return
        = price fell after the signal
        = favorable for the SHORT

    Negative short return
        = price rose after the signal
        = unfavorable for the SHORT

The key question is whether increasingly large
pre-signal declines are followed by weaker or negative
SHORT returns.

If that relationship appears in TRAIN and survives
in TEST, it supports the exhaustion hypothesis.

If it only appears in TRAIN, it is not a validated edge.

This script is descriptive research only.
No trading parameters are changed.
"""
)

print("=" * 115)