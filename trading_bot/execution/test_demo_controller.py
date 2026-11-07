from trading_bot.execution.demo_controller import DemoController


def main():

    controller = DemoController()

    # --------------------------------------------------
    # Test 1: NO TRADE
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=0,
        position_state={
            "state": "FLAT",
            "size": 0,
            "entry_price": None,
        },
    )

    assert result["action"] == "WAIT"
    assert result["reason"] == "NO_TRADE_SIGNAL"

    print("TEST 1 PASSED — signal 0 → WAIT")

    # --------------------------------------------------
    # Test 2: LONG signal while FLAT
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=1,
        position_state={
            "state": "FLAT",
            "size": 0,
            "entry_price": None,
        },
    )

    assert result["action"] == "PREPARE_LONG"
    assert result["reason"] == "LONG_SIGNAL_WHILE_FLAT"

    print("TEST 2 PASSED — signal +1 → PREPARE_LONG")

    # --------------------------------------------------
    # Test 3: SHORT signal while FLAT
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=-1,
        position_state={
            "state": "FLAT",
            "size": 0,
            "entry_price": None,
        },
    )

    assert result["action"] == "PREPARE_SHORT"
    assert result["reason"] == "SHORT_SIGNAL_WHILE_FLAT"

    print("TEST 3 PASSED — signal -1 → PREPARE_SHORT")

    # --------------------------------------------------
    # Test 4: LONG signal while already LONG
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=1,
        position_state={
            "state": "LONG",
            "size": 1,
            "entry_price": 83900.0,
        },
    )

    assert result["action"] == "HOLD"

    print("TEST 4 PASSED — LONG + LONG → HOLD")

    # --------------------------------------------------
    # Test 5: SHORT signal while already LONG
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=-1,
        position_state={
            "state": "LONG",
            "size": 1,
            "entry_price": 83900.0,
        },
    )

    assert result["action"] == "BLOCK"

    print("TEST 5 PASSED — SHORT + LONG → BLOCK")

    # --------------------------------------------------
    # Test 6: LONG signal while already SHORT
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=1,
        position_state={
            "state": "SHORT",
            "size": 1,
            "entry_price": 83900.0,
        },
    )

    assert result["action"] == "BLOCK"

    print("TEST 6 PASSED — LONG + SHORT → BLOCK")

    # --------------------------------------------------
    # Test 7: SHORT signal while already SHORT
    # --------------------------------------------------

    result = controller.decision_engine.decide(
        signal=-1,
        position_state={
            "state": "SHORT",
            "size": 1,
            "entry_price": 83900.0,
        },
    )

    assert result["action"] == "HOLD"

    print("TEST 7 PASSED — SHORT + SHORT → HOLD")

    print()
    print("=" * 60)
    print("ALL DEMO CONTROLLER DECISION TESTS PASSED")
    print("NO API ORDERS WERE SENT")
    print("=" * 60)


if __name__ == "__main__":
    main()