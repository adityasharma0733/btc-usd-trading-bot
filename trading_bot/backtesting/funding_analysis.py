import pandas as pd


FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"


def main():
    funding = pd.read_csv(FUNDING_FILE)

    funding["time"] = pd.to_datetime(
        funding["time"],
        utc=True
    )

    funding = funding.sort_values("time").reset_index(drop=True)

    print("\n=== FUNDING DATASET ===")
    print(f"Rows: {len(funding)}")
    print(f"Start: {funding['time'].min()}")
    print(f"End:   {funding['time'].max()}")

    print("\n=== FUNDING RATE CHANGES ===")

    changes = funding[
        funding["close"].ne(funding["close"].shift())
    ].copy()

    changes["next_time"] = changes["time"].shift(-1)

    changes["duration_hours"] = (
        changes["next_time"] - changes["time"]
    ).dt.total_seconds() / 3600

    print(
        changes[
            [
                "time",
                "close",
                "next_time",
                "duration_hours"
            ]
        ].head(30).to_string(index=False)
    )

    print("\n=== FUNDING TIMESTAMP CHECK ===")

    event_times = changes[
        changes["time"].dt.hour.isin([0, 8, 16])
        &
        (changes["time"].dt.minute == 0)
    ]

    print(
        event_times[
            [
                "time",
                "close",
                "next_time",
                "duration_hours"
            ]
        ].head(30).to_string(index=False)
    )

    print("\n=== RATE STATISTICS ===")

    event_rates = event_times["close"]

    print(f"Funding events: {len(event_rates)}")
    print(f"Mean:           {event_rates.mean():.8f}")
    print(f"Median:         {event_rates.median():.8f}")
    print(f"Minimum:        {event_rates.min():.8f}")
    print(f"Maximum:        {event_rates.max():.8f}")

    print("\n=== POSITIVE / NEGATIVE ===")

    positive = (event_rates > 0).sum()
    negative = (event_rates < 0).sum()
    zero = (event_rates == 0).sum()

    print(f"Positive rates: {positive}")
    print(f"Negative rates: {negative}")
    print(f"Zero rates:     {zero}")

    print("\n=== EXPECTED FUNDING DIRECTION ===")

    print("Positive funding:")
    print("  LONG  -> pays")
    print("  SHORT -> receives")

    print("\nNegative funding:")
    print("  LONG  -> receives")
    print("  SHORT -> pays")


if __name__ == "__main__":
    main()