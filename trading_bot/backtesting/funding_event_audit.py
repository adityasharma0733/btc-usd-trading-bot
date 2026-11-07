import pandas as pd


TRADES_FILE = "trading_bot/backtesting/results/trades_test.csv"
FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"


def main():
    trades = pd.read_csv(TRADES_FILE)
    funding = pd.read_csv(FUNDING_FILE)

    trades["entry_time"] = pd.to_datetime(
        trades["entry_time"],
        utc=True
    )

    trades["exit_time"] = pd.to_datetime(
        trades["exit_time"],
        utc=True
    )

    funding["time"] = pd.to_datetime(
        funding["time"],
        utc=True
    )

    # Only actual funding timestamps.
    funding_events = funding[
        funding["time"].dt.hour.isin([0, 8, 16])
    ].copy()

    funded_trades = trades[
        trades["funding_events"] > 0
    ].copy()

    mismatches = []

    for _, trade in funded_trades.iterrows():

        expected_events = funding_events[
            (funding_events["time"] > trade["entry_time"])
            &
            (funding_events["time"] <= trade["exit_time"])
        ]

        expected_count = len(expected_events)
        actual_count = int(trade["funding_events"])

        if expected_count != actual_count:
            mismatches.append({
                "entry_time": trade["entry_time"],
                "exit_time": trade["exit_time"],
                "contracts": trade["contracts"],
                "expected_events": expected_count,
                "actual_events": actual_count,
            })

    print("\n========================================")
    print("FUNDING EVENT AUDIT")
    print("========================================")

    print(f"Funded trades checked : {len(funded_trades)}")
    print(f"Mismatched trades     : {len(mismatches)}")

    if mismatches:
        print("\nMISMATCHES:")
        print(
            pd.DataFrame(mismatches).to_string(
                index=False
            )
        )
    else:
        print("\nPASS")
        print(
            "Every funded trade has the expected "
            "number of funding events."
        )


if __name__ == "__main__":
    main()
