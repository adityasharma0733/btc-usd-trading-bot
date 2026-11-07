"""
Out-of-sample regime analysis.

IMPORTANT:
This file does NOT optimize the strategy.

It evaluates the frozen hypotheses discovered from TRAIN
against the clean TEST trades.
"""

import pandas as pd


# ============================================================
# FILE PATHS
# ============================================================

FEATURES_FILE = "trading_bot/data/BTCUSD_1h_features.csv"
TRADES_FILE = "trading_bot/backtesting/results/trades_test.csv"


# ============================================================
# LOAD DATA
# ============================================================

print("=" * 60)
print("OUT-OF-SAMPLE REGIME ANALYSIS")
print("=" * 60)

print("\nLoading feature data:")
print(FEATURES_FILE)

features = pd.read_csv(FEATURES_FILE)

print("\nLoading clean TEST trades:")
print(TRADES_FILE)

trades = pd.read_csv(TRADES_FILE)


# ============================================================
# DATETIME CONVERSION
# ============================================================

features["time"] = pd.to_datetime(features["time"], utc=True)

trades["entry_time"] = pd.to_datetime(
    trades["entry_time"],
    utc=True
)


# ============================================================
# PREPARE REGIME VARIABLES
# ============================================================

features["trend_regime"] = "WEAK"

features.loc[
    features["adx"] >= 25,
    "trend_regime"
] = "MODERATE"

features.loc[
    features["adx"] >= 30,
    "trend_regime"
] = "STRONG"


features["direction_regime"] = "BEAR"

features.loc[
    features["close"] >= features["ema_200"],
    "direction_regime"
] = "BULL"


features["atr_pct"] = (
    features["atr_14"]
    / features["close"]
    * 100
)


# ============================================================
# TRAIN-DERIVED VOLATILITY THRESHOLDS
# ============================================================
#
# These thresholds were established BEFORE TEST.
#
# LOW      <= 0.533%
# NORMAL   0.533% - 0.744%
# HIGH     > 0.744%
#
# DO NOT CHANGE THESE VALUES USING TEST DATA.
# ============================================================

features["volatility_regime"] = "NORMAL"

features.loc[
    features["atr_pct"] <= 0.533,
    "volatility_regime"
] = "LOW"

features.loc[
    features["atr_pct"] > 0.744,
    "volatility_regime"
] = "HIGH"


# ============================================================
# COMBINED REGIME
# ============================================================

features["regime"] = (
    features["trend_regime"]
    + "_"
    + features["direction_regime"]
    + "_"
    + features["volatility_regime"]
)


# ============================================================
# ADD EMA200 DISTANCE
# ============================================================

features["ema200_distance_pct"] = (
    (features["close"] - features["ema_200"])
    / features["ema_200"]
    * 100
)


# ============================================================
# MERGE REGIME INFORMATION INTO TRADES
# ============================================================

regime_columns = [
    "time",
    "adx",
    "rsi_14",
    "atr_14",
    "atr_pct",
    "ema200_distance_pct",
    "trend_regime",
    "direction_regime",
    "volatility_regime",
    "regime",
]

trade_data = trades.merge(
    features[regime_columns],
    left_on="entry_time",
    right_on="time",
    how="left",
)


# ============================================================
# DATA CHECK
# ============================================================

missing = trade_data["regime"].isna().sum()

print("\n============================================================")
print("DATA CHECK")
print("============================================================")

print(f"TEST trades              : {len(trade_data)}")
print(f"Missing regime values    : {missing}")


if missing > 0:
    print("\nERROR: Some trades could not be matched to feature data.")
    raise SystemExit


# ============================================================
# HELPER FUNCTION
# ============================================================

def analyze_group(data, column):
    """
    Calculate TEST performance for each group.
    """

    rows = []

    for name, group in data.groupby(column, dropna=False):

        trades_count = len(group)

        wins = (group["net_pnl"] > 0).sum()
        losses = (group["net_pnl"] <= 0).sum()

        total_profit = group.loc[
            group["net_pnl"] > 0,
            "net_pnl"
        ].sum()

        total_loss = -group.loc[
            group["net_pnl"] <= 0,
            "net_pnl"
        ].sum()

        if total_loss > 0:
            profit_factor = total_profit / total_loss
        else:
            profit_factor = float("inf")

        rows.append({
            column: name,
            "trades": trades_count,
            "wins": wins,
            "losses": losses,
            "win_rate_%": (
                wins / trades_count * 100
                if trades_count > 0
                else 0
            ),
            "profit_factor": profit_factor,
            "avg_R": group["R"].mean(),
            "total_pnl": group["net_pnl"].sum(),
        })

    return pd.DataFrame(rows)


# ============================================================
# 1. TREND REGIME
# ============================================================

print("\n============================================================")
print("1. TREND REGIME")
print("============================================================")

trend_results = analyze_group(
    trade_data,
    "trend_regime"
)

print(
    trend_results.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# 2. DIRECTION REGIME
# ============================================================

print("\n============================================================")
print("2. DIRECTION REGIME")
print("============================================================")

direction_results = analyze_group(
    trade_data,
    "direction_regime"
)

print(
    direction_results.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# 3. VOLATILITY REGIME
# ============================================================

print("\n============================================================")
print("3. VOLATILITY REGIME")
print("============================================================")

volatility_results = analyze_group(
    trade_data,
    "volatility_regime"
)

print(
    volatility_results.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# 4. COMBINED REGIME
# ============================================================

print("\n============================================================")
print("4. COMBINED REGIME")
print("============================================================")

combined_results = analyze_group(
    trade_data,
    "regime"
)

print(
    combined_results.sort_values(
        "trades",
        ascending=False
    ).to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# 5. EMA200 DISTANCE
# ============================================================

print("\n============================================================")
print("5. EMA200 DISTANCE")
print("============================================================")

trade_data["ema200_bucket"] = "UNKNOWN"

trade_data.loc[
    trade_data["ema200_distance_pct"] < -5,
    "ema200_bucket"
] = "< -5%"

trade_data.loc[
    (
        (trade_data["ema200_distance_pct"] >= -5)
        &
        (trade_data["ema200_distance_pct"] < -2)
    ),
    "ema200_bucket"
] = "-5% to -2%"

trade_data.loc[
    (
        (trade_data["ema200_distance_pct"] >= -2)
        &
        (trade_data["ema200_distance_pct"] <= 0)
    ),
    "ema200_bucket"
] = "-2% to 0%"

trade_data.loc[
    trade_data["ema200_distance_pct"] > 0,
    "ema200_bucket"
] = "> 0%"


ema_results = analyze_group(
    trade_data,
    "ema200_bucket"
)

print(
    ema_results.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# 6. ADX BUCKETS
# ============================================================

print("\n============================================================")
print("6. ADX BUCKETS")
print("============================================================")

trade_data["adx_bucket"] = "UNKNOWN"

trade_data.loc[
    trade_data["adx"] < 20,
    "adx_bucket"
] = "<20"

trade_data.loc[
    (
        (trade_data["adx"] >= 20)
        &
        (trade_data["adx"] < 25)
    ),
    "adx_bucket"
] = "20-25"

trade_data.loc[
    (
        (trade_data["adx"] >= 25)
        &
        (trade_data["adx"] < 30)
    ),
    "adx_bucket"
] = "25-30"

trade_data.loc[
    trade_data["adx"] >= 30,
    "adx_bucket"
] = ">30"


adx_results = analyze_group(
    trade_data,
    "adx_bucket"
)

print(
    adx_results.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# ============================================================
# SAVE RESULTS
# ============================================================

output_file = (
    "trading_bot/backtesting/results/"
    "regime_test_analysis.csv"
)

trade_data.to_csv(
    output_file,
    index=False
)

print("\n============================================================")
print("ANALYSIS COMPLETE")
print("============================================================")

print("\nDetailed TEST regime data saved to:")
print(output_file)