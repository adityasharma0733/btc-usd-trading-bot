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


R_LEVELS = [0.5, 1.0, 1.5, 2.0, 3.0]


def analyze_signal(period, idx, direction):

    if idx + 1 >= len(period):
        return None

    # Entry happens at the next candle open,
    # matching the actual backtester.
    entry_price = float(
        period.loc[idx + 1, "open"]
    )

    atr = float(
        period.loc[idx, "atr_14"]
    )

    if pd.isna(atr) or atr <= 0:
        return None

    stop_distance = atr

    if direction == "SHORT":

        stop_price = (
            entry_price + stop_distance
        )

        target_prices = {
            r: entry_price - (stop_distance * r)
            for r in R_LEVELS
        }

    else:

        stop_price = (
            entry_price - stop_distance
        )

        target_prices = {
            r: entry_price + (stop_distance * r)
            for r in R_LEVELS
        }

    reached = {
        r: False
        for r in R_LEVELS
    }

    stop_hit = False

    # Start checking from the entry candle.
    for future_idx in range(
        idx + 1,
        len(period)
    ):

        high = float(
            period.loc[future_idx, "high"]
        )

        low = float(
            period.loc[future_idx, "low"]
        )

        if direction == "SHORT":

            # Stop is checked first when both
            # stop and target occur in the
            # same candle, matching backtester.
            if high >= stop_price:
                stop_hit = True
                break

            for r in R_LEVELS:

                if (
                    not reached[r]
                    and low <= target_prices[r]
                ):
                    reached[r] = True

        else:

            if low <= stop_price:
                stop_hit = True
                break

            for r in R_LEVELS:

                if (
                    not reached[r]
                    and high >= target_prices[r]
                ):
                    reached[r] = True

        # Once 3R is reached, all lower
        # levels have necessarily been reached.
        if all(reached.values()):
            break

    return {
        "direction": direction,
        "stop_hit": stop_hit,
        **{
            f"R_{str(r).replace('.', '_')}":
            reached[r]
            for r in R_LEVELS
        }
    }


def analyze_period(data, name, start, end):

    start = pd.Timestamp(start, tz="UTC")
    end = pd.Timestamp(end, tz="UTC")

    period = data[
        (data["time"] >= start)
        & (data["time"] <= end)
    ].copy().reset_index(drop=True)

    short_signal = (
        (period["ema_20"] < period["ema_50"])
        & (period["close"] < period["ema_20"])
        & (period["close"] < period["ema_200"])
        & (period["adx"] > 20)
    )

    long_signal = (
        (period["ema_20"] > period["ema_50"])
        & (period["close"] > period["ema_20"])
        & (period["close"] > period["ema_200"])
        & (period["adx"] > 20)
    )

    results = []

    for idx in period.index:

        direction = None

        if short_signal.iloc[idx]:
            direction = "SHORT"

        elif long_signal.iloc[idx]:
            direction = "LONG"

        if direction is None:
            continue

        result = analyze_signal(
            period,
            idx,
            direction
        )

        if result is None:
            continue

        result["period"] = name

        results.append(result)

    return pd.DataFrame(results)


def print_r_analysis(data, title):

    print("\n========================================")
    print(title)
    print("========================================")

    rows = []

    for r in R_LEVELS:

        column = (
            f"R_{str(r).replace('.', '_')}"
        )

        reached_count = int(
            data[column].sum()
        )

        total = len(data)

        reached_pct = (
            reached_count / total * 100
            if total > 0
            else 0
        )

        rows.append({
            "R_level": r,
            "signals": total,
            "reached": reached_count,
            "reached_pct": reached_pct,
        })

    summary = pd.DataFrame(rows)

    print(
        summary.round(4).to_string(
            index=False
        )
    )


def main():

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

    print("\n========================================")
    print("R-PATH ANALYSIS")
    print("========================================")

    print(
        f"\nTOTAL SIGNALS: {len(result)}"
    )

    print_r_analysis(
        result,
        "ALL DIRECTIONS"
    )

    # -----------------------------
    # LONG
    # -----------------------------

    long_result = result[
        result["direction"] == "LONG"
    ].copy()

    print_r_analysis(
        long_result,
        "LONG"
    )

    # -----------------------------
    # SHORT
    # -----------------------------

    short_result = result[
        result["direction"] == "SHORT"
    ].copy()

    print_r_analysis(
        short_result,
        "SHORT"
    )

    # -----------------------------
    # PERIOD
    # -----------------------------

    print("\n========================================")
    print("PERIOD × DIRECTION × R")
    print("========================================")

    for period_name in result["period"].unique():

        for direction in ["LONG", "SHORT"]:

            subset = result[
                (result["period"] == period_name)
                & (result["direction"] == direction)
            ]

            if subset.empty:
                continue

            print(
                f"\n{period_name} — {direction}"
            )

            print_r_analysis(
                subset,
                ""
            )


if __name__ == "__main__":
    main()