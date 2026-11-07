import pandas as pd

TRADES_FILE = "trading_bot/backtesting/results/trades_test.csv"
DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"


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

    results = []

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

        max_favorable = favorable_pct.max()
        max_adverse = adverse_pct.max()

        # First meaningful movement:
        # 0.25% in either direction.
        favorable_hit = (
            favorable_pct >= 0.25
        )

        adverse_hit = (
            adverse_pct >= 0.25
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

        results.append({
            "entry_time": trade["entry_time"],
            "exit_time": trade["exit_time"],
            "direction": trade["direction"],
            "exit_reason": trade["exit_reason"],
            "net_pnl": trade["net_pnl"],
            "R": trade["R"],
            "max_favorable_pct": max_favorable,
            "max_adverse_pct": max_adverse,
            "first_move": first_move,
        })

    result = pd.DataFrame(results)

    result["result"] = "LOSING"
    result.loc[
        result["net_pnl"] > 0,
        "result"
    ] = "WINNING"

    print("\n========================================")
    print("TRADE PATH ANALYSIS")
    print("========================================")

    print("\nFIRST MEANINGFUL MOVE:")
    print(
        result.groupby(
            ["result", "first_move"]
        ).size().to_string()
    )

    print("\nFIRST MOVE OVERALL:")
    print(
        result["first_move"]
        .value_counts()
        .to_string()
    )

    print("\nBY RESULT:")
    print(
        result.groupby("result").agg(
            trades=("result", "size"),
            avg_favorable=(
                "max_favorable_pct",
                "mean"
            ),
            avg_adverse=(
                "max_adverse_pct",
                "mean"
            ),
        ).to_string()
    )

    print("\nBY EXIT REASON:")
    print(
        result.groupby("exit_reason").agg(
            trades=("exit_reason", "size"),
            avg_favorable=(
                "max_favorable_pct",
                "mean"
            ),
            avg_adverse=(
                "max_adverse_pct",
                "mean"
            ),
        ).to_string()
    )


if __name__ == "__main__":
    main()
