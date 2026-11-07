import pandas as pd
from pathlib import Path

from ta.trend import EMAIndicator, ADXIndicator
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "trading_bot"
    / "data"
    / "BTCUSD_1h.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "trading_bot"
    / "data"
    / "BTCUSD_1h_features.csv"
)


# ============================================================
# INDICATOR CALCULATION
# ============================================================

def calculate_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate the indicators used by the trading strategy.

    Input:
        DataFrame containing:
            time
            open
            high
            low
            close
            volume

    Returns:
        DataFrame containing the original market data
        plus:

            ema_20
            ema_50
            ema_200
            rsi_14
            atr_14
            adx
    """

    data = data.copy()

    required_columns = [
        "time",
        "open",
        "high",
        "low",
        "close",
        "volume",
    ]

    for column in required_columns:
        if column not in data.columns:
            raise ValueError(
                f"Missing required column: {column}"
            )

    data["time"] = pd.to_datetime(
        data["time"],
        utc=True,
    )

    data = (
        data
        .sort_values("time")
        .reset_index(drop=True)
    )

    # ========================================================
    # EMA
    # ========================================================

    data["ema_20"] = EMAIndicator(
        close=data["close"],
        window=20
    ).ema_indicator()

    data["ema_50"] = EMAIndicator(
        close=data["close"],
        window=50
    ).ema_indicator()

    data["ema_200"] = EMAIndicator(
        close=data["close"],
        window=200
    ).ema_indicator()

    # ========================================================
    # RSI
    # ========================================================

    data["rsi_14"] = RSIIndicator(
        close=data["close"],
        window=14
    ).rsi()

    # ========================================================
    # ATR
    # ========================================================

    atr = AverageTrueRange(
        high=data["high"],
        low=data["low"],
        close=data["close"],
        window=14
    )

    data["atr_14"] = (
        atr.average_true_range()
    )

    # ========================================================
    # ADX
    # ========================================================

    adx = ADXIndicator(
        high=data["high"],
        low=data["low"],
        close=data["close"],
        window=14
    )

    data["adx"] = adx.adx()

    return data


# ============================================================
# HISTORICAL FEATURE GENERATION
# ============================================================

if __name__ == "__main__":

    print("=" * 50)
    print("GENERATING BTCUSD FEATURES")
    print("=" * 50)

    print("\nReading:")
    print(INPUT_FILE)

    data = pd.read_csv(INPUT_FILE)

    data = calculate_indicators(data)

    # ========================================================
    # SAVE
    # ========================================================

    data.to_csv(
        OUTPUT_FILE,
        index=False
    )

    # ========================================================
    # TEST OUTPUT
    # ========================================================

    print("\nFeatures generated successfully!")

    print("\nColumns:")
    print(data.columns.tolist())

    print("\nTotal candles:")
    print(len(data))

    print("\nLast 10 candles:")

    print(
        data[
            [
                "time",
                "close",
                "ema_20",
                "ema_50",
                "ema_200",
                "rsi_14",
                "atr_14",
                "adx"
            ]
        ].tail(10)
    )

    print("\nMissing values:")

    print(
        data[
            [
                "ema_20",
                "ema_50",
                "ema_200",
                "rsi_14",
                "atr_14",
                "adx"
            ]
        ].isna().sum()
    )

    print("\nSaved to:")
    print(OUTPUT_FILE)

    print("\n" + "=" * 50)
    print("FEATURE GENERATION COMPLETE")
    print("=" * 50)