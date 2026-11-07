"""
Signal generation engine.

This module generates LONG / SHORT / NO-TRADE signals.

It does NOT:
- calculate position size
- place orders
- calculate P&L
- manage stops
- manage targets
"""

import pandas as pd

from trading_bot.config.strategy_config import (
    LONG_ONLY,
    SHORT_ONLY,
    EMA_FAST,
    EMA_SLOW,
    EMA_TREND,
    ADX_MIN,
    RSI_MAX,
    NO_TRADE_HOURS,
)


def generate_signals(data: pd.DataFrame) -> pd.DataFrame:
    """
    Generate trading signals.

    Returns:
        DataFrame containing a 'signal' column.

        1  = LONG
       -1  = SHORT
        0  = NO TRADE
    """

    data = data.copy()

    # ========================================================
    # INITIALIZE SIGNAL
    # ========================================================

    data["signal"] = 0

    # ========================================================
    # LONG CONDITION
    #
    # This matches the verified backtester.
    # ========================================================

    long_condition = (
        (data[f"ema_{EMA_FAST}"] > data[f"ema_{EMA_SLOW}"])
        &
        (data["close"] > data[f"ema_{EMA_FAST}"])
        &
        (data["adx"] > ADX_MIN)
    )

    # ========================================================
    # SHORT CONDITION
    #
    # This matches the verified backtester.
    # ========================================================

    short_condition = (
        (data[f"ema_{EMA_FAST}"] < data[f"ema_{EMA_SLOW}"])
        &
        (data["close"] < data[f"ema_{EMA_FAST}"])
        &
        (data["close"] < data[f"ema_{EMA_TREND}"])
        &
        (data["adx"] > ADX_MIN)
    )

    # ========================================================
    # OPTIONAL RSI FILTER
    # ========================================================

    if RSI_MAX is not None:

        short_condition = (
            short_condition
            &
            (data["rsi_14"] < RSI_MAX)
        )

    # ========================================================
    # APPLY DIRECTION SETTINGS
    # ========================================================

    if not LONG_ONLY and not SHORT_ONLY:

        data.loc[
            long_condition,
            "signal"
        ] = 1

        data.loc[
            short_condition,
            "signal"
        ] = -1

    elif LONG_ONLY:

        data.loc[
            long_condition,
            "signal"
        ] = 1

    elif SHORT_ONLY:

        data.loc[
            short_condition,
            "signal"
        ] = -1

    # ========================================================
    # NO-TRADE HOURS
    # ========================================================

    if NO_TRADE_HOURS:

        hours = data["time"].dt.hour

        data.loc[
            hours.isin(NO_TRADE_HOURS),
            "signal"
        ] = 0

    return data