"""
TRAIN vs TEST market-state analysis.

Purpose:
    Compare the market environment between the training period
    and the clean out-of-sample testing period.

IMPORTANT:
    This script does NOT optimize the strategy.
    It does NOT change any trading parameters.
"""

import pandas as pd
import numpy as np


# ============================================================
# FILE
# ============================================================

FEATURES_FILE = "trading_bot/data/BTCUSD_1h_features.csv"


# ============================================================
# LOAD DATA
# ============================================================

print("=" * 60)
print("TRAIN vs TEST MARKET STATE ANALYSIS")
print("=" * 60)

print("\nLoading:")
print(FEATURES_FILE)

data = pd.read_csv(FEATURES_FILE)

data["time"] = pd.to_datetime(
    data["time"],
    utc=True
)


# ============================================================
# SAME CHRONOLOGICAL SPLIT AS BACKTESTER
# ============================================================

split_index = int(len(data) * 0.70)

train = data.iloc[:split_index].copy()
test = data.iloc[split_index:].copy()


print("\n============================================================")
print("PERIODS")
print("============================================================")

print("\nTRAIN:")
print(f"Candles : {len(train)}")
print(f"Start   : {train['time'].iloc[0]}")
print(f"End     : {train['time'].iloc[-1]}")

print("\nTEST:")
print(f"Candles : {len(test)}")
print(f"Start   : {test['time'].iloc[0]}")
print(f"End     : {test['time'].iloc[-1]}")


# ============================================================
# ADD MARKET VARIABLES
# ============================================================

for df in [train, test]:

    # EMA distance
    df["ema20_50_distance_pct"] = (
        (df["ema_20"] - df["ema_50"])
        / df["ema_50"]
        * 100
    )

    df["price_ema20_distance_pct"] = (
        (df["close"] - df["ema_20"])
        / df["ema_20"]
        * 100
    )

    df["price_ema200_distance_pct"] = (
        (df["close"] - df["ema_200"])
        / df["ema_200"]
        * 100
    )

    # Volatility
    df["atr_pct"] = (
        df["atr_14"]
        / df["close"]
        * 100
    )

    # Forward returns
    df["return_6h"] = (
        df["close"].shift(-6)
        / df["close"]
        - 1
    ) * 100

    df["return_12h"] = (
        df["close"].shift(-12)
        / df["close"]
        - 1
    ) * 100

    df["return_24h"] = (
        df["close"].shift(-24)
        / df["close"]
        - 1
    ) * 100

    df["return_48h"] = (
        df["close"].shift(-48)
        / df["close"]
        - 1
    ) * 100


# ============================================================
# SUMMARY FUNCTION
# ============================================================

def summarize(df):
    """
    Return descriptive statistics for the market state.
    """

    metrics = [
        "close",
        "rsi_14",
        "adx",
        "atr_14",
        "atr_pct",
        "ema20_50_distance_pct",
        "price_ema20_distance_pct",
        "price_ema200_distance_pct",
        "return_6h",
        "return_12h",
        "return_24h",
        "return_48h",
    ]

    rows = []

    for metric in metrics:

        values = df[metric].dropna()

        rows.append({
            "metric": metric,
            "mean": values.mean(),
            "median": values.median(),
            "std": values.std(),
            "min": values.min(),
            "max": values.max(),
        })

    return pd.DataFrame(rows)


# ============================================================
# TRAIN SUMMARY
# ============================================================

train_summary = summarize(train)

print("\n============================================================")
print("TRAIN MARKET STATE")
print("============================================================")

print(
    train_summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# TEST SUMMARY
# ============================================================

test_summary = summarize(test)

print("\n============================================================")
print("TEST MARKET STATE")
print("============================================================")

print(
    test_summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# TRAIN vs TEST COMPARISON
# ============================================================

comparison = train_summary.merge(
    test_summary,
    on="metric",
    suffixes=("_train", "_test")
)

comparison["mean_change"] = (
    comparison["mean_test"]
    - comparison["mean_train"]
)

comparison["median_change"] = (
    comparison["median_test"]
    - comparison["median_train"]
)


print("\n============================================================")
print("TRAIN vs TEST CHANGE")
print("============================================================")

print(
    comparison[
        [
            "metric",
            "mean_train",
            "mean_test",
            "mean_change",
            "median_train",
            "median_test",
            "median_change",
        ]
    ].to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# MARKET DIRECTION DISTRIBUTION
# ============================================================

def direction_stats(df):

    bull = (
        df["close"] >= df["ema_200"]
    ).sum()

    bear = (
        df["close"] < df["ema_200"]
    ).sum()

    total = len(df)

    return {
        "BULL": bull,
        "BEAR": bear,
        "BULL_%": bull / total * 100,
        "BEAR_%": bear / total * 100,
    }


train_direction = direction_stats(train)
test_direction = direction_stats(test)


print("\n============================================================")
print("DIRECTION DISTRIBUTION")
print("============================================================")

print("\nTRAIN:")
print(train_direction)

print("\nTEST:")
print(test_direction)


# ============================================================
# EMA20 / EMA50 TREND DISTRIBUTION
# ============================================================

def trend_stats(df):

    bullish = (
        df["ema_20"] > df["ema_50"]
    ).sum()

    bearish = (
        df["ema_20"] < df["ema_50"]
    ).sum()

    total = len(df)

    return {
        "EMA20>EMA50": bullish,
        "EMA20<EMA50": bearish,
        "bullish_%": bullish / total * 100,
        "bearish_%": bearish / total * 100,
    }


train_trend = trend_stats(train)
test_trend = trend_stats(test)


print("\n============================================================")
print("EMA20 / EMA50 DISTRIBUTION")
print("============================================================")

print("\nTRAIN:")
print(train_trend)

print("\nTEST:")
print(test_trend)


# ============================================================
# ADX DISTRIBUTION
# ============================================================

def adx_stats(df):

    weak = (df["adx"] < 20).sum()

    moderate = (
        (df["adx"] >= 20)
        &
        (df["adx"] < 25)
    ).sum()

    strong = (
        (df["adx"] >= 25)
        &
        (df["adx"] < 30)
    ).sum()

    very_strong = (
        df["adx"] >= 30
    ).sum()

    total = len(df)

    return {
        "<20_%": weak / total * 100,
        "20-25_%": moderate / total * 100,
        "25-30_%": strong / total * 100,
        ">=30_%": very_strong / total * 100,
    }


train_adx = adx_stats(train)
test_adx = adx_stats(test)


print("\n============================================================")
print("ADX DISTRIBUTION")
print("============================================================")

print("\nTRAIN:")
print(train_adx)

print("\nTEST:")
print(test_adx)


# ============================================================
# RSI DISTRIBUTION
# ============================================================

def rsi_stats(df):

    oversold = (
        df["rsi_14"] < 30
    ).sum()

    low = (
        (df["rsi_14"] >= 30)
        &
        (df["rsi_14"] < 40)
    ).sum()

    neutral = (
        (df["rsi_14"] >= 40)
        &
        (df["rsi_14"] <= 60)
    ).sum()

    high = (
        df["rsi_14"] > 60
    ).sum()

    total = len(df)

    return {
        "<30_%": oversold / total * 100,
        "30-40_%": low / total * 100,
        "40-60_%": neutral / total * 100,
        ">60_%": high / total * 100,
    }


train_rsi = rsi_stats(train)
test_rsi = rsi_stats(test)


print("\n============================================================")
print("RSI DISTRIBUTION")
print("============================================================")

print("\nTRAIN:")
print(train_rsi)

print("\nTEST:")
print(test_rsi)


# ============================================================
# VOLATILITY DISTRIBUTION
# ============================================================

# These are descriptive thresholds only.
# They are NOT strategy parameters.

def volatility_stats(df):

    low = (
        df["atr_pct"] <= 0.533
    ).sum()

    normal = (
        (df["atr_pct"] > 0.533)
        &
        (df["atr_pct"] <= 0.744)
    ).sum()

    high = (
        df["atr_pct"] > 0.744
    ).sum()

    total = len(df)

    return {
        "LOW_%": low / total * 100,
        "NORMAL_%": normal / total * 100,
        "HIGH_%": high / total * 100,
    }


train_volatility = volatility_stats(train)
test_volatility = volatility_stats(test)


print("\n============================================================")
print("VOLATILITY DISTRIBUTION")
print("============================================================")

print("\nTRAIN:")
print(train_volatility)

print("\nTEST:")
print(test_volatility)


# ============================================================
# SAVE
# ============================================================

output_file = (
    "trading_bot/backtesting/results/"
    "market_state_analysis.csv"
)

comparison.to_csv(
    output_file,
    index=False
)


print("\n============================================================")
print("ANALYSIS COMPLETE")
print("============================================================")

print("\nComparison saved to:")
print(output_file)