import pandas as pd


TRAIN_PATH = "trading_bot/backtesting/results/trades_train.csv"
TEST_PATH = "trading_bot/backtesting/results/trades_test.csv"

WINDOWS = [25, 50, 100]


def prepare_trades(path):
    trades = pd.read_csv(path)

    trades["entry_time"] = pd.to_datetime(
        trades["entry_time"],
        utc=True,
    )

    trades["exit_time"] = pd.to_datetime(
        trades["exit_time"],
        utc=True,
    )

    trades = trades.sort_values(
        "entry_time"
    ).reset_index(drop=True)

    return trades


def add_self_monitor(trades):
    """
    Calculate previous completed SHORT-trade performance.

    IMPORTANT:
    shift(1) ensures the current trade's R is NEVER
    included in its own monitoring history.
    """

    short = trades[
        trades["direction"] == "SHORT"
    ].copy()

    short = short.sort_values(
        "entry_time"
    ).reset_index(drop=True)

    for window in WINDOWS:

        short[
            f"previous_{window}_avg_R"
        ] = (
            short["R"]
            .shift(1)
            .rolling(window)
            .mean()
        )

        short[
            f"previous_{window}_win_rate"
        ] = (
            short["R"]
            .shift(1)
            .rolling(window)
            .apply(
                lambda x: (x > 0).mean() * 100,
                raw=True,
            )
        )

        short[
            f"previous_{window}_net_pnl"
        ] = (
            short["net_pnl"]
            .shift(1)
            .rolling(window)
            .sum()
        )

    return short


def classify_state(avg_r, win_rate):
    """
    Broad descriptive classification.

    These thresholds are intentionally simple.
    They are NOT optimized.
    """

    if avg_r > 0.25 and win_rate >= 50:
        return "RECENTLY_POSITIVE"

    if avg_r < -0.25 and win_rate < 50:
        return "RECENTLY_NEGATIVE"

    return "NEUTRAL"


def analyze_dataset(trades, dataset_name):

    print()
    print("=" * 120)
    print(f"{dataset_name} — ACTUAL SHORT TRADE SELF-MONITOR")
    print("=" * 120)

    short = add_self_monitor(trades)

    print()
    print(f"TOTAL TRADES: {len(trades)}")
    print(f"SHORT TRADES: {len(short)}")

    # ---------------------------------------------------------
    # Analyze each monitoring horizon
    # ---------------------------------------------------------

    for window in WINDOWS:

        avg_column = f"previous_{window}_avg_R"
        win_column = f"previous_{window}_win_rate"

        monitor = short.dropna(
            subset=[
                avg_column,
                win_column,
            ]
        ).copy()

        state_column = f"monitor_state_{window}"

        monitor[state_column] = monitor.apply(
            lambda row: classify_state(
                row[avg_column],
                row[win_column],
            ),
            axis=1,
        )

        grouped = (
            monitor.groupby(state_column)
            .agg(
                signals=("R", "size"),

                previous_avg_R=(
                    avg_column,
                    "mean",
                ),

                previous_win_rate=(
                    win_column,
                    "mean",
                ),

                next_avg_R=(
                    "R",
                    "mean",
                ),

                next_win_rate=(
                    "R",
                    lambda x: (x > 0).mean() * 100,
                ),

                next_net_pnl=(
                    "net_pnl",
                    "sum",
                ),
            )
            .reset_index()
        )

        print()
        print("-" * 120)
        print(
            f"PREVIOUS {window} COMPLETED SHORT TRADES "
            f"→ NEXT SHORT TRADE"
        )
        print("-" * 120)

        print(
            grouped.to_string(
                index=False,
                float_format=lambda x: f"{x:.4f}",
            )
        )

    # ---------------------------------------------------------
    # Detailed 50-trade buckets
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print(
        f"{dataset_name} — PREVIOUS 50 SHORT TRADES "
        f"→ NEXT SHORT TRADE"
    )
    print("=" * 120)

    monitor = short.dropna(
        subset=["previous_50_avg_R"]
    ).copy()

    monitor["previous_50_bucket"] = pd.cut(
        monitor["previous_50_avg_R"],
        bins=[
            -float("inf"),
            -0.50,
            -0.25,
            0.0,
            0.25,
            0.50,
            float("inf"),
        ],
        labels=[
            "< -0.50R",
            "-0.50R to -0.25R",
            "-0.25R to 0R",
            "0R to +0.25R",
            "+0.25R to +0.50R",
            "> +0.50R",
        ],
    )

    buckets = (
        monitor.groupby(
            "previous_50_bucket",
            observed=False,
        )
        .agg(
            signals=("R", "size"),

            previous_avg_R=(
                "previous_50_avg_R",
                "mean",
            ),

            next_avg_R=(
                "R",
                "mean",
            ),

            next_win_rate=(
                "R",
                lambda x: (x > 0).mean() * 100,
            ),

            next_net_pnl=(
                "net_pnl",
                "sum",
            ),
        )
        .reset_index()
    )

    print(
        buckets.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Chronological snapshots
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print(
        f"{dataset_name} — CHRONOLOGICAL SELF-MONITOR"
    )
    print("=" * 120)

    monitor = short.dropna(
        subset=[
            "previous_25_avg_R",
            "previous_50_avg_R",
            "previous_100_avg_R",
        ]
    ).copy()

    snapshots = monitor.iloc[::25].copy()

    print(
        snapshots[
            [
                "entry_time",
                "previous_25_avg_R",
                "previous_50_avg_R",
                "previous_100_avg_R",
                "previous_50_win_rate",
                "R",
                "net_pnl",
            ]
        ].to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    return short


def main():

    print("=" * 120)
    print("BACKTEST TRADE SELF-MONITOR")
    print("=" * 120)

    train = prepare_trades(
        TRAIN_PATH
    )

    test = prepare_trades(
        TEST_PATH
    )

    train_short = analyze_dataset(
        train,
        "TRAIN",
    )

    test_short = analyze_dataset(
        test,
        "TEST",
    )

    # ---------------------------------------------------------
    # Combined chronological context
    #
    # This is useful for seeing the monitor across the
    # complete backtest, but TRAIN and TEST remain separate
    # in the main analysis above.
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print("TRAIN / TEST SUMMARY")
    print("=" * 120)

    for name, short in [
        ("TRAIN", train_short),
        ("TEST", test_short),
    ]:

        print()
        print(
            f"{name}: "
            f"{len(short)} SHORT trades"
        )

        print(
            f"Average R: "
            f"{short['R'].mean():.4f}"
        )

        print(
            f"Win rate: "
            f"{(short['R'] > 0).mean() * 100:.2f}%"
        )

        print(
            f"Net P&L: "
            f"{short['net_pnl'].sum():.2f}"
        )

    print()
    print("=" * 120)
    print("INTERPRETATION")
    print("=" * 120)

    print(
        """
This experiment uses the ACTUAL completed backtest trades.

For every SHORT trade:

    previous 25 / 50 / 100 SHORT trades
        ↓
    calculate their actual R and win rate
        ↓
    compare with the NEXT SHORT trade's actual R

The current trade is excluded from its own history.

Therefore the monitor is chronological and does not
use the current trade's future outcome.

This experiment does NOT change the strategy.

It does NOT disable SHORT trades.

It does NOT optimize a threshold.

The question is simply:

Does actual SHORT strategy performance persist?

If recently losing SHORT trades are followed by more
losing SHORT trades, there may be a detectable
performance regime.

If recently losing SHORT trades are followed by
normal/winning trades, the apparent persistence from
the raw-price experiment may not translate into the
actual strategy.
"""
    )

    print("=" * 120)


if __name__ == "__main__":
    main()