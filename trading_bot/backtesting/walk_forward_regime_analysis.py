import pandas as pd


DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"


PERIODS = [
    ("PERIOD_1", "2025-09-23 12:00:00", "2025-11-22 11:00:00"),
    ("PERIOD_2", "2025-11-22 12:00:00", "2026-01-21 11:00:00"),
    ("PERIOD_3", "2026-01-21 12:00:00", "2026-03-22 11:00:00"),
    ("PERIOD_4", "2026-03-22 12:00:00", "2026-05-21 11:00:00"),
    ("PERIOD_5", "2026-05-21 12:00:00", "2026-07-20 11:00:00"),
    ("PERIOD_6", "2026-07-20 12:00:00", "2026-09-23 11:00:00"),
]


def analyze_period(data, name, start, end):

    start = pd.Timestamp(start, tz="UTC")
    end = pd.Timestamp(end, tz="UTC")

    period = data[
        (data["time"] >= start)
        & (data["time"] <= end)
    ].copy().reset_index(drop=True)

    # Baseline SHORT signal
    signal = (
        (period["ema_20"] < period["ema_50"])
        & (period["close"] < period["ema_20"])
        & (period["close"] < period["ema_200"])
        & (period["adx"] > 20)
    )

    signal_indices = list(period.index[signal])

    results = []

    # Fixed volatility reference for this period
    volatility_median = (
        period["atr_14"]
        / period["close"]
        * 100
    ).median()

    for idx in signal_indices:

        future_idx = idx + 24

        if future_idx >= len(period):
            continue

        close = float(period.loc[idx, "close"])

        future_close = float(
            period.loc[future_idx, "close"]
        )

        # SHORT return:
        # price falling = positive return
        return_24h = (
            (close - future_close)
            / close
            * 100
        )

        adx = float(period.loc[idx, "adx"])

        atr_pct = (
            float(period.loc[idx, "atr_14"])
            / close
            * 100
        )

        # -----------------------------
        # MARKET DIRECTION
        # -----------------------------

        if close >= float(period.loc[idx, "ema_200"]):
            direction = "BULL"
        else:
            direction = "BEAR"

        # -----------------------------
        # ADX REGIME
        # -----------------------------

        if adx < 20:
            adx_regime = "ADX_<20"

        elif adx < 25:
            adx_regime = "ADX_20_25"

        elif adx < 30:
            adx_regime = "ADX_25_30"

        else:
            adx_regime = "ADX_>=30"

        # -----------------------------
        # VOLATILITY REGIME
        # -----------------------------

        if atr_pct < volatility_median * 0.75:
            volatility = "LOW"

        elif atr_pct > volatility_median * 1.5:
            volatility = "HIGH"

        else:
            volatility = "NORMAL"

        results.append({
            "period": name,
            "direction": direction,
            "adx_regime": adx_regime,
            "volatility": volatility,
            "return_24h": return_24h,
        })

    return pd.DataFrame(results)


def print_analysis(data, column, title):

    print("\n========================================")
    print(title)
    print("========================================")

    summary = (
        data.groupby(column)
        .agg(
            signals=("return_24h", "size"),
            mean_24h=("return_24h", "mean"),
            median_24h=("return_24h", "median"),
            positive_pct=(
                "return_24h",
                lambda x: (x > 0).mean() * 100
            ),
        )
        .sort_values("signals", ascending=False)
    )

    print(
        summary.round(4).to_string()
    )


def main():

    # -----------------------------
    # LOAD DATA
    # -----------------------------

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

    # -----------------------------
    # ANALYZE ALL PERIODS
    # -----------------------------

    all_results = []

    for name, start, end in PERIODS:

        result = analyze_period(
            data,
            name,
            start,
            end
        )

        all_results.append(result)

    result = pd.concat(
        all_results,
        ignore_index=True
    )

    # -----------------------------
    # OVERALL SUMMARY
    # -----------------------------

    print("\n========================================")
    print("WALK-FORWARD REGIME ANALYSIS")
    print("========================================")

    print(
        f"\nTOTAL SIGNALS: {len(result)}"
    )

    # -----------------------------
    # DIRECTION
    # -----------------------------

    print_analysis(
        result,
        "direction",
        "DIRECTION"
    )

    # -----------------------------
    # ADX
    # -----------------------------

    print_analysis(
        result,
        "adx_regime",
        "ADX REGIME"
    )

    # -----------------------------
    # VOLATILITY
    # -----------------------------

    print_analysis(
        result,
        "volatility",
        "VOLATILITY REGIME"
    )

    # -----------------------------
    # PERIOD × DIRECTION
    # -----------------------------

    print("\n========================================")
    print("PERIOD × DIRECTION")
    print("========================================")

    print(
        result.groupby(
            ["period", "direction"]
        )["return_24h"]
        .agg(
            signals="size",
            mean_24h="mean",
            median_24h="median"
        )
        .round(4)
        .to_string()
    )

    # -----------------------------
    # PERIOD × ADX
    # -----------------------------

    print("\n========================================")
    print("PERIOD × ADX")
    print("========================================")

    print(
        result.groupby(
            ["period", "adx_regime"]
        )["return_24h"]
        .agg(
            signals="size",
            mean_24h="mean",
            median_24h="median"
        )
        .round(4)
        .to_string()
    )

    # -----------------------------
    # PERIOD × VOLATILITY
    # -----------------------------

    print("\n========================================")
    print("PERIOD × VOLATILITY")
    print("========================================")

    print(
        result.groupby(
            ["period", "volatility"]
        )["return_24h"]
        .agg(
            signals="size",
            mean_24h="mean",
            median_24h="median"
        )
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    main()