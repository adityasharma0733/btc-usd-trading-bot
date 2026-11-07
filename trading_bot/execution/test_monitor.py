from trading_bot.execution.monitor import PositionMonitor


class FakeReconciliation:
    def __init__(self, result):
        self.result = result

    def check(self, product_id):
        return self.result


def test_monitor_returns_reconciliation_result():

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

    result = monitor.check(84)

    assert result == fake_result

    print(
        "PASS: monitor returned reconciliation result"
    )


def main():

    print("\n=== POSITION MONITOR TEST ===\n")

    test_monitor_returns_reconciliation_result()

    print("\nALL MONITOR TESTS PASSED")


if __name__ == "__main__":
    main()