import pandas as pd


TRADES_FILE = "trading_bot/backtesting/results/trades_test.csv"
DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"


def main():

    trades = pd.read_csv(TRADES_FILE)
    data = pd.read_csv(DATA_FILE)

    trades["entry_time"] = pd.to_datetime(
        trades["entry_time"],
        utc=True
    )

    trades["exit_time"] = pd.to_datetime(
        trades["exit_time"],
        utc=True
    )

    data["time"] = pd.to_datetime(
        data["time"],
        utc=True
    )

    results = []

    for _, trade in trades.iterrows():

        candles = data[
            (data["time"] > trade["entry_time"])
            & (data["time"] <= trade["exit_time"])
        ]

        if candles.empty:
            continue

        entry = float(trade["entry_price"])

        if trade["direction"] == "SHORT":

            # Maximum adverse movement.
            mae = (
                candles["high"].max() - entry
            ) / entry * 100

            # Maximum favorable movement.
            mfe = (
                entry - candles["low"].min()
            ) / entry * 100

        else:

            mae = (
                entry - candles["low"].min()
            ) / entry * 100

            mfe = (
                candles["high"].max() - entry
            ) / entry * 100

        results.append({
            "entry_time": trade["entry_time"],
            "exit_time": trade["exit_time"],
            "direction": trade["direction"],
            "exit_reason": trade["exit_reason"],
            "net_pnl": trade["net_pnl"],
            "R": trade["R"],
            "MAE_pct": mae,
            "MFE_pct": mfe,
        })

    result = pd.DataFrame(results)

    result["result"] = "LOSING"
    result.loc[result["net_pnl"] > 0, "result"] = "WINNING"

    print("\n========================================")
    print("MAE / MFE ANALYSIS")
    print("========================================")

    print(
        result.groupby("result").agg(
            trades=("result", "size"),
            avg_MAE=("MAE_pct", "mean"),
            median_MAE=("MAE_pct", "median"),
            avg_MFE=("MFE_pct", "mean"),
            median_MFE=("MFE_pct", "median"),
        ).to_string()
    )

    print("\nEXIT REASON:")

    print(
        result.groupby("exit_reason").agg(
            trades=("exit_reason", "size"),
            avg_MAE=("MAE_pct", "mean"),
            avg_MFE=("MFE_pct", "mean"),
        ).to_string()
    )

    print("\nOVERALL:")

    print(
        result[
            [
                "MAE_pct",
                "MFE_pct"
            ]
        ].describe().to_string()
    )


if __name__ == "__main__":
    main()