import pandas as pd
from pathlib import Path

from trading_bot.features.indicators import calculate_indicators


# Find the project root automatically
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = PROJECT_ROOT / "trading_bot" / "data" / "BTCUSD_1h.csv"


# Load BTCUSD candle data
data = pd.read_csv(DATA_FILE)

# Add indicators
data = calculate_indicators(data)

print("\n==============================")
print("INDICATOR TEST")
print("==============================")

print("\nColumns:")
print(data.columns.tolist())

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

print("\n==============================")
print("INDICATOR TEST COMPLETE")
print("==============================")