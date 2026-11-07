import pandas as pd


DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"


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
    ].copy().reset_index(drop=True)

    # Baseline SHORT signal
    signal = (
        (period["ema_20"] < period["ema_50"])
        & (period["close"] < period["ema_20"])
        & (period["close"] < period["ema_200"])
        & (period["adx"] > 20)
    )

    signal_indices = list(period.index[signal])

    results = []

    for idx in signal_indices:

        future_idx = idx + 24

        if future_idx >= len(period):
            continue

        current_close = float(
            period.loc[idx, "close"]
        )

        future_close = float(
            period.loc[future_idx, "close"]
        )

        # SHORT return over next 24h
        future_return = (
            (current_close - future_close)
            / current_close
            * 100
        )

        row = {
            "period": name,
            "return_24h": future_return,
        }

        # --------------------------------
        # RECENT MARKET RETURNS
        # --------------------------------

        for hours in [6, 12, 24, 48]:

            past_idx = idx - hours

            if past_idx < 0:
                row[f"past_{hours}h"] = None
                continue

            past_close = float(
                period.loc[past_idx, "close"]
            )

            past_return = (
                (current_close - past_close)
                / past_close
                * 100
            )

            row[f"past_{hours}h"] = past_return

        results.append(row)

    return pd.DataFrame(results)


def analyze_momentum_bucket(data, column):

    print("\n========================================")
    print(f"{column.upper()} BUCKETS")
    print("========================================")

    # Divide observations into 3 descriptive groups:
    # bottom 1/3, middle 1/3, top 1/3.
    #
    # These are descriptive quantiles.
    # They are NOT strategy thresholds.

    try:
        data["bucket"] = pd.qcut(
            data[column],
            q=3,
            labels=[
                "LOWEST_1_3",
                "MIDDLE_1_3",
                "HIGHEST_1_3",
            ],
            duplicates="drop",
        )
    except ValueError:
        print("Could not create buckets.")
        return

    summary = (
        data.groupby("bucket", observed=False)
        .agg(
            signals=("return_24h", "size"),
            mean_recent=(
                column,
                "mean"
            ),
            mean_future_24h=(
                "return_24h",
                "mean"
            ),
            median_future_24h=(
                "return_24h",
                "median"
            ),
            positive_future_pct=(
                "return_24h",
                lambda x: (x > 0).mean() * 100
            ),
        )
    )

    print(
        summary.round(4).to_string()
    )


def main():

    # --------------------------------
    # LOAD DATA
    # --------------------------------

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

    # --------------------------------
    # ANALYZE PERIODS
    # --------------------------------

    all_results = []

    for name, start, end in PERIODS:

        result = analyze_period(
            data,
            name,
            start,
            end
        )

        all_results.append(result)

    result = pd.concat(
        all_results,
        ignore_index=True
    )

    print("\n========================================")
    print("RECENT MOMENTUM ANALYSIS")
    print("========================================")

    print(
        f"\nTOTAL SIGNALS: {len(result)}"
    )

    # --------------------------------
    # RAW MOMENTUM CORRELATION
    # --------------------------------

    print("\n========================================")
    print("MOMENTUM CORRELATION")
    print("========================================")

    print(
        result[
            [
                "past_6h",
                "past_12h",
                "past_24h",
                "past_48h",
                "return_24h",
            ]
        ]
        .corr()["return_24h"]
        .drop("return_24h")
        .round(4)
        .to_string()
    )

    # --------------------------------
    # MOMENTUM BUCKETS
    # --------------------------------

    analyze_momentum_bucket(
        result,
        "past_6h"
    )

    analyze_momentum_bucket(
        result,
        "past_12h"
    )

    analyze_momentum_bucket(
        result,
        "past_24h"
    )

    analyze_momentum_bucket(
        result,
        "past_48h"
    )

    # --------------------------------
    # PERIOD × MOMENTUM
    # --------------------------------

    result["past_24h_bucket"] = pd.qcut(
        result["past_24h"],
        q=3,
        labels=[
            "LOWEST_1_3",
            "MIDDLE_1_3",
            "HIGHEST_1_3",
        ],
        duplicates="drop",
    )

    print("\n========================================")
    print("PERIOD × PAST 24H MOMENTUM")
    print("========================================")

    print(
        result.groupby(
            ["period", "past_24h_bucket"],
            observed=False
        )["return_24h"]
        .agg(
            signals="size",
            mean_future_24h="mean",
            median_future_24h="median",
        )
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    main()