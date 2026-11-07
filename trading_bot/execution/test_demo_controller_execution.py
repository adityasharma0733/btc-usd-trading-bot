from trading_bot.execution.demo_controller import DemoController


def run_test(signal):
    controller = DemoController()

    product_response = controller.executor.get_product("BTCUSD")
    product = product_response["result"]

    position = {
        "state": "FLAT",
        "size": 0,
        "entry_price": None,
    }

    latest = {
        "time": "2026-09-26 15:00:00+00:00",
        "close": 83900.0,
        "atr_14": 500.0,
    }

    result = controller.prepare_trade_plan(
        signal=signal,
        position=position,
        latest=latest,
        product=product,
    )

    return controller, product, result


def validate(
    controller,
    product_id,
    side,
    contracts,
    entry_price,
    stop_price,
    target_price,
):
    return controller.execution_manager.validate_trade_plan(
        product_id=product_id,
        side=side,
        contracts=contracts,
        entry_price=entry_price,
        stop_price=stop_price,
        target_price=target_price,
    )


def check_rejected(result, expected_reason):
    assert result["success"] is False
    assert result["reason"] == expected_reason
    assert result.get("orders_sent") is not True


def main():
    print("=" * 60)
    print("EXECUTION MANAGER — NEGATIVE VALIDATION TESTS")
    print("=" * 60)

    controller = DemoController()

    product_response = controller.executor.get_product("BTCUSD")
    product = product_response["result"]
    product_id = product["id"]

    # ==================================================
    # TEST 1 — LONG STOP ABOVE ENTRY
    # ==================================================
    print("\nTEST 1 — INVALID LONG STOP")

    result = validate(
        controller,
        product_id,
        "long",
        3,
        83900.0,
        84400.0,
        85400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_PROTECTIVE_PRICES",
    )

    print("TEST 1 PASSED")

    # ==================================================
    # TEST 2 — LONG TARGET BELOW ENTRY
    # ==================================================
    print("\nTEST 2 — INVALID LONG TARGET")

    result = validate(
        controller,
        product_id,
        "long",
        3,
        83900.0,
        83400.0,
        82400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_PROTECTIVE_PRICES",
    )

    print("TEST 2 PASSED")

    # ==================================================
    # TEST 3 — SHORT STOP BELOW ENTRY
    # ==================================================
    print("\nTEST 3 — INVALID SHORT STOP")

    result = validate(
        controller,
        product_id,
        "short",
        3,
        83900.0,
        83400.0,
        82400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_PROTECTIVE_PRICES",
    )

    print("TEST 3 PASSED")

    # ==================================================
    # TEST 4 — SHORT TARGET ABOVE ENTRY
    # ==================================================
    print("\nTEST 4 — INVALID SHORT TARGET")

    result = validate(
        controller,
        product_id,
        "short",
        3,
        83900.0,
        84400.0,
        85400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_PROTECTIVE_PRICES",
    )

    print("TEST 4 PASSED")

    # ==================================================
    # TEST 5 — ZERO CONTRACTS
    # ==================================================
    print("\nTEST 5 — ZERO CONTRACTS")

    result = validate(
        controller,
        product_id,
        "long",
        0,
        83900.0,
        83400.0,
        85400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_CONTRACTS",
    )

    print("TEST 5 PASSED")

    # ==================================================
    # TEST 6 — INVALID PRODUCT ID
    # ==================================================
    print("\nTEST 6 — INVALID PRODUCT ID")

    result = validate(
        controller,
        0,
        "long",
        3,
        83900.0,
        83400.0,
        85400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_PRODUCT_ID",
    )

    print("TEST 6 PASSED")

    # ==================================================
    # TEST 7 — INVALID SIDE
    # ==================================================
    print("\nTEST 7 — INVALID SIDE")

    result = validate(
        controller,
        product_id,
        "BUY",
        3,
        83900.0,
        83400.0,
        85400.0,
    )

    print("Validation:", result)

    check_rejected(
        result,
        "INVALID_SIDE",
    )

    print("TEST 7 PASSED")

    # ==================================================
    # FINAL
    # ==================================================
    print("\n" + "=" * 60)
    print("ALL NEGATIVE VALIDATION TESTS PASSED")
    print("INVALID TRADE PLANS WERE REJECTED")
    print("NO ORDERS WERE SENT")
    print("=" * 60)


if __name__ == "__main__":
    main()
