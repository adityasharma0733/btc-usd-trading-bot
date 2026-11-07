import pandas as pd


DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"

INITIAL_CAPITAL = 1000.0
RISK_PER_TRADE = 0.01
MAX_LEVERAGE = 3.0

CONTRACT_VALUE_BTC = 0.001
TAKER_FEE = 0.0005
SLIPPAGE = 0.0001
ATR_MULTIPLIER = 1.0

TARGETS = [0.5, 1.0, 1.5, 2.0, 3.0]

TEST_START = pd.Timestamp(
    "2026-06-06 00:00:00",
    tz="UTC"
)

TEST_END = pd.Timestamp(
    "2026-09-23 11:00:00",
    tz="UTC"
)


def generate_signal(row):

    long_condition = (
        row["ema_20"] > row["ema_50"]
        and row["close"] > row["ema_20"]
        and row["close"] > row["ema_200"]
        and row["adx"] > 20
    )

    short_condition = (
        row["ema_20"] < row["ema_50"]
        and row["close"] < row["ema_20"]
        and row["close"] < row["ema_200"]
        and row["adx"] > 20
    )

    if long_condition:
        return 1

    if short_condition:
        return -1

    return 0


def apply_slippage(price, direction):

    if direction == 1:
        return price * (1 + SLIPPAGE)

    return price * (1 - SLIPPAGE)


def calculate_exit_price(
    price,
    direction,
    reason
):

    if reason == "STOP":

        if direction == 1:
            return price * (1 - SLIPPAGE)

        return price * (1 + SLIPPAGE)

    if reason == "TARGET":

        if direction == 1:
            return price * (1 - SLIPPAGE)

        return price * (1 + SLIPPAGE)

    return price


def run_backtest(data, target_r):

    capital = INITIAL_CAPITAL

    trades = []

    position = 0
    contracts = 0

    entry_price = None
    stop_price = None
    target_price = None

    entry_fee = 0.0

    for i in range(len(data) - 1):

        row = data.iloc[i]
        next_row = data.iloc[i + 1]

        current_time = row["time"]

        if current_time < TEST_START:
            continue

        if current_time > TEST_END:
            break

        if next_row["time"] > TEST_END:
            break

        # --------------------------------
        # MANAGE EXISTING POSITION
        # --------------------------------

        if position != 0:

            high = float(next_row["high"])
            low = float(next_row["low"])

            exit_price = None
            exit_reason = None

            if position == 1:

                # Stop checked first.
                if low <= stop_price:
                    exit_price = stop_price
                    exit_reason = "STOP"

                elif high >= target_price:
                    exit_price = target_price
                    exit_reason = "TARGET"

            else:

                # Stop checked first.
                if high >= stop_price:
                    exit_price = stop_price
                    exit_reason = "STOP"

                elif low <= target_price:
                    exit_price = target_price
                    exit_reason = "TARGET"

            if exit_price is not None:

                exit_price = calculate_exit_price(
                    exit_price,
                    position,
                    exit_reason
                )

                if position == 1:

                    gross_pnl = (
                        (exit_price - entry_price)
                        * CONTRACT_VALUE_BTC
                        * contracts
                    )

                else:

                    gross_pnl = (
                        (entry_price - exit_price)
                        * CONTRACT_VALUE_BTC
                        * contracts
                    )

                exit_notional = (
                    exit_price
                    * CONTRACT_VALUE_BTC
                    * contracts
                )

                exit_fee = (
                    exit_notional
                    * TAKER_FEE
                )

                net_pnl = (
                    gross_pnl
                    - entry_fee
                    - exit_fee
                )

                capital += (
                    gross_pnl
                    - exit_fee
                )

                risk_per_contract = (
                    abs(entry_price - stop_price)
                    * CONTRACT_VALUE_BTC
                )

                initial_risk = (
                    risk_per_contract
                    * contracts
                )

                if initial_risk != 0:
                    R = (
                        gross_pnl
                        / initial_risk
                    )
                else:
                    R = 0.0

                trades.append({
                    "direction": (
                        "LONG"
                        if position == 1
                        else "SHORT"
                    ),
                    "entry_time": entry_time,
                    "exit_time": next_row["time"],
                    "entry_price": entry_price,
                    "exit_price": exit_price,
                    "contracts": contracts,
                    "gross_pnl": gross_pnl,
                    "entry_fee": entry_fee,
                    "exit_fee": exit_fee,
                    "net_pnl": net_pnl,
                    "R": R,
                    "exit_reason": exit_reason,
                })

                position = 0
                contracts = 0
                entry_price = None
                stop_price = None
                target_price = None
                entry_fee = 0.0

                continue

        # --------------------------------
        # LOOK FOR NEW SIGNAL
        # --------------------------------

        if position != 0:
            continue

        signal = generate_signal(row)

        if signal == 0:
            continue

        direction = signal

        raw_entry = float(next_row["open"])

        entry_price = apply_slippage(
            raw_entry,
            direction
        )

        atr = float(row["atr_14"])

        if pd.isna(atr) or atr <= 0:
            continue

        stop_distance = (
            atr * ATR_MULTIPLIER
        )

        if direction == 1:

            stop_price = (
                entry_price
                - stop_distance
            )

            target_price = (
                entry_price
                + stop_distance * target_r
            )

        else:

            stop_price = (
                entry_price
                + stop_distance
            )

            target_price = (
                entry_price
                - stop_distance * target_r
            )

        risk_money = (
            capital * RISK_PER_TRADE
        )

        risk_per_contract = (
            stop_distance
            * CONTRACT_VALUE_BTC
        )

        if risk_per_contract <= 0:
            continue

        contracts_by_risk = (
            risk_money
            / risk_per_contract
        )

        max_notional = (
            capital
            * MAX_LEVERAGE
        )

        notional_per_contract = (
            entry_price
            * CONTRACT_VALUE_BTC
        )

        contracts_by_leverage = (
            max_notional
            / notional_per_contract
        )

        contracts = int(
            min(
                contracts_by_risk,
                contracts_by_leverage
            )
        )

        if contracts <= 0:
            continue

        entry_notional = (
            entry_price
            * CONTRACT_VALUE_BTC
            * contracts
        )

        entry_fee = (
            entry_notional
            * TAKER_FEE
        )

        capital -= entry_fee

        entry_time = next_row["time"]

        position = direction

    return pd.DataFrame(trades)


def summarize(trades, target_r):

    if trades.empty:

        return {
            "target_R": target_r,
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0,
            "profit_factor": 0,
            "avg_R": 0,
            "net_pnl": 0,
            "return_pct": 0,
            "max_drawdown_pct": 0,
        }

    wins = trades[
        trades["net_pnl"] > 0
    ]

    losses = trades[
        trades["net_pnl"] <= 0
    ]

    gross_profit = wins["net_pnl"].sum()

    gross_loss = abs(
        losses["net_pnl"].sum()
    )

    if gross_loss != 0:
        profit_factor = (
            gross_profit
            / gross_loss
        )
    else:
        profit_factor = float("inf")

    capital = INITIAL_CAPITAL

    equity = []

    for pnl in trades["net_pnl"]:

        capital += pnl

        equity.append(capital)

    equity_series = pd.Series(equity)

    peak = equity_series.cummax()

    drawdown = (
        equity_series - peak
    ) / peak * 100

    max_drawdown = drawdown.min()

    net_pnl = trades["net_pnl"].sum()

    return {
        "target_R": target_r,
        "trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": (
            len(wins)
            / len(trades)
            * 100
        ),
        "profit_factor": profit_factor,
        "avg_R": trades["R"].mean(),
        "net_pnl": net_pnl,
        "return_pct": (
            net_pnl
            / INITIAL_CAPITAL
            * 100
        ),
        "max_drawdown_pct": max_drawdown,
    }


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

    results = []

    print("\n========================================")
    print("TARGET STRUCTURE ANALYSIS")
    print("========================================")

    print(
        "\nTEST PERIOD:"
    )

    print(
        TEST_START,
        "→",
        TEST_END
    )

    for target_r in TARGETS:

        trades = run_backtest(
            data,
            target_r
        )

        summary = summarize(
            trades,
            target_r
        )

        results.append(summary)

    result = pd.DataFrame(results)

    print("\n========================================")
    print("TARGET COMPARISON")
    print("========================================")

    print(
        result.round(4).to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()