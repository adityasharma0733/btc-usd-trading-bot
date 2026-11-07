"""
Market regime classification.

The regime engine describes the market.

It does NOT decide whether a trade is profitable.
"""

import pandas as pd


def classify_regime(data: pd.DataFrame) -> pd.DataFrame:

    data = data.copy()

    # ========================================================
    # TREND STRENGTH
    # ========================================================

    data["trend_regime"] = "WEAK"

    data.loc[
        data["adx"] >= 25,
        "trend_regime"
    ] = "MODERATE"

    data.loc[
        data["adx"] >= 30,
        "trend_regime"
    ] = "STRONG"

    # ========================================================
    # LONG-TERM DIRECTION
    # ========================================================

    data["direction_regime"] = "BEAR"

    data.loc[
        data["close"] >= data["ema_200"],
        "direction_regime"
    ] = "BULL"

    # ========================================================
    # VOLATILITY
    # ========================================================

    data["atr_pct"] = (
        data["atr_14"]
        /
        data["close"]
        *
        100
    )

    # Use rolling market-relative volatility.
    # This avoids hard-coding the old TRAIN thresholds.

    rolling_median = (
        data["atr_pct"]
        .rolling(
            window=500,
            min_periods=100
        )
        .median()
    )

    data["volatility_regime"] = "NORMAL"

    data.loc[
        data["atr_pct"] < rolling_median * 0.75,
        "volatility_regime"
    ] = "LOW"

    data.loc[
        data["atr_pct"] > rolling_median * 1.50,
        "volatility_regime"
    ] = "HIGH"

    # ========================================================
    # COMBINED REGIME LABEL
    # ========================================================

    data["regime"] = (
        data["trend_regime"]
        + "_"
        + data["direction_regime"]
        + "_"
        + data["volatility_regime"]
    )

    return data