import pandas as pd

DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"

TEST_START = pd.Timestamp(
    "2026-06-06 00:00:00",
    tz="UTC"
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

    # TEST period only
    test = data[
        data["time"] >= TEST_START
    ].copy().reset_index(drop=True)

    # Same SHORT signal as baseline
    signal = (
        (test["ema_20"] < test["ema_50"])
        & (test["close"] < test["ema_20"])
        & (test["close"] < test["ema_200"])
        & (test["adx"] > 20)
    )

    signal_indices = list(test.index[signal])

    results = []

    for idx in signal_indices:

        future_idx = idx + 24

        # Need 24 hours of future data
        if future_idx >= len(test):
            continue

        entry_price = float(
            test.loc[idx, "close"]
        )

        future_price = float(
            test.loc[future_idx, "close"]
        )

        # Positive = BTC fell = good for SHORT
        return_24h = (
            (entry_price - future_price)
            / entry_price
            * 100
        )

        results.append({
            "time": test.loc[idx, "time"],
            "close": test.loc[idx, "close"],
            "ema20_ema50_distance_pct": (
                (
                    test.loc[idx, "ema_20"]
                    - test.loc[idx, "ema_50"]
                )
                / test.loc[idx, "close"]
                * 100
            ),
            "price_ema20_distance_pct": (
                (
                    test.loc[idx, "close"]
                    - test.loc[idx, "ema_20"]
                )
                / test.loc[idx, "close"]
                * 100
            ),
            "price_ema200_distance_pct": (
                (
                    test.loc[idx, "close"]
                    - test.loc[idx, "ema_200"]
                )
                / test.loc[idx, "close"]
                * 100
            ),
            "rsi": test.loc[idx, "rsi_14"],
            "adx": test.loc[idx, "adx"],
            "atr_pct": (
                test.loc[idx, "atr_14"]
                / test.loc[idx, "close"]
                * 100
            ),
            "return_24h": return_24h,
        })

    result = pd.DataFrame(results)

    # Separate successful and unsuccessful
    result["outcome"] = "NEGATIVE_24H"
    result.loc[
        result["return_24h"] > 0,
        "outcome"
    ] = "POSITIVE_24H"

    print("\n========================================")
    print("TEST SIGNAL CONDITION ANALYSIS")
    print("========================================")

    print(
        f"\nSIGNALS ANALYZED: {len(result)}"
    )

    print("\nOUTCOME COUNTS:")
    print(
        result["outcome"]
        .value_counts()
        .to_string()
    )

    columns = [
        "rsi",
        "adx",
        "atr_pct",
        "ema20_ema50_distance_pct",
        "price_ema20_distance_pct",
        "price_ema200_distance_pct",
        "return_24h",
    ]

    print("\nCONDITION COMPARISON:")

    print(
        result.groupby("outcome")[columns]
        .agg(["mean", "median"])
        .round(4)
        .to_string()
    )

    print("\nOVERALL DESCRIPTIVE STATISTICS:")

    print(
        result[columns]
        .describe()
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    main()