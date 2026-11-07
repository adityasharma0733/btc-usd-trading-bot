import pandas as pd

TRADES_FILE = "trading_bot/backtesting/results/trades_test.csv"
DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"

THRESHOLDS = [0.10, 0.25, 0.50, 1.00]


def main():
    trades = pd.read_csv(TRADES_FILE)
    data = pd.read_csv(DATA_FILE)

    trades["entry_time"] = pd.to_datetime(
        trades["entry_time"], utc=True
    )
    trades["exit_time"] = pd.to_datetime(
        trades["exit_time"], utc=True
    )
    data["time"] = pd.to_datetime(
        data["time"], utc=True
    )

    all_results = []

    for _, trade in trades.iterrows():

        candles = data[
            (data["time"] > trade["entry_time"])
            & (data["time"] <= trade["exit_time"])
        ].copy()

        if candles.empty:
            continue

        entry = float(trade["entry_price"])

        if trade["direction"] == "SHORT":
            favorable_pct = (
                (entry - candles["low"]) / entry * 100
            )
            adverse_pct = (
                (candles["high"] - entry) / entry * 100
            )
        else:
            favorable_pct = (
                (candles["high"] - entry) / entry * 100
            )
            adverse_pct = (
                (entry - candles["low"]) / entry * 100
            )

        for threshold in THRESHOLDS:

            favorable_hit = (
                favorable_pct >= threshold
            )

            adverse_hit = (
                adverse_pct >= threshold
            )

            first_favorable_time = (
                candles.loc[
                    favorable_hit,
                    "time"
                ].iloc[0]
                if favorable_hit.any()
                else pd.NaT
            )

            first_adverse_time = (
                candles.loc[
                    adverse_hit,
                    "time"
                ].iloc[0]
                if adverse_hit.any()
                else pd.NaT
            )

            if pd.isna(first_favorable_time):
                first_move = "ADVERSE_ONLY"

            elif pd.isna(first_adverse_time):
                first_move = "FAVORABLE_ONLY"

            elif first_favorable_time < first_adverse_time:
                first_move = "FAVORABLE_FIRST"

            else:
                first_move = "ADVERSE_FIRST"

            all_results.append({
                "result": (
                    "WINNING"
                    if trade["net_pnl"] > 0
                    else "LOSING"
                ),
                "threshold": threshold,
                "first_move": first_move,
            })

    result = pd.DataFrame(all_results)

    print("\n========================================")
    print("TRADE PATH THRESHOLD ROBUSTNESS")
    print("========================================")

    for threshold in THRESHOLDS:

        subset = result[
            result["threshold"] == threshold
        ]

        print(f"\nTHRESHOLD: {threshold:.2f}%")

        table = pd.crosstab(
            subset["result"],
            subset["first_move"]
        )

        print(table.to_string())

        print("\nPercentages:")

        percentages = pd.crosstab(
            subset["result"],
            subset["first_move"],
            normalize="index"
        ) * 100

        print(percentages.round(2).to_string())


if __name__ == "__main__":
    main()