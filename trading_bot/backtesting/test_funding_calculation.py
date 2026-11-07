import pandas as pd


FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"
MARK_FILE = "trading_bot/data/BTCUSD_1h_mark.csv"

CONTRACT_VALUE_BTC = 0.001


def main():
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

    # Pick one known funding timestamp.
    test_time = pd.Timestamp(
        "2026-04-18 08:00:00",
        tz="UTC"
    )

    funding_row = funding[
        funding["time"] == test_time
    ]

    mark_row = mark[
        mark["time"] == test_time
    ]

    if funding_row.empty:
        raise ValueError("Funding timestamp not found.")

    if mark_row.empty:
        raise ValueError("Mark-price timestamp not found.")

    funding_rate = float(
        funding_row.iloc[0]["close"]
    )

    mark_price = float(
        mark_row.iloc[0]["close"]
    )

    contracts = 10

    notional = (
        contracts
        * CONTRACT_VALUE_BTC
        * mark_price
    )

    funding_payment = (
        notional
        * funding_rate
    )

    print("\n=== FUNDING CALCULATION TEST ===")

    print(f"Time:            {test_time}")
    print(f"Funding rate:    {funding_rate:.8f}")
    print(f"Mark price:      {mark_price:.2f}")
    print(f"Contracts:       {contracts}")
    print(f"Contract value:  {CONTRACT_VALUE_BTC}")
    print(f"Notional:        ${notional:.4f}")
    print(f"Funding amount:  ${funding_payment:.4f}")

    print("\n=== DIRECTION ===")

    if funding_rate > 0:
        print("LONG  -> pays funding")
        print("SHORT -> receives funding")
    elif funding_rate < 0:
        print("LONG  -> receives funding")
        print("SHORT -> pays funding")
    else:
        print("No funding payment.")


if __name__ == "__main__":
    main()