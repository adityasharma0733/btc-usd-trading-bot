import pandas as pd

FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"
MARK_FILE = "trading_bot/data/BTCUSD_1h_mark.csv"

CONTRACT_VALUE_BTC = 0.001

funding = pd.read_csv(FUNDING_FILE)
mark = pd.read_csv(MARK_FILE)

funding["time"] = pd.to_datetime(
    funding["time"],
    utc=True
)

mark["time"] = pd.to_datetime(
    mark["time"],
    utc=True
)

# Select the 8-hour funding timestamps
funding = funding[
    funding["time"].dt.hour.isin([0, 8, 16])
][["time", "close"]]

mark = mark[
    mark["time"].dt.hour.isin([0, 8, 16])
][["time", "close"]]

funding = funding.rename(
    columns={"close": "funding_rate"}
)

mark = mark.rename(
    columns={"close": "mark_price"}
)

data = pd.merge(
    funding,
    mark,
    on="time",
    how="inner"
)

# Notional value of one contract
data["notional_usd"] = (
    CONTRACT_VALUE_BTC * data["mark_price"]
)

# What a LONG pays when funding is positive.
data["long_payment"] = (
    data["notional_usd"] *
    data["funding_rate"]
)

# What a SHORT pays when funding is negative.
data["short_payment"] = (
    -data["notional_usd"] *
    data["funding_rate"]
)

print("\n" + "=" * 60)
print("FUNDING CALCULATION TEST")
print("=" * 60)

print("\nContract value:", CONTRACT_VALUE_BTC, "BTC")

print("\nFirst 10 funding calculations:")

print(
    data[
        [
            "time",
            "funding_rate",
            "mark_price",
            "notional_usd",
            "long_payment",
            "short_payment"
        ]
    ]
    .head(10)
    .to_string(index=False)
)

print("\nFunding statistics:")

print(
    data[
        [
            "long_payment",
            "short_payment"
        ]
    ].describe()
)

print("\n" + "=" * 60)
print("CHECK COMPLETE")
print("=" * 60)