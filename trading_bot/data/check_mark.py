import pandas as pd

MARK_FILE = "trading_bot/data/BTCUSD_1h_mark.csv"
FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"

mark = pd.read_csv(MARK_FILE)
funding = pd.read_csv(FUNDING_FILE)

mark["time"] = pd.to_datetime(mark["time"], utc=True)
funding["time"] = pd.to_datetime(funding["time"], utc=True)

# Keep only the 8-hour funding timestamps
funding_events = funding[
    funding["time"].dt.hour.isin([0, 8, 16])
][["time", "close"]].copy()

# Rename funding rate column
funding_events = funding_events.rename(
    columns={"close": "funding_rate"}
)

# Get mark price at the same timestamps
mark_events = mark[
    mark["time"].dt.hour.isin([0, 8, 16])
][["time", "close"]].copy()

mark_events = mark_events.rename(
    columns={"close": "mark_price"}
)

# Merge both datasets
merged = pd.merge(
    funding_events,
    mark_events,
    on="time",
    how="left"
)

print("\n" + "=" * 60)
print("FUNDING + MARK PRICE CHECK")
print("=" * 60)

print("\nFunding events:", len(funding_events))
print("Mark events:", len(mark_events))

print("\nMissing mark prices:")
print(merged["mark_price"].isna().sum())

print("\nFirst 20 events:")
print(
    merged.head(20).to_string(index=False)
)

print("\nLast 20 events:")
print(
    merged.tail(20).to_string(index=False)
)

print("\n" + "=" * 60)
print("CHECK COMPLETE")
print("=" * 60)