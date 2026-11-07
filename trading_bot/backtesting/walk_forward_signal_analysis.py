import pandas as pd

DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"

# 6 chronological periods.
# We are NOT optimizing these boundaries.
PERIODS = [
    ("PERIOD_1", "2025-09-23 12:00:00", "2025-11-22 11:00:00"),
    ("PERIOD_2", "2025-11-22 12:00:00", "2026-01-21 11:00:00"),
    ("PERIOD_3", "2026-01-21 12:00:00", "2026-03-22 11:00:00"),
    ("PERIOD_4", "2026-03-22 12:00:00", "2026-05-21 11:00:00"),
    ("PERIOD_5", "2026-05-21 12:00:00", "2026-07-20 11:00:00"),
    ("PERIOD_6", "2026-07-20 12:00:00", "2026-09-23 11:00:00"),
]


def analyze_period(data, name, start, end):

    start = pd.Timestamp(start, tz="UTC")
    end = pd.Timestamp(end, tz="UTC")

    period = data[
        (data["time"] >= start)
        & (data["time"] <= end)
    ].copy()

    period = period.reset_index(drop=True)

    signal = (
        (period["ema_20"] < period["ema_50"])
        & (period["close"] < period["ema_20"])
        & (period["close"] < period["ema_200"])
        & (period["adx"] > 20)
    )

    signal_indices = list(period.index[signal])

    returns = []

    for idx in signal_indices:

        future_idx = idx + 24

        if future_idx >= len(period):
            continue

        entry_price = float(
            period.loc[idx, "close"]
        )

        future_price = float(
            period.loc[future_idx, "close"]
        )

        short_return = (
            (entry_price - future_price)
            / entry_price
            * 100
        )

        returns.append(short_return)

    if not returns:
        return {
            "period": name,
            "candles": len(period),
            "signals": 0,
            "mean_24h": None,
            "median_24h": None,
            "positive_pct": None,
        }

    series = pd.Series(returns)

    return {
        "period": name,
        "candles": len(period),
        "signals": len(series),
        "mean_24h": series.mean(),
        "median_24h": series.median(),
        "positive_pct": (
            (series > 0).mean() * 100
        ),
    }


def main():

    data = pd.read_csv(DATA_FILE)

    data["time"] = pd.to_datetime(
        data["time"],
        utc=True
    )

    data = (
        data
        .sort_values("time")
        .reset_index(drop=True)
    )

    results = []

    for name, start, end in PERIODS:

        results.append(
            analyze_period(
                data,
                name,
                start,
                end
            )
        )

    result = pd.DataFrame(results)

    print("\n========================================")
    print("WALK-FORWARD SIGNAL ANALYSIS")
    print("========================================")

    print(
        result.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print("\n========================================")
    print("SUMMARY")
    print("========================================")

    valid = result[
        result["signals"] > 0
    ]

    print(
        f"Periods analyzed: {len(valid)}"
    )

    print(
        f"Periods with positive mean: "
        f"{(valid['mean_24h'] > 0).sum()}"
    )

    print(
        f"Periods with positive median: "
        f"{(valid['median_24h'] > 0).sum()}"
    )

    print(
        f"Average period mean: "
        f"{valid['mean_24h'].mean():+.4f}%"
    )


if __name__ == "__main__":
    main()