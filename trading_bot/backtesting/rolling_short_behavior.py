import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals


FEATURES_PATH = "trading_bot/data/BTCUSD_1h_features.csv"

WINDOW = 100


def main():

    print("=" * 120)
    print("ROLLING SHORT BEHAVIOR ANALYSIS")
    print("=" * 120)

    data = pd.read_csv(FEATURES_PATH)

    data["time"] = pd.to_datetime(
        data["time"],
        utc=True,
    )

    # Use the authoritative signal engine.
    data = generate_signals(data)

    # ---------------------------------------------------------
    # Historical information available at signal time
    # ---------------------------------------------------------

    data["atr_pct"] = (
        data["atr_14"] / data["close"]
    ) * 100

    data["past_24h_return"] = (
        data["close"] / data["close"].shift(24) - 1
    ) * 100

    data["past_48h_return"] = (
        data["close"] / data["close"].shift(48) - 1
    ) * 100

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
    # Keep only valid SHORT signals
    # ---------------------------------------------------------

    short = data[
        (data["signal"] == -1)
        & data["future_24h_short"].notna()
        & data["future_48h_short"].notna()
        & data["adx"].notna()
        & data["atr_pct"].notna()
        & data["past_24h_return"].notna()
        & data["past_48h_return"].notna()
    ].copy()

    short = short.reset_index(drop=True)

    print()
    print("-" * 120)
    print(f"TOTAL SHORT SIGNALS: {len(short)}")
    print(f"ROLLING WINDOW: {WINDOW} SHORT SIGNALS")
    print("-" * 120)

    # ---------------------------------------------------------
    # Rolling analysis
    # ---------------------------------------------------------

    results = []

    for end in range(WINDOW, len(short) + 1, WINDOW):

        window = short.iloc[
            end - WINDOW:end
        ]

        results.append(
            {
                "window_end_signal": end,
                "start_time": window["time"].iloc[0],
                "end_time": window["time"].iloc[-1],

                "signals": len(window),

                "avg_future_24h": (
                    window["future_24h_short"].mean()
                ),

                "avg_future_48h": (
                    window["future_48h_short"].mean()
                ),

                "positive_24h": (
                    window["future_24h_short"] > 0
                ).mean() * 100,

                "positive_48h": (
                    window["future_48h_short"] > 0
                ).mean() * 100,

                "avg_adx": (
                    window["adx"].mean()
                ),

                "avg_atr_pct": (
                    window["atr_pct"].mean()
                ),

                "avg_past_24h": (
                    window["past_24h_return"].mean()
                ),

                "avg_past_48h": (
                    window["past_48h_return"].mean()
                ),
            }
        )

    result = pd.DataFrame(results)

    print()
    print("=" * 120)
    print("ROLLING SHORT PERFORMANCE")
    print("=" * 120)

    print(
        result.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Identify changes in sign
    # ---------------------------------------------------------

    result["direction_24h"] = result[
        "avg_future_24h"
    ].apply(
        lambda x: (
            "POSITIVE"
            if x > 0
            else "NEGATIVE"
        )
    )

    result["direction_48h"] = result[
        "avg_future_48h"
    ].apply(
        lambda x: (
            "POSITIVE"
            if x > 0
            else "NEGATIVE"
        )
    )

    print()
    print("=" * 120)
    print("ROLLING DIRECTION")
    print("=" * 120)

    print(
        result[
            [
                "window_end_signal",
                "start_time",
                "end_time",
                "avg_future_24h",
                "avg_future_48h",
                "positive_24h",
                "positive_48h",
                "direction_24h",
                "direction_48h",
            ]
        ].to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Count positive / negative windows
    # ---------------------------------------------------------

    positive_24 = (
        result["avg_future_24h"] > 0
    ).sum()

    negative_24 = (
        result["avg_future_24h"] <= 0
    ).sum()

    positive_48 = (
        result["avg_future_48h"] > 0
    ).sum()

    negative_48 = (
        result["avg_future_48h"] <= 0
    ).sum()

    print()
    print("=" * 120)
    print("SUMMARY")
    print("=" * 120)

    print(
        f"24h positive windows : {positive_24}"
    )

    print(
        f"24h negative windows : {negative_24}"
    )

    print(
        f"48h positive windows : {positive_48}"
    )

    print(
        f"48h negative windows : {negative_48}"
    )

    print()
    print("=" * 120)
    print("INTERPRETATION")
    print("=" * 120)

    print(
        """
Each row represents the next chronological block of
SHORT signals.

Positive future SHORT return:
    bearish continuation was favorable.

Negative future SHORT return:
    price moved against the SHORT.

The purpose is to observe when SHORT behavior changes
through time.

This is descriptive research only.

No thresholds are optimized.
No signals are filtered.
No strategy parameters are changed.
The main backtester is not modified.
"""
    )

    print("=" * 120)


if __name__ == "__main__":
    main()