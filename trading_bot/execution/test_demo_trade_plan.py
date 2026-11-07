from trading_bot.execution.delta_executer import DeltaExecutor
from trading_bot.execution.protective_order_manager import (
    ProtectiveOrderManager,
)
from trading_bot.risk.trade_risk import calculate_trade_risk


PRODUCT_SYMBOL = "BTCUSD"


def test_trade_plan(side):

    executor = DeltaExecutor()

    protective_manager = ProtectiveOrderManager()

    # --------------------------------------------------
    # 1. Get Demo product
    # --------------------------------------------------

    product_response = executor.get_product(
        PRODUCT_SYMBOL
    )

    product = product_response["result"]

    product_id = int(product["id"])

    print()
    print("=" * 60)
    print(f"TESTING {side.upper()} TRADE PLAN")
    print("=" * 60)

    print(f"Product ID: {product_id}")

    # --------------------------------------------------
    # 2. Get current Demo equity
    # --------------------------------------------------

    equity = executor.get_account_equity()

    print(f"Equity: {equity}")

    # --------------------------------------------------
    # 3. Controlled test market values
    #
    # We intentionally use fixed values here.
    # This is NOT a live signal.
    # --------------------------------------------------

    entry_price = 83900.0
    atr = 500.0

    print(f"Test entry: {entry_price}")
    print(f"Test ATR:   {atr}")

    # --------------------------------------------------
    # 4. Calculate complete trade risk
    # --------------------------------------------------

    trade_risk = calculate_trade_risk(
        equity=equity,
        entry_price=entry_price,
        atr=atr,
        side=side,
        product=product,
    )

    print()
    print("TRADE PLAN")

    print(
        f"Entry:          "
        f"{trade_risk['entry_price']}"
    )

    print(
        f"Stop:           "
        f"{trade_risk['stop_price']}"
    )

    print(
        f"Target:         "
        f"{trade_risk['target_price']}"
    )

    print(
        f"Contracts:      "
        f"{trade_risk['contracts']}"
    )

    print(
        f"Risk amount:    "
        f"{trade_risk['risk_amount']}"
    )

    print(
        f"Risk/contract:  "
        f"{trade_risk['risk_per_contract']}"
    )

    # --------------------------------------------------
    # 5. Validate protective prices
    # --------------------------------------------------

    valid = protective_manager.validate_prices(
        side=side,
        entry_price=trade_risk["entry_price"],
        stop_price=trade_risk["stop_price"],
        target_price=trade_risk["target_price"],
    )

    assert valid is True

    # --------------------------------------------------
    # 6. Safety assertions
    # --------------------------------------------------

    assert trade_risk["contracts"] > 0

    assert trade_risk["risk_amount"] > 0

    assert trade_risk["risk_per_contract"] > 0

    if side == "long":

        assert (
            trade_risk["stop_price"]
            < trade_risk["entry_price"]
        )

        assert (
            trade_risk["target_price"]
            > trade_risk["entry_price"]
        )

    elif side == "short":

        assert (
            trade_risk["stop_price"]
            > trade_risk["entry_price"]
        )

        assert (
            trade_risk["target_price"]
            < trade_risk["entry_price"]
        )

    print()
    print(
        "PROTECTIVE PRICES: VALID"
    )

    print(
        f"POSITION SIZE: "
        f"{trade_risk['contracts']} CONTRACTS"
    )

    print()
    print(
        "NO ORDER SENT"
    )


def main():

    test_trade_plan("long")

    test_trade_plan("short")

    print()
    print("=" * 60)
    print("TRADE PLAN TESTS PASSED")
    print("NO ORDERS WERE SENT")
    print("=" * 60)


if __name__ == "__main__":
    main()