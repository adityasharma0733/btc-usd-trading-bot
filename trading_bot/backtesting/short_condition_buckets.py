"""
TRAIN-derived SHORT condition bucket analysis.

Purpose:
Study how SHORT signals behave across different levels of:

1. ADX
2. Price distance from EMA200
3. ATR percentage

The analysis is descriptive.

IMPORTANT:
- No strategy parameters are changed.
- TEST is not used to select thresholds.
- TRAIN is analyzed first.
- TEST is only shown afterward for validation.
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
# GENERATE THE SAME SIGNALS AS THE STRATEGY
# ============================================================

data = generate_signals(data)


# ============================================================
# MARKET-STATE VARIABLES
# ============================================================

data["atr_pct"] = (
    data["atr_14"] / data["close"]
) * 100

data["price_ema200_gap_pct"] = (
    (data["close"] / data["ema_200"]) - 1
) * 100

data["future_24h_return"] = (
    data["close"].shift(-24) / data["close"] - 1
) * 100


# ============================================================
# SIGNAL-DIRECTIONAL RETURN
# ============================================================

# We are studying SHORT signals only.
#
# If price rises after a SHORT signal:
#     bad for the short
#
# If price falls:
#     good for the short
#
# Therefore:
#
# directional short return = - future price return

data["short_return_24h"] = (
    -data["future_24h_return"]
)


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

def adx_bucket(value):
    if value < 25:
        return "20-25"

    if value < 30:
        return "25-30"

    if value < 35:
        return "30-35"

    if value < 40:
        return "35-40"

    return "40+"


def ema200_bucket(value):
    if value >= -1:
        return "0 to -1%"

    if value >= -2:
        return "-1 to -2%"

    if value >= -3:
        return "-2 to -3%"

    if value >= -5:
        return "-3 to -5%"

    return "< -5%"


def atr_bucket(value):
    if value < 0.50:
        return "< 0.50%"

    if value < 0.75:
        return "0.50-0.75%"

    if value < 1.00:
        return "0.75-1.00%"

    return ">= 1.00%"


# ============================================================
# APPLY BUCKETS
# ============================================================

for df in [train_short, test_short]:

    df["adx_bucket"] = df["adx"].apply(
        adx_bucket
    )

    df["ema200_bucket"] = df[
        "price_ema200_gap_pct"
    ].apply(
        ema200_bucket
    )

    df["atr_bucket"] = df[
        "atr_pct"
    ].apply(
        atr_bucket
    )


# ============================================================
# SUMMARY FUNCTION
# ============================================================

def summarize(df, column):
    """
    Summarize SHORT 24h directional returns
    within a condition bucket.
    """

    result = (
        df.groupby(column)
        .agg(
            signals=("short_return_24h", "count"),

            avg_return_24h=(
                "short_return_24h",
                "mean"
            ),

            median_return_24h=(
                "short_return_24h",
                "median"
            ),

            positive_rate=(
                "short_return_24h",
                lambda x: (x > 0).mean() * 100
            ),
        )
        .reset_index()
    )

    return result


# ============================================================
# TRAIN ANALYSIS
# ============================================================

print()
print("=" * 110)
print("TRAIN SHORT CONDITION ANALYSIS")
print("=" * 110)

print()

print(
    f"TRAIN: {train['time'].min()} → {train['time'].max()}"
)

print(
    f"SHORT signals: {len(train_short)}"
)


# ============================================================
# ADX — TRAIN
# ============================================================

print()
print("-" * 110)
print("1. ADX BUCKETS — TRAIN")
print("-" * 110)

train_adx = summarize(
    train_short,
    "adx_bucket"
)

print(
    train_adx.to_string(index=False)
)


# ============================================================
# EMA200 DISTANCE — TRAIN
# ============================================================

print()
print("-" * 110)
print("2. PRICE vs EMA200 — TRAIN")
print("-" * 110)

train_ema200 = summarize(
    train_short,
    "ema200_bucket"
)

print(
    train_ema200.to_string(index=False)
)


# ============================================================
# ATR — TRAIN
# ============================================================

print()
print("-" * 110)
print("3. ATR % BUCKETS — TRAIN")
print("-" * 110)

train_atr = summarize(
    train_short,
    "atr_bucket"
)

print(
    train_atr.to_string(index=False)
)


# ============================================================
# TEST ANALYSIS
# ============================================================

print()
print("=" * 110)
print("TEST SHORT CONDITION ANALYSIS")
print("=" * 110)

print()

print(
    f"TEST: {test['time'].min()} → {test['time'].max()}"
)

print(
    f"SHORT signals: {len(test_short)}"
)


# ============================================================
# ADX — TEST
# ============================================================

print()
print("-" * 110)
print("1. ADX BUCKETS — TEST")
print("-" * 110)

test_adx = summarize(
    test_short,
    "adx_bucket"
)

print(
    test_adx.to_string(index=False)
)


# ============================================================
# EMA200 DISTANCE — TEST
# ============================================================

print()
print("-" * 110)
print("2. PRICE vs EMA200 — TEST")
print("-" * 110)

test_ema200 = summarize(
    test_short,
    "ema200_bucket"
)

print(
    test_ema200.to_string(index=False)
)


# ============================================================
# ATR — TEST
# ============================================================

print()
print("-" * 110)
print("3. ATR % BUCKETS — TEST")
print("-" * 110)

test_atr = summarize(
    test_short,
    "atr_bucket"
)

print(
    test_atr.to_string(index=False)
)


# ============================================================
# IMPORTANT NOTE
# ============================================================

print()
print("=" * 110)
print("RESEARCH NOTE")
print("=" * 110)

print(
    """
TRAIN is the hypothesis-generation dataset.

TEST is the validation dataset.

Do NOT select a threshold simply because it looks good
in TEST.

We are looking for relationships that:

1. Exist in TRAIN,
2. Have a reasonable sample size,
3. Have a sensible market interpretation,
4. And remain directionally similar in TEST.

This script does not change the trading strategy.
"""
)

print("=" * 110)
