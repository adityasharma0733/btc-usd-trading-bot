import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals


FEATURES_PATH = "trading_bot/data/BTCUSD_1h_features.csv"


def classify_state(row):
    """
    Classify the market state at the moment of a SHORT signal.

    This is descriptive research only.
    It does NOT modify the trading strategy.
    """

    # Trend strength
    if row["adx"] < 20:
        adx_state = "WEAK"
    elif row["adx"] < 30:
        adx_state = "MODERATE"
    else:
        adx_state = "STRONG"

    # Recent downside momentum
    if row["past_24h_return"] > -1:
        momentum_state = "MILD"
    elif row["past_24h_return"] > -3:
        momentum_state = "MEDIUM"
    else:
        momentum_state = "STRONG"

    # Volatility
    if row["atr_pct"] < 0.5:
        volatility_state = "LOW"
    elif row["atr_pct"] < 1.0:
        volatility_state = "NORMAL"
    else:
        volatility_state = "HIGH"

    # Distance below EMA200
    if row["price_ema200_pct"] > -1:
        extension_state = "NEAR_EMA200"
    elif row["price_ema200_pct"] > -3:
        extension_state = "MODERATE_EXTENSION"
    else:
        extension_state = "DEEP_EXTENSION"

    return (
        adx_state,
        momentum_state,
        volatility_state,
        extension_state,
    )


def main():

    print("=" * 110)
    print("SHORT BEHAVIOR STATE ANALYSIS")
    print("=" * 110)

    data = pd.read_csv(FEATURES_PATH)

    data["time"] = pd.to_datetime(data["time"], utc=True)

    # Generate the authoritative strategy signals.
    data = generate_signals(data)

    # ---------------------------------------------------------
    # Historical information available BEFORE the signal
    # ---------------------------------------------------------

    data["past_24h_return"] = (
        data["close"] / data["close"].shift(24) - 1
    ) * 100

    data["past_48h_return"] = (
        data["close"] / data["close"].shift(48) - 1
    ) * 100

    data["atr_pct"] = (
        data["atr_14"] / data["close"]
    ) * 100

    data["price_ema200_pct"] = (
        data["close"] / data["ema_200"] - 1
    ) * 100

    # ---------------------------------------------------------
    # Future returns
    #
    # For a SHORT:
    # positive future return = favorable
    # negative future return = unfavorable
    # ---------------------------------------------------------

    data["future_24h_short"] = (
        1 - data["close"].shift(-24) / data["close"]
    ) * 100

    data["future_48h_short"] = (
        1 - data["close"].shift(-48) / data["close"]
    ) * 100

    # Keep only SHORT signals with complete information.
    short = data[
        (data["signal"] == -1)
        & data["past_24h_return"].notna()
        & data["past_48h_return"].notna()
        & data["future_24h_short"].notna()
        & data["future_48h_short"].notna()
        & data["atr_pct"].notna()
        & data["price_ema200_pct"].notna()
    ].copy()

    print()
    print("-" * 110)
    print(f"SHORT SIGNALS ANALYZED: {len(short)}")
    print("-" * 110)

    # ---------------------------------------------------------
    # Create descriptive state labels
    # ---------------------------------------------------------

    states = short.apply(classify_state, axis=1, result_type="expand")

    states.columns = [
        "adx_state",
        "momentum_state",
        "volatility_state",
        "extension_state",
    ]

    short = pd.concat([short, states], axis=1)

    # Combined state
    short["combined_state"] = (
        short["adx_state"]
        + " | "
        + short["momentum_state"]
        + " | "
        + short["volatility_state"]
        + " | "
        + short["extension_state"]
    )

    # ---------------------------------------------------------
    # Individual state analysis
    # ---------------------------------------------------------

    def print_group_analysis(column):

        print()
        print("=" * 110)
        print(f"{column.upper()} ANALYSIS")
        print("=" * 110)

        grouped = (
            short.groupby(column)
            .agg(
                signals=("signal", "size"),
                avg_future_24h=("future_24h_short", "mean"),
                avg_future_48h=("future_48h_short", "mean"),
                positive_24h=(
                    "future_24h_short",
                    lambda x: (x > 0).mean() * 100,
                ),
                positive_48h=(
                    "future_48h_short",
                    lambda x: (x > 0).mean() * 100,
                ),
                avg_past_24h=("past_24h_return", "mean"),
                avg_past_48h=("past_48h_return", "mean"),
            )
            .reset_index()
        )

        print(
            grouped.to_string(
                index=False,
                float_format=lambda x: f"{x:.4f}"
            )
        )

    print_group_analysis("adx_state")
    print_group_analysis("momentum_state")
    print_group_analysis("volatility_state")
    print_group_analysis("extension_state")

    # ---------------------------------------------------------
    # Combined state
    # ---------------------------------------------------------

    print()
    print("=" * 110)
    print("COMBINED MARKET STATES")
    print("=" * 110)

    combined = (
        short.groupby("combined_state")
        .agg(
            signals=("signal", "size"),
            avg_future_24h=("future_24h_short", "mean"),
            avg_future_48h=("future_48h_short", "mean"),
            positive_24h=(
                "future_24h_short",
                lambda x: (x > 0).mean() * 100,
            ),
            positive_48h=(
                "future_48h_short",
                lambda x: (x > 0).mean() * 100,
            ),
        )
        .reset_index()
        .sort_values(
            ["signals", "avg_future_24h"],
            ascending=[False, False],
        )
    )

    print(
        combined.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print()
    print("=" * 110)
    print("INTERPRETATION")
    print("=" * 110)

    print(
        """
This experiment is descriptive only.

It asks whether SHORT signals behave differently depending on
the market state that existed BEFORE the signal.

Positive future SHORT return:
    bearish continuation was favorable.

Negative future SHORT return:
    price moved against the SHORT.

No strategy parameters are changed.
No trades are filtered.
No optimization is performed.

The purpose is to determine whether a measurable
continuation/reversal state exists before designing any new rule.
"""
    )

    print("=" * 110)


if __name__ == "__main__":
    main()