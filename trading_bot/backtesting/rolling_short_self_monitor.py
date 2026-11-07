import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals


FEATURES_PATH = "trading_bot/data/BTCUSD_1h_features.csv"

WINDOWS = [25, 50, 100]


def main():

    print("=" * 120)
    print("ROLLING SHORT SELF-MONITOR ANALYSIS")
    print("=" * 120)

    data = pd.read_csv(FEATURES_PATH)

    data["time"] = pd.to_datetime(
        data["time"],
        utc=True,
    )

    # Use the authoritative strategy signal engine.
    data = generate_signals(data)

    # ---------------------------------------------------------
    # Future SHORT returns
    # ---------------------------------------------------------

    data["future_24h_short"] = (
        1 - data["close"].shift(-24) / data["close"]
    ) * 100

    data["future_48h_short"] = (
        1 - data["close"].shift(-48) / data["close"]
    ) * 100

    # ---------------------------------------------------------
    # Keep valid SHORT signals
    # ---------------------------------------------------------

    short = data[
        (data["signal"] == -1)
        & data["future_24h_short"].notna()
        & data["future_48h_short"].notna()
    ].copy()

    short = short.reset_index(drop=True)

    print()
    print("-" * 120)
    print(f"TOTAL SHORT SIGNALS: {len(short)}")
    print("-" * 120)

    # ---------------------------------------------------------
    # Historical rolling performance
    #
    # IMPORTANT:
    #
    # At signal i, these values use ONLY previous SHORT signals.
    # The current signal's future return is NOT included.
    #
    # Therefore this is causal / information-safe.
    # ---------------------------------------------------------

    for window in WINDOWS:

        short[f"previous_{window}_avg_24h"] = (
            short["future_24h_short"]
            .shift(1)
            .rolling(window)
            .mean()
        )

        short[f"previous_{window}_avg_48h"] = (
            short["future_48h_short"]
            .shift(1)
            .rolling(window)
            .mean()
        )

        short[f"previous_{window}_positive_24h"] = (
            short["future_24h_short"]
            .shift(1)
            .rolling(window)
            .apply(
                lambda x: (x > 0).mean() * 100,
                raw=True,
            )
        )

        short[f"previous_{window}_positive_48h"] = (
            short["future_48h_short"]
            .shift(1)
            .rolling(window)
            .apply(
                lambda x: (x > 0).mean() * 100,
                raw=True,
            )
        )

    # ---------------------------------------------------------
    # Keep only rows where all monitoring windows exist.
    # ---------------------------------------------------------

    required_columns = []

    for window in WINDOWS:

        required_columns.extend(
            [
                f"previous_{window}_avg_24h",
                f"previous_{window}_avg_48h",
                f"previous_{window}_positive_24h",
                f"previous_{window}_positive_48h",
            ]
        )

    monitored = short.dropna(
        subset=required_columns
    ).copy()

    print()
    print(
        f"SHORT SIGNALS WITH COMPLETE SELF-MONITOR HISTORY: "
        f"{len(monitored)}"
    )

    # ---------------------------------------------------------
    # Create monitoring states.
    #
    # We deliberately use broad descriptive states rather than
    # optimizing a threshold.
    # ---------------------------------------------------------

    def classify_monitoring_state(row, window):

        avg_24 = row[
            f"previous_{window}_avg_24h"
        ]

        positive_24 = row[
            f"previous_{window}_positive_24h"
        ]

        if avg_24 > 0.25 and positive_24 >= 50:
            return "RECENTLY_POSITIVE"

        if avg_24 < -0.25 and positive_24 < 50:
            return "RECENTLY_NEGATIVE"

        return "NEUTRAL"

    for window in WINDOWS:

        short[
            f"monitor_state_{window}"
        ] = short.apply(
            lambda row: classify_monitoring_state(
                row,
                window,
            ),
            axis=1,
        )

    # ---------------------------------------------------------
    # Analyze each monitoring horizon.
    # ---------------------------------------------------------

    for window in WINDOWS:

        state_column = f"monitor_state_{window}"

        print()
        print("=" * 120)
        print(
            f"PREVIOUS {window} SHORT SIGNALS "
            f"→ NEXT SHORT BEHAVIOR"
        )
        print("=" * 120)

        grouped = (
            short.dropna(
                subset=[
                    f"previous_{window}_avg_24h",
                    f"previous_{window}_positive_24h",
                ]
            )
            .groupby(state_column)
            .agg(
                signals=("signal", "size"),

                avg_previous_24h=(
                    f"previous_{window}_avg_24h",
                    "mean",
                ),

                avg_previous_positive_24h=(
                    f"previous_{window}_positive_24h",
                    "mean",
                ),

                next_avg_24h=(
                    "future_24h_short",
                    "mean",
                ),

                next_avg_48h=(
                    "future_48h_short",
                    "mean",
                ),

                next_positive_24h=(
                    "future_24h_short",
                    lambda x: (x > 0).mean() * 100,
                ),

                next_positive_48h=(
                    "future_48h_short",
                    lambda x: (x > 0).mean() * 100,
                ),
            )
            .reset_index()
        )

        print(
            grouped.to_string(
                index=False,
                float_format=lambda x: f"{x:.4f}",
            )
        )

    # ---------------------------------------------------------
    # More direct analysis:
    #
    # Does recent performance predict the NEXT signal?
    #
    # We split previous average performance into broad bins.
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print("PREVIOUS 50-SIGNAL PERFORMANCE → NEXT SHORT")
    print("=" * 120)

    monitor = short.dropna(
        subset=[
            "previous_50_avg_24h",
        ]
    ).copy()

    monitor["previous_50_bucket"] = pd.cut(
        monitor["previous_50_avg_24h"],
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
            "< -0.50%",
            "-0.50 to -0.25%",
            "-0.25 to 0%",
            "0 to +0.25%",
            "+0.25 to +0.50%",
            "> +0.50%",
        ],
    )

    bucketed = (
        monitor.groupby(
            "previous_50_bucket",
            observed=False,
        )
        .agg(
            signals=("signal", "size"),

            previous_avg_24h=(
                "previous_50_avg_24h",
                "mean",
            ),

            next_avg_24h=(
                "future_24h_short",
                "mean",
            ),

            next_avg_48h=(
                "future_48h_short",
                "mean",
            ),

            next_positive_24h=(
                "future_24h_short",
                lambda x: (x > 0).mean() * 100,
            ),

            next_positive_48h=(
                "future_48h_short",
                lambda x: (x > 0).mean() * 100,
            ),
        )
        .reset_index()
    )

    print(
        bucketed.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Chronological monitor output
    #
    # Print every 100th monitored signal so we can see whether
    # the self-monitor changes before the future behavior changes.
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print("CHRONOLOGICAL SELF-MONITOR SNAPSHOTS")
    print("=" * 120)

    snapshots = monitored.iloc[::100].copy()

    print(
        snapshots[
            [
                "time",
                "previous_25_avg_24h",
                "previous_50_avg_24h",
                "previous_100_avg_24h",
                "previous_50_positive_24h",
                "future_24h_short",
                "future_48h_short",
            ]
        ].to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Summary
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print("INTERPRETATION")
    print("=" * 120)

    print(
        """
This experiment asks whether recent SHORT performance can
provide an information-safe warning about future SHORT behavior.

For every signal, the monitoring values use ONLY previous
SHORT signals.

The current signal's future outcome is never used to create
its own monitoring state.

Therefore there is no look-ahead in the monitoring calculation.

This is descriptive research only.

No strategy parameters are changed.
No trades are filtered.
The main backtester is not modified.

The important question is:

When recent SHORT performance becomes negative,
does the NEXT SHORT signal tend to remain unfavorable?

If yes, the strategy may have a detectable changing regime.

If no, recent performance may simply be noisy and
unusable as a regime detector.
"""
    )

    print("=" * 120)


if __name__ == "__main__":
    main()