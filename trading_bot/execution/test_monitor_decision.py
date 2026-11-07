from trading_bot.execution.monitor import PositionMonitor


class FakeReconciliation:
    def __init__(self, state):
        self.state = state

    def check(self, product_id):
        return {
            "state": self.state,
            "position": {},
            "open_orders": [],
        }


def test_flat_clean():

    reconciliation = FakeReconciliation(
        "FLAT_CLEAN"
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.decide("FLAT_CLEAN")

    assert result == "WAIT_FOR_SIGNAL"

    print("PASS: FLAT_CLEAN → WAIT_FOR_SIGNAL")


def test_position_protected():

    reconciliation = FakeReconciliation(
        "POSITION_PROTECTED"
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.decide(
        "POSITION_PROTECTED"
    )

    assert result == "CONTINUE_MONITORING"

    print(
        "PASS: POSITION_PROTECTED → "
        "CONTINUE_MONITORING"
    )


def test_position_unprotected():

    reconciliation = FakeReconciliation(
        "POSITION_UNPROTECTED"
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.decide(
        "POSITION_UNPROTECTED"
    )

    assert result == "STOP_NORMAL_OPERATION"

    print(
        "PASS: POSITION_UNPROTECTED → "
        "STOP_NORMAL_OPERATION"
    )


def test_partially_protected():

    reconciliation = FakeReconciliation(
        "POSITION_PARTIALLY_PROTECTED"
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.decide(
        "POSITION_PARTIALLY_PROTECTED"
    )

    assert result == "STOP_NORMAL_OPERATION"

    print(
        "PASS: POSITION_PARTIALLY_PROTECTED → "
        "STOP_NORMAL_OPERATION"
    )


def test_orphan_orders():

    reconciliation = FakeReconciliation(
        "FLAT_WITH_ORPHAN_ORDERS"
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.decide(
        "FLAT_WITH_ORPHAN_ORDERS"
    )

    assert result == "STOP_NORMAL_OPERATION"

    print(
        "PASS: FLAT_WITH_ORPHAN_ORDERS → "
        "STOP_NORMAL_OPERATION"
    )


def test_unclassified():

    reconciliation = FakeReconciliation(
        "UNCLASSIFIED"
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.decide(
        "UNCLASSIFIED"
    )

    assert result == "STOP_NORMAL_OPERATION"

    print(
        "PASS: UNCLASSIFIED → "
        "STOP_NORMAL_OPERATION"
    )


def main():

    print("\n=== MONITOR DECISION TESTS ===\n")

    test_flat_clean()
    test_position_protected()
    test_position_unprotected()
    test_partially_protected()
    test_orphan_orders()
    test_unclassified()

    print("\nALL MONITOR DECISION TESTS PASSED")


if __name__ == "__main__":
    main()