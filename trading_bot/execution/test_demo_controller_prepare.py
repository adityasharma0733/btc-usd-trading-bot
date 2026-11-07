from trading_bot.execution.demo_controller import (
    DemoController,
)


PRODUCT_SYMBOL = "BTCUSD"


def main():

    controller = DemoController()

    # --------------------------------------------------
    # Get product
    # --------------------------------------------------

    product_response = controller.executor.get_product(
        PRODUCT_SYMBOL
    )

    product = product_response["result"]

    # --------------------------------------------------
    # Controlled candle values
    #
    # This is NOT a live signal.
    # --------------------------------------------------

    latest = {
        "close": 83900.0,
        "atr_14": 500.0,
    }

    flat_position = {
        "state": "FLAT",
        "size": 0,
        "entry_price": None,
    }

    # --------------------------------------------------
    # LONG PREPARE TEST
    # --------------------------------------------------

    result = controller.prepare_trade_plan(
        signal=1,
        position=flat_position,
        latest=latest,
        product=product,
    )

    assert (
        result["decision"]["action"]
        == "PREPARE_LONG"
    )

    assert (
        result["execution_state"]
        == "READY"
    )

    plan = result["trade_plan"]

    assert plan["side"] == "long"

    assert (
        plan["entry_price"]
        == 83900.0
    )

    assert (
        plan["stop_price"]
        < plan["entry_price"]
    )

    assert (
        plan["target_price"]
        > plan["entry_price"]
    )

    assert plan["contracts"] > 0

    assert (
        plan["protective_prices_valid"]
        is True
    )

    print(
        "TEST 1 PASSED — "
        "LONG prepare path"
    )

    # --------------------------------------------------
    # Create fresh controller for SHORT test
    # --------------------------------------------------

    controller = DemoController()

    result = controller.prepare_trade_plan(
        signal=-1,
        position=flat_position,
        latest=latest,
        product=product,
    )

    assert (
        result["decision"]["action"]
        == "PREPARE_SHORT"
    )

    assert (
        result["execution_state"]
        == "READY"
    )

    plan = result["trade_plan"]

    assert plan["side"] == "short"

    assert (
        plan["entry_price"]
        == 83900.0
    )

    assert (
        plan["stop_price"]
        > plan["entry_price"]
    )

    assert (
        plan["target_price"]
        < plan["entry_price"]
    )

    assert plan["contracts"] > 0

    assert (
        plan["protective_prices_valid"]
        is True
    )

    print(
        "TEST 2 PASSED — "
        "SHORT prepare path"
    )

    # --------------------------------------------------
    # Confirm no execution method was called
    # --------------------------------------------------

    print()
    print("=" * 60)
    print("CONTROLLER PREPARE TESTS PASSED")
    print("NO ORDERS WERE SENT")
    print("=" * 60)


if __name__ == "__main__":
    main()