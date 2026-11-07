import requests
import pandas as pd
import time
from datetime import datetime, timedelta, timezone


# ============================================================
# CONFIG
# ============================================================

URL = "https://api.india.delta.exchange/v2/history/candles"

SYMBOL = "FUNDING:BTCUSD"
RESOLUTION = "1h"

DAYS = 365

OUTPUT_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"


# ============================================================
# TIME RANGE
# ============================================================

end_time = datetime.now(timezone.utc)

start_time = end_time - timedelta(days=DAYS)


# ============================================================
# DOWNLOAD FUNCTION
# ============================================================

def get_funding(start, end):

    params = {
        "resolution": RESOLUTION,
        "symbol": SYMBOL,
        "start": int(start.timestamp()),
        "end": int(end.timestamp())
    }

    response = requests.get(
        URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("success"):
        raise RuntimeError(result)

    return result["result"]


# ============================================================
# DOWNLOAD IN CHUNKS
# ============================================================

all_data = []

current_start = start_time

while current_start < end_time:

    current_end = min(
        current_start + timedelta(days=80),
        end_time
    )

    print(
        "Downloading:",
        current_start,
        "→",
        current_end
    )

    candles = get_funding(
        current_start,
        current_end
    )

    all_data.extend(candles)

    current_start = current_end

    time.sleep(0.5)


# ============================================================
# CREATE DATAFRAME
# ============================================================

data = pd.DataFrame(all_data)

if data.empty:
    raise RuntimeError("No funding data downloaded.")


# ============================================================
# CLEAN DATA
# ============================================================

data["time"] = pd.to_datetime(
    data["time"],
    unit="s",
    utc=True
)

data = data.drop_duplicates(
    subset="time"
)

data = data.sort_values(
    "time"
).reset_index(drop=True)


# ============================================================
# SAVE
# ============================================================

data.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("FUNDING DATA DOWNLOAD COMPLETE")
print("=" * 60)

print("\nTotal records:", len(data))

print("\nColumns:")
print(list(data.columns))

print("\nFirst 5:")
print(data.head())

print("\nLast 5:")
print(data.tail())

print("\nSaved to:")
print(OUTPUT_FILE)

print("\n" + "=" * 60)