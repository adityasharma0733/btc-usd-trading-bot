from trading_bot.data.live_market_data import (
    LiveMarketData,
)

from trading_bot.features.indicators import (
    calculate_indicators,
)

from trading_bot.strategies.signal_engine import (
    generate_signals,
)

from trading_bot.execution.delta_executer import (
    DeltaExecutor,
)

from trading_bot.risk.trade_risk import (
    calculate_trade_risk,
)


def get_live_trade_plan():
    """
    Generate the current live trade plan.

    This function:
        1. Gets closed BTCUSD candles.
        2. Calculates indicators.
        3. Generates the strategy signal.
        4. Gets current Demo product information.
        5. Calculates stop, target, and position size.

    It does NOT place an order.
    """

    # ========================================================
    # MARKET DATA
    # ========================================================

    market_data = LiveMarketData()

    data = market_data.get_candles(
        symbol="BTCUSD",
        resolution="1h",
        candle_count=300,
    )

    # ========================================================
    # INDICATORS
    # ========================================================

    data = calculate_indicators(data)

    # ========================================================
    # SIGNAL
    # ========================================================

    data = generate_signals(data)

    latest = data.iloc[-1]

    signal = int(latest["signal"])

    # ========================================================
    # NO TRADE
    # ========================================================

    if signal == 0:
        return {
            "signal": 0,
            "signal_name": "NO TRADE",
            "time": latest["time"],
            "close": float(latest["close"]),
        }

    # ========================================================
    # GET EXCHANGE PRODUCT
    # ========================================================

    executor = DeltaExecutor()

    product_response = executor.get_product(
        "BTCUSD"
    )

    product = product_response.get("result")

    if not isinstance(product, dict):
        raise ValueError(
            "Invalid product response"
        )

    product_id = int(product["id"])

    # ========================================================
    # SIDE
    # ========================================================

    if signal == 1:
        side = "long"
        signal_name = "LONG"

    elif signal == -1:
        side = "short"
        signal_name = "SHORT"

    else:
        raise ValueError(
            "Unexpected signal value"
        )

    # ========================================================
    # TRADE RISK
    # ========================================================

    trade_risk = calculate_trade_risk(
        equity=executor.get_account_equity(),
        entry_price=float(latest["close"]),
        atr=float(latest["atr_14"]),
        side=side,
        product=product,
    )

    return {
        "signal": signal,
        "signal_name": signal_name,
        "time": latest["time"],
        "entry_price": float(latest["close"]),
        "atr": float(latest["atr_14"]),
        "stop_price": trade_risk["stop_price"],
        "target_price": trade_risk["target_price"],
        "contracts": trade_risk["contracts"],
        "risk_amount": trade_risk["risk_amount"],
        "risk_per_contract": trade_risk[
            "risk_per_contract"
        ],
        "product_id": product_id,
        "product": product,
    }


if __name__ == "__main__":

    plan = get_live_trade_plan()

    print("=" * 50)
    print("LIVE TRADE PLAN — DRY RUN")
    print("=" * 50)

    print(f"\nCandle time: {plan['time']}")
    print(f"Signal:      {plan['signal_name']}")

    if plan["signal"] != 0:

        print(f"Entry:       {plan['entry_price']}")
        print(f"ATR:         {plan['atr']}")
        print(f"Stop:        {plan['stop_price']}")
        print(f"Target:      {plan['target_price']}")
        print(f"Contracts:   {plan['contracts']}")
        print(f"Risk amount: {plan['risk_amount']}")
        print(
            f"Risk/contract: "
            f"{plan['risk_per_contract']}"
        )

    print("\nDRY RUN — NO ORDER SENT")

    print("\n" + "=" * 50)