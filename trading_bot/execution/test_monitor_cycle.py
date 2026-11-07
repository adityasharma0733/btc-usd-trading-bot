from trading_bot.execution.monitor import PositionMonitor


class FakeReconciliation:
    def __init__(self, result):
        self.result = result

    def check(self, product_id):
        return self.result


def test_protected_position_cycle():

    fake_result = {
        "state": "POSITION_PROTECTED",
        "position": {
            "size": 1,
            "entry_price": 83534,
        },
        "open_orders": [
            {
                "id": 1001,
                "stop_order_type": "stop_loss_order",
            },
            {
                "id": 1002,
                "stop_order_type": "take_profit_order",
            },
        ],
    }

    reconciliation = FakeReconciliation(
        fake_result
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.cycle(84)

    assert result["state"] == "POSITION_PROTECTED"

    assert (
        result["action"]
        == "CONTINUE_MONITORING"
    )

    assert (
        result["reconciliation"]
        == fake_result
    )

    print(
        "PASS: protected position cycle"
    )


def test_flat_clean_cycle():

    fake_result = {
        "state": "FLAT_CLEAN",
        "position": {
            "size": 0,
            "entry_price": None,
        },
        "open_orders": [],
    }

    reconciliation = FakeReconciliation(
        fake_result
    )

    monitor = PositionMonitor(
        reconciliation
    )

    result = monitor.cycle(84)

    assert result["state"] == "FLAT_CLEAN"

    assert (
        result["action"]
        == "WAIT_FOR_SIGNAL"
    )

    print(
        "PASS: flat clean cycle"
    )


def main():

    print("\n=== MONITOR CYCLE TESTS ===\n")

    test_protected_position_cycle()
    test_flat_clean_cycle()

    print("\nALL MONITOR CYCLE TESTS PASSED")


if __name__ == "__main__":
    main()