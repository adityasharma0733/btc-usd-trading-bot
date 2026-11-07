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
    short_signal = (
        (period["ema_20"] < period["ema_50"])
        & (period["close"] < period["ema_20"])
        & (period["close"] < period["ema_200"])
        & (period["adx"] > 20)
    )

    # Baseline LONG signal
    long_signal = (
        (period["ema_20"] > period["ema_50"])
        & (period["close"] > period["ema_20"])
        & (period["close"] > period["ema_200"])
        & (period["adx"] > 20)
    )

    results = []

    for idx in period.index:

        if idx + 1 >= len(period):
            continue

        direction = None

        if short_signal.iloc[idx]:
            direction = "SHORT"

        elif long_signal.iloc[idx]:
            direction = "LONG"

        if direction is None:
            continue

        signal_close = float(
            period.loc[idx, "close"]
        )

        next_open = float(
            period.loc[idx + 1, "open"]
        )

        next_close = float(
            period.loc[idx + 1, "close"]
        )

        # Gap from signal close to next candle open.
        # Positive = next open above signal close.
        gap_pct = (
            (next_open - signal_close)
            / signal_close
            * 100
        )

        # Return available immediately from
        # signal close to next candle open.
        if direction == "SHORT":
            entry_gap_effect = (
                (signal_close - next_open)
                / signal_close
                * 100
            )
        else:
            entry_gap_effect = (
                (next_open - signal_close)
                / signal_close
                * 100
            )

        # Movement from next open to next close.
        if direction == "SHORT":
            next_candle_return = (
                (next_open - next_close)
                / next_open
                * 100
            )
        else:
            next_candle_return = (
                (next_close - next_open)
                / next_open
                * 100
            )

        results.append({
            "period": name,
            "direction": direction,
            "gap_pct": gap_pct,
            "entry_gap_effect": entry_gap_effect,
            "next_candle_return": next_candle_return,
        })

    return pd.DataFrame(results)


def print_summary(data, group_columns, title):

    print("\n========================================")
    print(title)
    print("========================================")

    summary = (
        data.groupby(group_columns)
        .agg(
            signals=("entry_gap_effect", "size"),
            avg_gap=("gap_pct", "mean"),
            median_gap=("gap_pct", "median"),
            avg_entry_effect=(
                "entry_gap_effect",
                "mean"
            ),
            median_entry_effect=(
                "entry_gap_effect",
                "median"
            ),
            avg_next_candle=(
                "next_candle_return",
                "mean"
            ),
        )
    )

    print(
        summary.round(4).to_string()
    )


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
    print("SIGNAL → NEXT OPEN GAP ANALYSIS")
    print("========================================")

    print(
        f"\nTOTAL SIGNALS: {len(result)}"
    )

    print_summary(
        result,
        ["direction"],
        "DIRECTION"
    )

    print_summary(
        result,
        ["period", "direction"],
        "PERIOD × DIRECTION"
    )

    print("\n========================================")
    print("OVERALL ENTRY GAP")
    print("========================================")

    print(
        result[
            [
                "gap_pct",
                "entry_gap_effect",
                "next_candle_return",
            ]
        ]
        .describe()
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    main()