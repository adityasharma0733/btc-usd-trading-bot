import pandas as pd

FILE = "trading_bot/data/BTCUSD_1h_funding.csv"

data = pd.read_csv(FILE)

data["time"] = pd.to_datetime(data["time"], utc=True)

# Funding is exchanged every 8 hours.
# We inspect the timestamps that fall on 8-hour boundaries.
funding_events = data[
    data["time"].dt.hour.isin([0, 8, 16])
].copy()

print("\n" + "=" * 60)
print("8-HOUR FUNDING EVENT CHECK")
print("=" * 60)

print("\nTotal funding records:", len(data))

print("\nPotential 8-hour funding timestamps:", len(funding_events))

print("\nFirst 30 potential funding events:")
print(
    funding_events[["time", "close"]]
    .head(30)
    .to_string(index=False)
)

print("\nLast 20 potential funding events:")
print(
    funding_events[["time", "close"]]
    .tail(20)
    .to_string(index=False)
)

print("\nFunding event hours:")
print(
    funding_events["time"]
    .dt.hour
    .value_counts()
    .sort_index()
)

print("\nFunding rate statistics at 8-hour timestamps:")
print(
    funding_events["close"].describe()
)

print("\n" + "=" * 60)
print("CHECK COMPLETE")
print("=" * 60)