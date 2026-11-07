import pandas as pd

DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"

TRAIN_END = pd.Timestamp(
    "2026-06-05 23:00:00",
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

    train = data[
        data["time"] <= TRAIN_END
    ].copy().reset_index(drop=True)

    # Same baseline SHORT signal
    signal = (
        (train["ema_20"] < train["ema_50"])
        & (train["close"] < train["ema_20"])
        & (train["close"] < train["ema_200"])
        & (train["adx"] > 20)
    )

    signal_indices = list(train.index[signal])

    results = []

    for idx in signal_indices:

        future_idx = idx + 24

        if future_idx >= len(train):
            continue

        entry_price = float(
            train.loc[idx, "close"]
        )

        future_price = float(
            train.loc[future_idx, "close"]
        )

        # Positive = BTC fell = favorable for SHORT
        return_24h = (
            (entry_price - future_price)
            / entry_price
            * 100
        )

        results.append({
            "time": train.loc[idx, "time"],

            "ema20_ema50_distance_pct": (
                (
                    train.loc[idx, "ema_20"]
                    - train.loc[idx, "ema_50"]
                )
                / train.loc[idx, "close"]
                * 100
            ),

            "price_ema20_distance_pct": (
                (
                    train.loc[idx, "close"]
                    - train.loc[idx, "ema_20"]
                )
                / train.loc[idx, "close"]
                * 100
            ),

            "price_ema200_distance_pct": (
                (
                    train.loc[idx, "close"]
                    - train.loc[idx, "ema_200"]
                )
                / train.loc[idx, "close"]
                * 100
            ),

            "rsi": train.loc[idx, "rsi_14"],

            "adx": train.loc[idx, "adx"],

            "atr_pct": (
                train.loc[idx, "atr_14"]
                / train.loc[idx, "close"]
                * 100
            ),

            "return_24h": return_24h,
        })

    result = pd.DataFrame(results)

    result["outcome"] = "NEGATIVE_24H"

    result.loc[
        result["return_24h"] > 0,
        "outcome"
    ] = "POSITIVE_24H"

    print("\n========================================")
    print("TRAIN SIGNAL CONDITION ANALYSIS")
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