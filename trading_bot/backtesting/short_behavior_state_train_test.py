import pandas as pd

from trading_bot.strategies.signal_engine import generate_signals


FEATURES_PATH = "trading_bot/data/BTCUSD_1h_features.csv"

TRAIN_RATIO = 0.70


def classify_state(row):
    """
    Classify the market state using only information available
    at the SHORT signal.

    These definitions are identical to the previous
    short_behavior_state.py experiment.
    """

    if row["adx"] < 20:
        adx_state = "WEAK"
    elif row["adx"] < 30:
        adx_state = "MODERATE"
    else:
        adx_state = "STRONG"

    if row["past_24h_return"] > -1:
        momentum_state = "MILD"
    elif row["past_24h_return"] > -3:
        momentum_state = "MEDIUM"
    else:
        momentum_state = "STRONG"

    if row["atr_pct"] < 0.5:
        volatility_state = "LOW"
    elif row["atr_pct"] < 1.0:
        volatility_state = "NORMAL"
    else:
        volatility_state = "HIGH"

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


def prepare_data():

    data = pd.read_csv(FEATURES_PATH)

    data["time"] = pd.to_datetime(data["time"], utc=True)

    # Authoritative strategy signals.
    data = generate_signals(data)

    # Historical information available at signal time.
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

    # Future SHORT returns.
    data["future_24h_short"] = (
        1 - data["close"].shift(-24) / data["close"]
    ) * 100

    data["future_48h_short"] = (
        1 - data["close"].shift(-48) / data["close"]
    ) * 100

    # Only SHORT signals with complete information.
    data = data[
        (data["signal"] == -1)
        & data["past_24h_return"].notna()
        & data["past_48h_return"].notna()
        & data["future_24h_short"].notna()
        & data["future_48h_short"].notna()
        & data["atr_pct"].notna()
        & data["price_ema200_pct"].notna()
    ].copy()

    states = data.apply(
        classify_state,
        axis=1,
        result_type="expand",
    )

    states.columns = [
        "adx_state",
        "momentum_state",
        "volatility_state",
        "extension_state",
    ]

    data = pd.concat([data, states], axis=1)

    data["combined_state"] = (
        data["adx_state"]
        + " | "
        + data["momentum_state"]
        + " | "
        + data["volatility_state"]
        + " | "
        + data["extension_state"]
    )

    return data


def summarize(group):

    return {
        "signals": len(group),
        "avg_24h": group["future_24h_short"].mean(),
        "avg_48h": group["future_48h_short"].mean(),
        "positive_24h": (
            group["future_24h_short"] > 0
        ).mean() * 100,
        "positive_48h": (
            group["future_48h_short"] > 0
        ).mean() * 100,
    }


def analyze_dimension(train, test, column):

    train_grouped = (
        train.groupby(column)
        .agg(
            train_signals=("signal", "size"),
            train_avg_24h=("future_24h_short", "mean"),
            train_avg_48h=("future_48h_short", "mean"),
            train_positive_24h=(
                "future_24h_short",
                lambda x: (x > 0).mean() * 100,
            ),
        )
        .reset_index()
    )

    test_grouped = (
        test.groupby(column)
        .agg(
            test_signals=("signal", "size"),
            test_avg_24h=("future_24h_short", "mean"),
            test_avg_48h=("future_48h_short", "mean"),
            test_positive_24h=(
                "future_24h_short",
                lambda x: (x > 0).mean() * 100,
            ),
        )
        .reset_index()
    )

    result = train_grouped.merge(
        test_grouped,
        on=column,
        how="outer",
    )

    return result


def analyze_combined_states(train, test):

    train_grouped = (
        train.groupby("combined_state")
        .agg(
            train_signals=("signal", "size"),
            train_avg_24h=("future_24h_short", "mean"),
            train_avg_48h=("future_48h_short", "mean"),
            train_positive_24h=(
                "future_24h_short",
                lambda x: (x > 0).mean() * 100,
            ),
        )
        .reset_index()
    )

    test_grouped = (
        test.groupby("combined_state")
        .agg(
            test_signals=("signal", "size"),
            test_avg_24h=("future_24h_short", "mean"),
            test_avg_48h=("future_48h_short", "mean"),
            test_positive_24h=(
                "future_24h_short",
                lambda x: (x > 0).mean() * 100,
            ),
        )
        .reset_index()
    )

    result = train_grouped.merge(
        test_grouped,
        on="combined_state",
        how="outer",
    )

    return result


def main():

    print("=" * 120)
    print("SHORT BEHAVIOR STATE — TRAIN / TEST STABILITY")
    print("=" * 120)

    data = prepare_data()

    # ---------------------------------------------------------
    # Chronological TRAIN / TEST split
    # ---------------------------------------------------------

    split_index = int(len(data) * TRAIN_RATIO)

    train = data.iloc[:split_index].copy()
    test = data.iloc[split_index:].copy()

    print()
    print("-" * 120)
    print("CHRONOLOGICAL SPLIT")
    print("-" * 120)

    print(
        f"TRAIN: {train['time'].iloc[0]} → "
        f"{train['time'].iloc[-1]}"
    )

    print(
        f"TEST : {test['time'].iloc[0]} → "
        f"{test['time'].iloc[-1]}"
    )

    print()
    print(f"TRAIN SHORT SIGNALS: {len(train)}")
    print(f"TEST SHORT SIGNALS : {len(test)}")

    # ---------------------------------------------------------
    # Individual dimensions
    # ---------------------------------------------------------

    dimensions = [
        "adx_state",
        "momentum_state",
        "volatility_state",
        "extension_state",
    ]

    for dimension in dimensions:

        print()
        print("=" * 120)
        print(f"{dimension.upper()} — TRAIN vs TEST")
        print("=" * 120)

        result = analyze_dimension(
            train,
            test,
            dimension,
        )

        print(
            result.to_string(
                index=False,
                float_format=lambda x: f"{x:.4f}",
            )
        )

    # ---------------------------------------------------------
    # Combined states
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print("COMBINED MARKET STATES — TRAIN vs TEST")
    print("=" * 120)

    result = analyze_combined_states(
        train,
        test,
    )

    # Only display states with a reasonable number of
    # TRAIN observations. This is NOT optimization.
    #
    # It prevents tiny one-off states from dominating
    # the output.
    display_result = result[
        result["train_signals"] >= 20
    ].copy()

    display_result = display_result.sort_values(
        "train_signals",
        ascending=False,
    )

    print(
        display_result.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Stability classification
    # ---------------------------------------------------------

    print()
    print("=" * 120)
    print("TRAIN → TEST DIRECTION CHECK")
    print("=" * 120)

    stable_count = 0
    flipped_count = 0
    insufficient_count = 0

    for _, row in display_result.iterrows():

        train_avg = row["train_avg_24h"]
        test_avg = row["test_avg_24h"]

        test_signals = row["test_signals"]

        if pd.isna(test_avg) or test_signals < 10:
            insufficient_count += 1
            continue

        train_direction = (
            "POSITIVE"
            if train_avg > 0
            else "NEGATIVE"
        )

        test_direction = (
            "POSITIVE"
            if test_avg > 0
            else "NEGATIVE"
        )

        if train_direction == test_direction:
            stable_count += 1
        else:
            flipped_count += 1

    print(f"States with stable direction : {stable_count}")
    print(f"States that flipped direction: {flipped_count}")
    print(f"States with insufficient TEST data: {insufficient_count}")

    print()
    print("=" * 120)
    print("INTERPRETATION")
    print("=" * 120)

    print(
        """
This experiment does NOT create a trading rule.

The purpose is to answer one question:

Do SHORT market states discovered historically
retain the same directional behavior in unseen TEST data?

TRAIN positive → TEST positive:
    relationship remained directionally stable.

TRAIN positive → TEST negative:
    relationship flipped.

TRAIN negative → TEST positive:
    relationship also flipped.

A state appearing positive in TRAIN is NOT sufficient
evidence that it should be traded.

The combined-state table is descriptive and is not being
used to optimize or modify the strategy.
"""
    )

    print("=" * 120)


if __name__ == "__main__":
    main()