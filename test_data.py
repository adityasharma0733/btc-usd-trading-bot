import pandas as pd
from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

DATA_FILE = Path("trading_bot/data/BTCUSD_1h.csv")


# ==========================================
# LOAD DATA
# ==========================================

print("=" * 50)
print("        DELTA BTCUSD DATA TEST")
print("=" * 50)

if not DATA_FILE.exists():
    print("\nERROR: Data file not found!")
    print("Expected file:")
    print(DATA_FILE)
    raise SystemExit

data = pd.read_csv(DATA_FILE)

# Convert time column to datetime
data["time"] = pd.to_datetime(data["time"], utc=True)

# Sort by time
data = data.sort_values("time").reset_index(drop=True)


# ==========================================
# BASIC INFORMATION
# ==========================================

print("\nTotal candles:", len(data))

print("\nColumns:")
print(data.columns.tolist())


# ==========================================
# CHECK FOR MISSING VALUES
# ==========================================

print("\nMissing values:")
print(data.isnull().sum())


# ==========================================
# CHECK FOR DUPLICATE TIMES
# ==========================================

duplicates = data["time"].duplicated().sum()

print("\nDuplicate timestamps:", duplicates)


# ==========================================
# CHECK TIME RANGE
# ==========================================

print("\nFirst candle:")
print(data.iloc[0])

print("\nLast candle:")
print(data.iloc[-1])


# ==========================================
# SHOW FIRST / LAST 5 CANDLES
# ==========================================

print("\nFirst 5 candles:")
print(data.head())

print("\nLast 5 candles:")
print(data.tail())


# ==========================================
# FINAL STATUS
# ==========================================

print("\n" + "=" * 50)
print("DATA TEST COMPLETE")
print("=" * 50)

if len(data) > 8000 and duplicates == 0:
    print("STATUS: PASS")
else:
    print("STATUS: CHECK DATA")

print("=" * 50)