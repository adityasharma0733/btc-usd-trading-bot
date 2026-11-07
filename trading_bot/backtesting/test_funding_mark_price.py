import pandas as pd


MARK_FILE = "trading_bot/data/BTCUSD_1h_mark.csv"
FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"


def main():
    mark = pd.read_csv(MARK_FILE)
    funding = pd.read_csv(FUNDING_FILE)

    mark["time"] = pd.to_datetime(
        mark["time"],
        utc=True
    )

    funding["time"] = pd.to_datetime(
        funding["time"],
        utc=True
    )

    # Funding realization times for BTCUSD.
    funding_events = funding[
        (funding["time"].dt.hour.isin([0, 8, 16]))
        &
        (funding["time"].dt.minute == 0)
    ].copy()

    funding_events = funding_events[
        funding_events["close"].notna()
    ]

    # Select one historical event.
    test_time = pd.Timestamp(
        "2026-04-18 08:00:00",
        tz="UTC"
    )

    event = funding_events[
        funding_events["time"] == test_time
    ]

    if event.empty:
        raise ValueError(
            "Funding event not found."
        )

    # Get mark-price observations around the event.
    window_start = test_time - pd.Timedelta(hours=4)
    window_end = test_time + pd.Timedelta(hours=4)

    mark_window = mark[
        (mark["time"] >= window_start)
        &
        (mark["time"] <= window_end)
    ].copy()

    print("\n=== FUNDING EVENT ===")
    print(f"Time:         {test_time}")
    print(
        f"Funding rate: "
        f"{float(event.iloc[0]['close']):.8f}"
    )

    print("\n=== MARK PRICE AROUND EVENT ===")

    print(
        mark_window[
            ["time", "close"]
        ].to_string(index=False)
    )

    exact_mark = mark[
        mark["time"] == test_time
    ]

    if exact_mark.empty:
        raise ValueError(
            "Exact mark-price timestamp not found."
        )

    exact_mark_price = float(
        exact_mark.iloc[0]["close"]
    )

    print("\n=== EXACT EVENT MARK ===")
    print(
        f"Mark price at event: "
        f"{exact_mark_price:.8f}"
    )

    # Calculate simple averages around the event.
    for hours in [1, 2, 4]:
        start = test_time - pd.Timedelta(hours=hours)

        window = mark[
            (mark["time"] >= start)
            &
            (mark["time"] <= test_time)
        ]

        average_price = window["close"].mean()

        print(
            f"{hours}h backward average: "
            f"{average_price:.8f}"
        )


if __name__ == "__main__":
    main()