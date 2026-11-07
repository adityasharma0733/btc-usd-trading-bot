import pandas as pd

DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"

HORIZONS = [1, 2, 3, 4, 6, 12, 24]

TRAIN_END = pd.Timestamp(
    "2026-06-05 23:00:00",
    tz="UTC"
)


def analyze_period(data, period_name):

    print(f"\nAnalyzing {period_name}...", flush=True)

    data = data.copy().reset_index(drop=True)

    print(f"Rows: {len(data)}", flush=True)

    signal = (
        (data["ema_20"] < data["ema_50"])
        & (data["close"] < data["ema_20"])
        & (data["close"] < data["ema_200"])
        & (data["adx"] > 20)
    )

    signal_indices = list(data.index[signal])

    print(
        f"SHORT SIGNALS: {len(signal_indices)}",
        flush=True
    )

    results = []

    for count, idx in enumerate(signal_indices):

        if count == 0:
            print(
                f"Processing first signal at index {idx}...",
                flush=True
            )

        entry_price = float(data.loc[idx, "close"])

        row = {
            "signal_time": data.loc[idx, "time"],
            "entry_price": entry_price,
        }

        for horizon in HORIZONS:

            future_idx = idx + horizon

            if future_idx >= len(data):
                row[f"return_{horizon}h"] = None
                continue

            future_price = float(
                data.loc[future_idx, "close"]
            )

            short_return = (
                (entry_price - future_price)
                / entry_price
                * 100
            )

            row[f"return_{horizon}h"] = short_return

        results.append(row)

    print(
        f"Finished processing {len(results)} signals.",
        flush=True
    )

    result = pd.DataFrame(results)

    print(
        f"Result rows: {len(result)}",
        flush=True
    )

    print(
        "\nAVERAGE SHORT RETURN AFTER SIGNAL:",
        flush=True
    )

    for horizon in HORIZONS:

        column = f"return_{horizon}h"

        valid = pd.to_numeric(
            result[column],
            errors="coerce"
        ).dropna()

        print(
            f"{horizon:>2}h: "
            f"count={len(valid)} | "
            f"mean={valid.mean():+.4f}% | "
            f"median={valid.median():+.4f}% | "
            f"positive={(valid > 0).mean() * 100:.2f}%",
            flush=True
        )


def main():

    print("\n========================================")
    print("SIGNAL TIMING ANALYSIS")
    print("========================================")

    data = pd.read_csv(DATA_FILE)

    print(
        f"Loaded {len(data)} candles.",
        flush=True
    )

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

    test = data[
        data["time"] > TRAIN_END
    ].copy().reset_index(drop=True)

    print(
        f"TRAIN rows: {len(train)}",
        flush=True
    )

    print(
        f"TEST rows: {len(test)}",
        flush=True
    )

    print("\n========================================")
    print("TRAIN")
    print("========================================")

    analyze_period(train, "TRAIN")

    print("\n========================================")
    print("TEST")
    print("========================================")

    analyze_period(test, "TEST")


if __name__ == "__main__":
    main()