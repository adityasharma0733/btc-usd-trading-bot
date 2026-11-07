"""
TRAIN vs TEST SHORT-signal state comparison.

Purpose:
Compare the market conditions present when SHORT signals
occurred in TRAIN versus unseen TEST data.

This is a research script only.
It does NOT modify the strategy or backtester.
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
# CALCULATE MARKET-STATE VARIABLES
# ============================================================

data["atr_pct"] = (
    data["atr_14"] / data["close"]
) * 100

data["ema20_ema50_gap_pct"] = (
    (data["ema_20"] / data["ema_50"]) - 1
) * 100

data["price_ema20_gap_pct"] = (
    (data["close"] / data["ema_20"]) - 1
) * 100

data["price_ema200_gap_pct"] = (
    (data["close"] / data["ema_200"]) - 1
) * 100


# ============================================================
# RECENT MOMENTUM
# ============================================================

data["return_24h"] = (
    data["close"] / data["close"].shift(24) - 1
) * 100

data["return_48h"] = (
    data["close"] / data["close"].shift(48) - 1
) * 100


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
# VARIABLES TO COMPARE
# ============================================================

variables = [
    "close",
    "rsi_14",
    "adx",
    "atr_14",
    "atr_pct",
    "ema20_ema50_gap_pct",
    "price_ema20_gap_pct",
    "price_ema200_gap_pct",
    "return_24h",
    "return_48h",
]


# ============================================================
# SUMMARY FUNCTION
# ============================================================

def summarize(df):
    """
    Calculate descriptive statistics for SHORT signal states.
    """

    rows = []

    for column in variables:

        series = df[column].dropna()

        rows.append({
            "variable": column,
            "count": len(series),
            "mean": series.mean(),
            "median": series.median(),
            "std": series.std(),
            "min": series.min(),
            "p25": series.quantile(0.25),
            "p75": series.quantile(0.75),
            "max": series.max(),
        })

    return pd.DataFrame(rows)


train_summary = summarize(train_short)
test_summary = summarize(test_short)


# ============================================================
# MERGE TRAIN / TEST
# ============================================================

comparison = pd.merge(
    train_summary,
    test_summary,
    on="variable",
    suffixes=("_train", "_test")
)


# ============================================================
# MEAN SHIFT
# ============================================================

comparison["mean_shift"] = (
    comparison["mean_test"]
    - comparison["mean_train"]
)


# ============================================================
# MEDIAN SHIFT
# ============================================================

comparison["median_shift"] = (
    comparison["median_test"]
    - comparison["median_train"]
)


# ============================================================
# DISPLAY SETTINGS
# ============================================================

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)
pd.set_option("display.float_format", "{:.4f}".format)


# ============================================================
# HEADER
# ============================================================

print()
print("=" * 120)
print("TRAIN vs TEST SHORT-SIGNAL MARKET STATE COMPARISON")
print("=" * 120)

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
# FULL COMPARISON
# ============================================================

print()
print("-" * 120)
print("MARKET STATE VARIABLES")
print("-" * 120)

print(comparison.to_string(index=False))


# ============================================================
# COMPACT MEAN COMPARISON
# ============================================================

compact = comparison[
    [
        "variable",
        "mean_train",
        "mean_test",
        "mean_shift",
        "median_train",
        "median_test",
        "median_shift",
    ]
].copy()

print()
print("=" * 120)
print("COMPACT TRAIN vs TEST COMPARISON")
print("=" * 120)

print(compact.to_string(index=False))


# ============================================================
# INTERPRETATION GUIDE
# ============================================================

print()
print("=" * 120)
print("INTERPRETATION GUIDE")
print("=" * 120)

print(
    """
We are comparing ONLY the market state at the moment
a SHORT signal occurs.

Important variables:

rsi_14:
    Momentum / overbought-oversold state.

adx:
    Trend strength.

atr_pct:
    Volatility relative to price.

ema20_ema50_gap_pct:
    Short-term trend separation.

price_ema20_gap_pct:
    Distance of price from EMA20.

price_ema200_gap_pct:
    Distance of price from long-term EMA200.

return_24h:
    Recent 24-hour momentum.

return_48h:
    Recent 48-hour momentum.

mean_shift:
    TEST mean minus TRAIN mean.

median_shift:
    TEST median minus TRAIN median.

This is descriptive research.
We are NOT changing any strategy parameter from these results.
"""
)

print("=" * 120)
