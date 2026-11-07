from trading_bot.execution.reconciliation import Reconciliation


class FakeExecutor:
    def __init__(self, position, orders):
        self.position = position
        self.orders = orders

    def get_position(self, product_id):
        return {
            "success": True,
            "result": self.position,
        }

    def get_open_orders(self, product_id):
        return {
            "success": True,
            "result": self.orders,
        }


def test_flat_clean():
    executor = FakeExecutor(
        position={
            "size": 0,
            "entry_price": None,
        },
        orders=[],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "FLAT_CLEAN"

    print("PASS: FLAT_CLEAN")


def test_flat_with_orphan_orders():
    executor = FakeExecutor(
        position={
            "size": 0,
            "entry_price": None,
        },
        orders=[
            {
                "id": 12345,
                "state": "pending",
            }
        ],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "FLAT_WITH_ORPHAN_ORDERS"

    print("PASS: FLAT_WITH_ORPHAN_ORDERS")


def test_position_unprotected():
    executor = FakeExecutor(
        position={
            "size": 1,
            "entry_price": 83534,
        },
        orders=[],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "POSITION_UNPROTECTED"

    print("PASS: POSITION_UNPROTECTED")


def test_position_protected():
    executor = FakeExecutor(
        position={
            "size": 1,
            "entry_price": 83534,
        },
        orders=[
            {
                "id": 1001,
                "state": "pending",
                "side": "sell",
                "size": 1,
                "reduce_only": True,
                "bracket_order": True,
                "stop_order_type": "stop_loss_order",
                "stop_trigger_method": "mark_price",
                "stop_price": 83400,
            },
            {
                "id": 1002,
                "state": "pending",
                "side": "sell",
                "size": 1,
                "reduce_only": True,
                "bracket_order": True,
                "stop_order_type": "take_profit_order",
                "stop_trigger_method": "mark_price",
                "stop_price": 85400,
            },
        ],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "POSITION_PROTECTED"

    print("PASS: POSITION_PROTECTED")


def test_short_position_protected():
    executor = FakeExecutor(
        position={
            "size": -1,
            "entry_price": 83534,
        },
        orders=[
            {
                "id": 2001,
                "state": "pending",
                "side": "buy",
                "size": 1,
                "reduce_only": True,
                "bracket_order": True,
                "stop_order_type": "stop_loss_order",
                "stop_trigger_method": "mark_price",
                "stop_price": 84000,
            },
            {
                "id": 2002,
                "state": "pending",
                "side": "buy",
                "size": 1,
                "reduce_only": True,
                "bracket_order": True,
                "stop_order_type": "take_profit_order",
                "stop_trigger_method": "mark_price",
                "stop_price": 81000,
            },
        ],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "POSITION_PROTECTED"

    print("PASS: SHORT_POSITION_PROTECTED")


def test_position_partially_protected():
    executor = FakeExecutor(
        position={
            "size": 1,
            "entry_price": 83534,
        },
        orders=[
            {
                "id": 3001,
                "state": "pending",
                "side": "sell",
                "size": 1,
                "reduce_only": True,
                "bracket_order": True,
                "stop_order_type": "stop_loss_order",
                "stop_trigger_method": "mark_price",
                "stop_price": 83400,
            }
        ],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "POSITION_PARTIALLY_PROTECTED"

    print("PASS: POSITION_PARTIALLY_PROTECTED")


def test_unclassified():
    executor = FakeExecutor(
        position={
            "size": 1,
            "entry_price": 83534,
        },
        orders=[
            {
                "id": 12345,
                "state": "pending",
            }
        ],
    )

    reconciliation = Reconciliation(executor)

    result = reconciliation.check(84)

    assert result["state"] == "UNCLASSIFIED"

    print("PASS: UNCLASSIFIED")


def main():
    print("\n=== RECONCILIATION UNIT TESTS ===\n")

    test_flat_clean()
    test_flat_with_orphan_orders()
    test_position_unprotected()
    test_position_protected()
    test_short_position_protected()
    test_position_partially_protected()
    test_unclassified()

    print("\nALL TESTS PASSED")


if __name__ == "__main__":
    main()