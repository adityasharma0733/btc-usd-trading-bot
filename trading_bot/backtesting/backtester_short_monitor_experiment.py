import pandas as pd
import os

from trading_bot.risk.funding import calculate_funding_payment
from trading_bot.strategies.signal_engine import generate_signals


# ============================================================
# CONFIGURATION
# ============================================================

DATA_FILE = "trading_bot/data/BTCUSD_1h_features.csv"
FUNDING_FILE = "trading_bot/data/BTCUSD_1h_funding.csv"
MARK_FILE = "trading_bot/data/BTCUSD_1h_mark.csv"

INITIAL_CAPITAL = 1000.0
USE_FUNDING = False

TRAIN_RATIO = 0.70
BACKTEST_MODE = "TEST"


RISK_PER_TRADE = 0.01       # 1% of capital
ATR_MULTIPLIER = 1.0        # Stop = 1 ATR
REWARD_RISK = 3.0            # Target = 3R
MAX_LEVERAGE = 3.0
CONTRACT_VALUE_BTC = 0.001
TAKER_FEE = 0.0005           # 0.05%
SLIPPAGE = 0.0001            # 0.01%
TICK_SIZE = 0.50


# ============================================================
# LOAD MAIN DATA
# ============================================================

print("=" * 60)
print("BTCUSD TREND STRATEGY BACKTEST")
print("=" * 60)

print("\nLoading:")
print(DATA_FILE)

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

print("\nCandles loaded:", len(data))

# ============================================================
# 70/30 TRAIN / OUT-OF-SAMPLE SPLIT
# ============================================================

split_index = int(len(data) * TRAIN_RATIO)

train_data = data.iloc[:split_index].copy()
test_data = data.iloc[split_index:].copy()

print("\n" + "=" * 60)
print("DATA SPLIT")
print("=" * 60)

print("\nTraining period:")
print("Candles:", len(train_data))
print("Start :", train_data["time"].iloc[0])
print("End   :", train_data["time"].iloc[-1])

print("\nOut-of-sample period:")
print("Candles:", len(test_data))
print("Start :", test_data["time"].iloc[0])
print("End   :", test_data["time"].iloc[-1])

# ============================================================
# SELECT BACKTEST PERIOD
# ============================================================

if BACKTEST_MODE == "TRAIN":

    backtest_start = train_data["time"].iloc[0]
    backtest_end = train_data["time"].iloc[-1]

elif BACKTEST_MODE == "TEST":

    backtest_start = test_data["time"].iloc[0]
    backtest_end = test_data["time"].iloc[-1]

elif BACKTEST_MODE == "FULL":

    backtest_start = data["time"].iloc[0]
    backtest_end = data["time"].iloc[-1]

else:

    raise ValueError(
        "BACKTEST_MODE must be FULL, TRAIN, or TEST"
    )

print("\n" + "=" * 60)
print("BACKTEST MODE")
print("=" * 60)

print("Mode :", BACKTEST_MODE)
print("Start:", backtest_start)
print("End  :", backtest_end)


# ============================================================
# LOAD FUNDING DATA
# ============================================================

print("\nLoading funding data:")
print(FUNDING_FILE)

funding = pd.read_csv(FUNDING_FILE)

funding["time"] = pd.to_datetime(
    funding["time"],
    utc=True
)

funding = (
    funding
    .sort_values("time")
    .drop_duplicates("time")
    .reset_index(drop=True)
)

# ============================================================
# KEEP ONLY ACTUAL FUNDING EVENT TIMES
# ============================================================
#
# BTCUSD funding is exchanged every 8 hours:
# 00:00 UTC
# 08:00 UTC
# 16:00 UTC
#
# The downloaded funding file contains hourly observations,
# so we must NOT charge funding on every hourly candle.

funding = funding[
    funding["time"].dt.hour.isin([0, 8, 16])
].copy()

# Historical funding candles store the funding rate in "close"
funding = funding[
    ["time", "close"]
].rename(
    columns={"close": "funding_rate"}
)

print(
    "Actual funding events after filtering:",
    len(funding)
)

# ============================================================
# FUNDING RATE DATA VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("FUNDING RATE VALIDATION")
print("=" * 60)

print("\nFunding rate statistics:")

print(
    funding["funding_rate"].describe()
)

print("\nMinimum funding rate:")
print(
    funding["funding_rate"].min()
)

print("\nMaximum funding rate:")
print(
    funding["funding_rate"].max()
)

print("\nMean funding rate:")
print(
    funding["funding_rate"].mean()
)

print("\nMedian funding rate:")
print(
    funding["funding_rate"].median()
)

print("\nLargest positive funding rates:")
print(
    funding.nlargest(
        10,
        "funding_rate"
    )[["time", "funding_rate"]]
)

print("\nLargest negative funding rates:")
print(
    funding.nsmallest(
        10,
        "funding_rate"
    )[["time", "funding_rate"]]
)
# ============================================================
# RAW FUNDING ROWS
# ============================================================

print(
    funding.head(10).to_string(index=False)
)

print(
    funding.tail(10).to_string(index=False)
)
# ============================================================
# LOAD MARK PRICE DATA
# ============================================================

print("\nLoading mark price data:")
print(MARK_FILE)

mark = pd.read_csv(MARK_FILE)

mark["time"] = pd.to_datetime(
    mark["time"],
    utc=True
)

mark = (
    mark
    .sort_values("time")
    .drop_duplicates("time")
    .reset_index(drop=True)
)

# Historical mark-price candles store mark price in "close"
mark = mark[
    ["time", "close"]
].rename(
    columns={"close": "mark_price"}
)

print("Mark events loaded:", len(mark))


# ============================================================
# MERGE FUNDING + MARK PRICE
# ============================================================

data = data.merge(
    funding,
    on="time",
    how="left"
)

data = data.merge(
    mark,
    on="time",
    how="left"
)


# ============================================================
# CHECK FUNDING / MARK DATA
# ============================================================

funding_count = data["funding_rate"].notna().sum()
mark_count = data["mark_price"].notna().sum()

print("\nFunding events matched:", funding_count)
print("Mark prices matched:", mark_count)

if funding_count == 0:
    raise RuntimeError("No funding events matched the trading data.")

if mark_count == 0:
    raise RuntimeError("No mark prices matched the trading data.")


# ============================================================
# GENERATE STRATEGY SIGNALS
# ============================================================

data = generate_signals(data)


# ============================================================
# BACKTEST VARIABLES
# ============================================================

capital = INITIAL_CAPITAL

position = 0
# ========================================================
# SHORT TRADE SELF-MONITOR
# ========================================================

short_trade_r_history = []
SHORT_MONITOR_WINDOW = 50

entry_price = 0.0
stop_price = 0.0
target_price = 0.0

contracts = 0

entry_time = None
entry_fee = 0.0

# Funding accumulated during current trade
trade_funding = 0.0
trade_funding_events = 0

# Statistics
total_entry_fees = 0.0
total_exit_fees = 0.0

total_funding_paid = 0.0
total_funding_received = 0.0

trades = []
equity_curve = []


# ============================================================
# MAIN BACKTEST LOOP
# ============================================================

for i in range(len(data) - 1):

    row = data.iloc[i]
    next_row = data.iloc[i + 1]

    # Only execute trades inside selected period

    if row["time"] < backtest_start:
        continue

    if row["time"] > backtest_end:
        break

    # Do not open a trade if the next candle is outside
    # the selected backtest period.

    if next_row["time"] > backtest_end:
        break

    # --------------------------------------------------------
    # STOP IF CAPITAL IS EXHAUSTED
    # --------------------------------------------------------

    if capital <= 0:
        print("\nCapital exhausted.")
        break


    # ========================================================
    # APPLY FUNDING
    # ========================================================

    if (
    USE_FUNDING
    and position != 0
    and entry_time is not None
    and entry_time < row["time"]
    and pd.notna(row["funding_rate"])
    and pd.notna(row["mark_price"])
    ):

        funding_rate = float(
        row["funding_rate"]
       )

        mark_price = float(
        row["mark_price"]
       )

        funding_cashflow = calculate_funding_payment(
            contracts=contracts,
            contract_value_btc=CONTRACT_VALUE_BTC,
            mark_price=mark_price,
            funding_rate=funding_rate,
            position=position
        )

        # Funding is recorded, but excluded from future position sizing

        # Add funding to current trade
        trade_funding += funding_cashflow
        trade_funding_events += 1

        # Funding statistics
        if funding_cashflow < 0:

            total_funding_paid += abs(
                funding_cashflow
            )

        else:

            total_funding_received += (
                 funding_cashflow
            )



    # ========================================================
    # MANAGE EXISTING POSITION
    # ========================================================

    if position != 0:

        # ----------------------------------------------------
        # INTRATRADE EQUITY MARK
        # ----------------------------------------------------

        mark_price = float(next_row["close"])

        if position == 1:

            unrealized_pnl = (
                (mark_price - entry_price)
                * CONTRACT_VALUE_BTC
                * contracts
            )

        else:

            unrealized_pnl = (
                (entry_price - mark_price)
                * CONTRACT_VALUE_BTC
                * contracts
            )

        marked_equity = (
            capital
            + unrealized_pnl
        )

        equity_curve.append({

            "time": next_row["time"],

            "capital": capital,

            "position": position,

            "entry_price": entry_price,

            "mark_price": mark_price,

            "unrealized_pnl": unrealized_pnl,

            "equity": marked_equity

        })

        exit_price = None
        exit_reason = None

        # ----------------------------------------------------
        # LONG
        # ----------------------------------------------------

        if position == 1:

            # Conservative assumption:
            # If SL and TP are both touched in same candle,
            # assume STOP was hit first.

            if next_row["low"] <= stop_price:

                exit_price = stop_price
                exit_reason = "STOP"

            elif next_row["high"] >= target_price:

                exit_price = target_price
                exit_reason = "TARGET"


        # ----------------------------------------------------
        # SHORT
        # ----------------------------------------------------

        elif position == -1:

            if next_row["high"] >= stop_price:

                exit_price = stop_price
                exit_reason = "STOP"

            elif next_row["low"] <= target_price:

                exit_price = target_price
                exit_reason = "TARGET"


        # ====================================================
        # EXIT POSITION
        # ====================================================

        if exit_price is not None:

            # ------------------------------------------------
            # APPLY SLIPPAGE
            # ------------------------------------------------

            if position == 1:

                actual_exit = (
                    exit_price
                    * (1 - SLIPPAGE)
                )

            else:

                actual_exit = (
                    exit_price
                    * (1 + SLIPPAGE)
                )


            # ------------------------------------------------
            # ROUND TO DELTA TICK SIZE
            # ------------------------------------------------

            actual_exit = round(
                actual_exit / TICK_SIZE
            ) * TICK_SIZE


            # ------------------------------------------------
            # EXIT NOTIONAL
            # ------------------------------------------------

            exit_notional = (
                contracts
                * CONTRACT_VALUE_BTC
                * actual_exit
            )


            # ------------------------------------------------
            # EXIT FEE
            # ------------------------------------------------

            exit_fee = (
                exit_notional
                * TAKER_FEE
            )

            total_exit_fees += exit_fee


            # ------------------------------------------------
            # GROSS P&L
            # ------------------------------------------------

            if position == 1:

                gross_pnl = (
                    (actual_exit - entry_price)
                    * CONTRACT_VALUE_BTC
                    * contracts
                )

            else:

                gross_pnl = (
                    (entry_price - actual_exit)
                    * CONTRACT_VALUE_BTC
                    * contracts
                )


            # ------------------------------------------------
            # NET P&L
            #
            # Funding is already applied to capital above,
            # so it is included here for reporting only.
            # ------------------------------------------------

            net_pnl = (
                gross_pnl
                - entry_fee
                - exit_fee
                + trade_funding
            )


            # ------------------------------------------------
            # CAPITAL UPDATE
            #
            # Entry fee was already deducted at entry.
            # Funding was already applied.
            # Therefore only gross P&L and exit fee are
            # applied here.
            # ------------------------------------------------

            capital += gross_pnl
            capital -= exit_fee


            # ------------------------------------------------
            # R MULTIPLE
            # ------------------------------------------------

            risk_per_contract = (
                abs(entry_price - stop_price)
                * CONTRACT_VALUE_BTC
            )

            initial_risk = (
                risk_per_contract
                * contracts
            )

            if initial_risk > 0:

                r_multiple = (
                    net_pnl / initial_risk
                )

            else:

                r_multiple = 0.0


            # ------------------------------------------------
            # SAVE TRADE
            # ------------------------------------------------

            trades.append({

                "entry_time": entry_time,

                "exit_time": next_row["time"],

                "direction": (
                    "LONG"
                    if position == 1
                    else "SHORT"
                ),

                "entry_price": entry_price,

                "exit_price": actual_exit,

                "stop": stop_price,

                "target": target_price,

                "contracts": contracts,

                "entry_fee": entry_fee,

                "exit_fee": exit_fee,

                "gross_pnl": gross_pnl,

                "funding_net": trade_funding,
                "funding_events": trade_funding_events,

                "net_pnl": net_pnl,

                "R": r_multiple,

                "exit_reason": exit_reason,

                "capital_after_trade": capital

            })

            # ------------------------------------------------
            # UPDATE SHORT SELF-MONITOR
            # ------------------------------------------------

            if position == -1:
                short_trade_r_history.append(r_multiple)
            # ------------------------------------------------
            # EQUITY CURVE
            # ------------------------------------------------

            equity_curve.append({

                "time": next_row["time"],

                "capital": capital

            })


            # ------------------------------------------------
            # RESET POSITION
            # ------------------------------------------------

            position = 0

            entry_price = 0.0
            stop_price = 0.0
            target_price = 0.0

            contracts = 0

            entry_time = None
            entry_fee = 0.0

            trade_funding = 0.0


    # ========================================================
    # OPEN NEW POSITION
    # ========================================================

    if position == 0:

        signal = int(row["signal"])

        if signal == 0:
             continue

        # ----------------------------------------------------
        # SHORT SELF-MONITOR
        # ----------------------------------------------------
        # Use only completed SHORT trades.
        # The current trade is never included.
        # Start monitoring only after 50 completed SHORT trades.
        # If the previous 50 SHORT trades have negative
        # average R, skip this new SHORT signal.
        # ----------------------------------------------------

        if signal == -1 and len(short_trade_r_history) >= SHORT_MONITOR_WINDOW:

            recent_short_r = short_trade_r_history[-SHORT_MONITOR_WINDOW:]
            recent_short_avg_r = sum(recent_short_r) / SHORT_MONITOR_WINDOW

            if recent_short_avg_r < 0:
                continue


        # ----------------------------------------------------
        # ATR
        # ----------------------------------------------------

        atr = float(row["atr_14"])

        if atr <= 0:
            continue


        # ----------------------------------------------------
        # ENTRY AT NEXT CANDLE OPEN
        # ----------------------------------------------------

        raw_entry = float(next_row["open"])


        # ----------------------------------------------------
        # APPLY SLIPPAGE
        # ----------------------------------------------------

        if signal == 1:

            entry_price = (
                raw_entry
                * (1 + SLIPPAGE)
            )

        else:

            entry_price = (
                raw_entry
                * (1 - SLIPPAGE)
            )


        # ----------------------------------------------------
        # ROUND TO DELTA TICK SIZE
        # ----------------------------------------------------

        entry_price = round(
            entry_price / TICK_SIZE
        ) * TICK_SIZE


        # ----------------------------------------------------
        # STOP DISTANCE
        # ----------------------------------------------------

        stop_distance = (
            atr
            * ATR_MULTIPLIER
        )


        # ----------------------------------------------------
        # STOP + TARGET
        # ----------------------------------------------------

        if signal == 1:

            stop_price = (
                entry_price
                - stop_distance
            )

            target_price = (
                entry_price
                + stop_distance * REWARD_RISK
            )

        else:

            stop_price = (
                entry_price
                + stop_distance
            )

            target_price = (
                entry_price
                - stop_distance * REWARD_RISK
            )


        # ----------------------------------------------------
        # POSITION SIZE
        # ----------------------------------------------------

        risk_money = (
            capital
            * RISK_PER_TRADE
        )


        # Risk per contract in USD

        risk_per_contract = (
            stop_distance
            * CONTRACT_VALUE_BTC
        )

        if risk_per_contract <= 0:
            continue


        # Contracts allowed by risk

        contracts_by_risk = (
            risk_money
            / risk_per_contract
        )


        # ----------------------------------------------------
        # LEVERAGE LIMIT
        # ----------------------------------------------------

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


        # ----------------------------------------------------
        # FINAL CONTRACT COUNT
        # ----------------------------------------------------

        contracts = int(
            min(
                contracts_by_risk,
                contracts_by_leverage
            )
        )


        if contracts < 1:
            continue


        # ----------------------------------------------------
        # ENTRY FEE
        # ----------------------------------------------------

        entry_notional = (
            contracts
            * CONTRACT_VALUE_BTC
            * entry_price
        )

        entry_fee = (
            entry_notional
            * TAKER_FEE
        )

        capital -= entry_fee

        total_entry_fees += entry_fee


        # ----------------------------------------------------
        # OPEN POSITION
        # ----------------------------------------------------

        position = signal

        entry_time = next_row["time"]

        trade_funding = 0.0
        trade_funding_events = 0


# ============================================================
# CLOSE ANY OPEN POSITION AT END
# ============================================================

if position != 0:

    final_price = float(
    data.loc[
        data["time"] == backtest_end,
        "close"
    ].iloc[0]
    )



    if position == 1:

        actual_exit = (
            final_price
            * (1 - SLIPPAGE)
        )

    else:

        actual_exit = (
            final_price
            * (1 + SLIPPAGE)
        )


    actual_exit = round(
        actual_exit / TICK_SIZE
    ) * TICK_SIZE


    # --------------------------------------------------------
    # EXIT NOTIONAL
    # --------------------------------------------------------

    exit_notional = (
        contracts
        * CONTRACT_VALUE_BTC
        * actual_exit
    )


    exit_fee = (
        exit_notional
        * TAKER_FEE
    )

    total_exit_fees += exit_fee


    # --------------------------------------------------------
    # GROSS P&L
    # --------------------------------------------------------

    if position == 1:

        gross_pnl = (
            (actual_exit - entry_price)
            * CONTRACT_VALUE_BTC
            * contracts
        )

    else:

        gross_pnl = (
            (entry_price - actual_exit)
            * CONTRACT_VALUE_BTC
            * contracts
        )


    net_pnl = (
        gross_pnl
        - entry_fee
        - exit_fee
        + trade_funding
    )


    capital += gross_pnl
    capital -= exit_fee


    # --------------------------------------------------------
    # R MULTIPLE
    # --------------------------------------------------------

    risk_per_contract = (
        abs(entry_price - stop_price)
        * CONTRACT_VALUE_BTC
    )

    initial_risk = (
        risk_per_contract
        * contracts
    )

    if initial_risk > 0:

        r_multiple = (
            net_pnl / initial_risk
        )

    else:

        r_multiple = 0.0


    trades.append({

        "entry_time": entry_time,

        "exit_time": backtest_end,

        "direction": (
            "LONG"
            if position == 1
            else "SHORT"
        ),

        "entry_price": entry_price,

        "exit_price": actual_exit,

        "stop": stop_price,

        "target": target_price,

        "contracts": contracts,

        "entry_fee": entry_fee,

        "exit_fee": exit_fee,

        "gross_pnl": gross_pnl,

        "funding_net": trade_funding,
        "funding_events": trade_funding_events,

        "net_pnl": net_pnl,

        "R": r_multiple,

        "exit_reason": "END_OF_DATA",

        "capital_after_trade": capital

    })


    equity_curve.append({

        "time": backtest_end,

        "capital": capital

    })


# ============================================================
# RESULTS DATAFRAMES
# ============================================================

trades_df = pd.DataFrame(trades)

equity_df = pd.DataFrame(equity_curve)


# ============================================================
# DRAW DOWN
# ============================================================

if len(equity_df) > 0:

    equity_df["equity_for_drawdown"] = (
        equity_df["equity"]
        .fillna(equity_df["capital"])
    )

    equity_df["peak"] = (
        equity_df["equity_for_drawdown"].cummax()
    )

    equity_df["drawdown"] = (
        equity_df["equity_for_drawdown"]
        - equity_df["peak"]
    )

    equity_df["drawdown_pct"] = (
        equity_df["drawdown"]
        / equity_df["peak"]
        * 100
    )

    max_drawdown = (
        equity_df["drawdown_pct"].min()
    )

    max_drawdown = (
        equity_df["drawdown_pct"].min()
    )

else:

    max_drawdown = 0.0


# ============================================================
# BASIC RESULTS
# ============================================================

print("\n" + "=" * 60)
print("BACKTEST RESULTS")
print("=" * 60)

print(
    f"\nInitial capital     : ${INITIAL_CAPITAL:.2f}"
)

print(
    f"Final capital       : ${capital:.2f}"
)

net_result = (
    capital
    - INITIAL_CAPITAL
)

return_pct = (
    net_result
    / INITIAL_CAPITAL
    * 100
)

print(
    f"Net result          : ${net_result:.2f}"
)

print(
    f"Return              : {return_pct:.2f}%"
)

print(
    f"Completed trades    : {len(trades_df)}"
)

print(
    f"Maximum drawdown    : {max_drawdown:.2f}%"
)


# ============================================================
# TRADE STATISTICS
# ============================================================

print("\n" + "=" * 60)
print("TRADE STATISTICS")
print("=" * 60)


if len(trades_df) > 0:

    winners = trades_df[
        trades_df["net_pnl"] > 0
    ]

    losers = trades_df[
        trades_df["net_pnl"] < 0
    ]


    # --------------------------------------------------------
    # WIN RATE
    # --------------------------------------------------------

    win_rate = (
        len(winners)
        / len(trades_df)
        * 100
    )


    # --------------------------------------------------------
    # TOTAL WIN / LOSS
    # --------------------------------------------------------

    total_wins = (
        winners["net_pnl"].sum()
    )

    total_losses = abs(
        losers["net_pnl"].sum()
    )


    # --------------------------------------------------------
    # PROFIT FACTOR
    # --------------------------------------------------------

    if total_losses > 0:

        profit_factor = (
            total_wins
            / total_losses
        )

    else:

        profit_factor = float("inf")


    # --------------------------------------------------------
    # EXPECTANCY
    # --------------------------------------------------------

    expectancy = (
        trades_df["net_pnl"].mean()
    )


    # --------------------------------------------------------
    # R STATISTICS
    # --------------------------------------------------------

    avg_r = (
        trades_df["R"].mean()
    )

    avg_win_r = (
        winners["R"].mean()
        if len(winners) > 0
        else 0
    )

    avg_loss_r = (
        losers["R"].mean()
        if len(losers) > 0
        else 0
    )


    # --------------------------------------------------------
    # FUNDING
    # --------------------------------------------------------

    total_funding = (
        total_funding_received
        - total_funding_paid
    )


    # --------------------------------------------------------
    # PRINT
    # --------------------------------------------------------

    print(
        f"\nWinning trades      : {len(winners)}"
    )

    print(
        f"Losing trades       : {len(losers)}"
    )

    print(
        f"Win rate            : {win_rate:.2f}%"
    )

    print(
        f"Profit factor       : {profit_factor:.2f}"
    )

    print(
        f"Average R           : {avg_r:.3f}R"
    )

    print(
        f"Average win         : {avg_win_r:.3f}R"
    )

    print(
        f"Average loss        : {avg_loss_r:.3f}R"
    )

    print(
        f"Best trade          : ${trades_df['net_pnl'].max():.2f}"
    )

    print(
        f"Worst trade         : ${trades_df['net_pnl'].min():.2f}"
    )

    print(
        f"Expectancy          : ${expectancy:.2f}"
    )

    print(
        f"\nEntry fees          : ${total_entry_fees:.2f}"
    )

    print(
        f"Exit fees           : ${total_exit_fees:.2f}"
    )

    print(
        f"Total fees          : ${total_entry_fees + total_exit_fees:.2f}"
    )

    print(
        f"\nFunding paid        : ${total_funding_paid:.2f}"
    )

    print(
        f"Funding received    : ${total_funding_received:.2f}"
    )

    print(
        f"Net funding         : ${total_funding:.2f}"
    )
# ============================================================
# ENTRY CONDITION ANALYSIS
# ============================================================

print("\n" + "=" * 60)
print("ENTRY CONDITION ANALYSIS")
print("=" * 60)

if len(trades_df) > 0:

    analysis_df = trades_df.copy()

    # Convert entry time
    analysis_df["entry_time"] = pd.to_datetime(
        analysis_df["entry_time"],
        utc=True
    )

    # Entry hour in UTC
    analysis_df["entry_hour"] = (
        analysis_df["entry_time"].dt.hour
    )

    # --------------------------------------------------------
    # WINNERS / LOSERS
    # --------------------------------------------------------

    winners = analysis_df[
        analysis_df["net_pnl"] > 0
    ]

    losers = analysis_df[
        analysis_df["net_pnl"] <= 0
    ]

    print("\nWINNING TRADES:")
    print("Count:", len(winners))

    print(
        "Average net P&L:",
        winners["net_pnl"].mean()
    )

    print(
        "Average entry hour:",
        winners["entry_hour"].mean()
    )

    print("\nLOSING TRADES:")
    print("Count:", len(losers))

    print(
        "Average net P&L:",
        losers["net_pnl"].mean()
    )

    print(
        "Average entry hour:",
        losers["entry_hour"].mean()
    )

    # --------------------------------------------------------
    # ENTRY HOUR ANALYSIS
    # --------------------------------------------------------

    print("\nRESULT BY ENTRY HOUR:")

    hourly = (
        analysis_df
        .groupby("entry_hour")
        .agg(
            trades=("net_pnl", "count"),
            wins=("net_pnl", lambda x: (x > 0).sum()),
            net_pnl=("net_pnl", "sum"),
            avg_pnl=("net_pnl", "mean")
        )
    )

    hourly["win_rate"] = (
        hourly["wins"]
        / hourly["trades"]
        * 100
    )

    print(
        hourly.to_string()
    )

    # --------------------------------------------------------
    # BEST / WORST HOURS
    # --------------------------------------------------------

    print("\nENTRY HOUR SUMMARY:")

    best_hour = hourly["net_pnl"].idxmax()
    worst_hour = hourly["net_pnl"].idxmin()

    print(
        "Best net hour:",
        best_hour,
        "UTC"
    )

    print(
        "Best hour net P&L:",
        hourly.loc[
            best_hour,
            "net_pnl"
        ]
    )

    print(
        "Worst net hour:",
        worst_hour,
        "UTC"
    )

    print(
        "Worst hour net P&L:",
        hourly.loc[
            worst_hour,
            "net_pnl"
        ]
    )

else:

    print("No completed trades available.")
# ============================================================
# TRADE DIAGNOSTICS
# ============================================================

print("\n" + "=" * 60)
print("TRADE DIAGNOSTICS")
print("=" * 60)

if len(trades_df) > 0:

    # --------------------------------------------------------
    # EXIT REASON ANALYSIS
    # --------------------------------------------------------

    stop_trades = trades_df[
        trades_df["exit_reason"] == "STOP"
    ]

    target_trades = trades_df[
        trades_df["exit_reason"] == "TARGET"
    ]

    end_trades = trades_df[
        trades_df["exit_reason"] == "END_OF_DATA"
    ]

    print(
        f"\nSTOP trades          : {len(stop_trades)}"
    )

    print(
        f"TARGET trades        : {len(target_trades)}"
    )

    print(
        f"End-of-data trades   : {len(end_trades)}"
    )


    # --------------------------------------------------------
    # STOP TRADE R
    # --------------------------------------------------------

    if len(stop_trades) > 0:

        print(
            f"\nAverage STOP R      : "
            f"{stop_trades['R'].mean():.3f}R"
        )

        print(
            f"Total STOP P&L      : "
            f"${stop_trades['net_pnl'].sum():.2f}"
        )


    # --------------------------------------------------------
    # TARGET TRADE R
    # --------------------------------------------------------

    if len(target_trades) > 0:

        print(
            f"\nAverage TARGET R    : "
            f"{target_trades['R'].mean():.3f}R"
        )

        print(
            f"Total TARGET P&L    : "
            f"${target_trades['net_pnl'].sum():.2f}"
        )


    # --------------------------------------------------------
    # GROSS P&L
    # --------------------------------------------------------

    total_gross_pnl = (
        trades_df["gross_pnl"].sum()
    )

    total_net_pnl = (
        trades_df["net_pnl"].sum()
    )

    total_funding_trade = (
        trades_df["funding_net"].sum()
    )

    print(
        f"\nTotal gross P&L     : "
        f"${total_gross_pnl:.2f}"
    )

    print(
        f"Total funding       : "
        f"${total_funding_trade:.2f}"
    )

    print(
        f"Total net P&L       : "
        f"${total_net_pnl:.2f}"
    )


    # --------------------------------------------------------
    # LONG / SHORT ANALYSIS
    # --------------------------------------------------------

    long_trades = trades_df[
        trades_df["direction"] == "LONG"
    ]

    short_trades = trades_df[
        trades_df["direction"] == "SHORT"
    ]

    print("\n--- DIRECTION ANALYSIS ---")

    print(
        f"\nLONG trades         : "
        f"{len(long_trades)}"
    )

    if len(long_trades) > 0:

        print(
            f"LONG net P&L        : "
            f"${long_trades['net_pnl'].sum():.2f}"
        )

        print(
            f"LONG average R      : "
            f"{long_trades['R'].mean():.3f}R"
        )


    print(
        f"\nSHORT trades        : "
        f"{len(short_trades)}"
    )

    if len(short_trades) > 0:

        print(
            f"SHORT net P&L       : "
            f"${short_trades['net_pnl'].sum():.2f}"
        )

        print(
            f"SHORT average R     : "
            f"{short_trades['R'].mean():.3f}R"
        )


    # --------------------------------------------------------
    # WINNING / LOSING R
    # --------------------------------------------------------

    winners = trades_df[
        trades_df["net_pnl"] > 0
    ]

    losers = trades_df[
        trades_df["net_pnl"] < 0
    ]

    print("\n--- R ANALYSIS ---")

    if len(winners) > 0:

        print(
            f"\nWinning trades avg R: "
            f"{winners['R'].mean():.3f}R"
        )

    if len(losers) > 0:

        print(
            f"Losing trades avg R : "
            f"{losers['R'].mean():.3f}R"
        )


    # --------------------------------------------------------
    # COST BREAKDOWN
    # --------------------------------------------------------

    print("\n--- COST BREAKDOWN ---")

    total_fees = (
        total_entry_fees
        + total_exit_fees
    )

    print(
        f"\nGross P&L           : "
        f"${total_gross_pnl:.2f}"
    )

    print(
        f"Trading fees        : "
        f"-${total_fees:.2f}"
    )

    print(
        f"Funding             : "
        f"${total_funding_trade:.2f}"
    )

    calculated_net = (
        total_gross_pnl
        - total_fees
        + total_funding_trade
    )

    print(
        f"Calculated net      : "
        f"${calculated_net:.2f}"
    )


    # --------------------------------------------------------
    # DATA QUALITY CHECK
    # --------------------------------------------------------

    print("\n--- DATA CHECK ---")

    print(
        f"\nTrades with missing R: "
        f"{trades_df['R'].isna().sum()}"
    )

    print(
        f"Trades with missing funding: "
        f"{trades_df['funding_net'].isna().sum()}"
    )

    print(
        f"Trades with missing entry fee: "
        f"{trades_df['entry_fee'].isna().sum()}"
    )

    print(
        f"Trades with missing exit fee: "
        f"{trades_df['exit_fee'].isna().sum()}"
    )
# ============================================================
# SAVE RESULTS
# ============================================================

RESULTS_DIR = (
    "trading_bot/backtesting/results"
)

os.makedirs(
    RESULTS_DIR,
    exist_ok=True
)


# ------------------------------------------------------------
# SAVE TRADES
# ------------------------------------------------------------

trades_file = (
    f"{RESULTS_DIR}/trades_{BACKTEST_MODE.lower()}.csv"
)

trades_df.to_csv(
    trades_file,
    index=False
)


# ------------------------------------------------------------
# SAVE EQUITY CURVE
# ------------------------------------------------------------

equity_file = (
    f"{RESULTS_DIR}/equity_curve_{BACKTEST_MODE.lower()}.csv"
)

equity_df.to_csv(
    equity_file,
    index=False
)


# ============================================================
# FINAL MESSAGE
# ============================================================

print("\nEquity curve saved to:")
print(equity_file)

print("\nTrades saved to:")
print(trades_file)

print("\n" + "=" * 60)
print("BACKTEST COMPLETE")
print("=" * 60)