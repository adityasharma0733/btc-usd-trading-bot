from trading_bot.execution.delta_executer import DeltaExecutor
from trading_bot.execution.reconciliation import Reconciliation
from trading_bot.execution.monitor import PositionMonitor


PRODUCT_ID = 84


def main():
    executor = DeltaExecutor()

    reconciliation = Reconciliation(
        executor
    )

    monitor = PositionMonitor(
        reconciliation
    )

    print("\n=== DEMO POSITION MONITOR TEST ===")

    result = monitor.check(
        PRODUCT_ID
    )

    print("\nSTATE")
    print("-----")
    print(result["state"])

    print("\nPOSITION")
    print("--------")
    print(
        "Size:",
        result["position"]["size"]
    )
    print(
        "Entry price:",
        result["position"]["entry_price"]
    )

    print("\nOPEN ORDERS")
    print("-----------")
    print(
        "Count:",
        len(result["open_orders"])
    )

    assert result["state"] == "FLAT_CLEAN"

    assert (
        result["position"]["size"]
        == 0
    )

    assert (
        len(result["open_orders"])
        == 0
    )

    print("\nPASS: Demo monitor sees FLAT_CLEAN")
    print("\n=== DEMO MONITOR TEST PASSED ===")


if __name__ == "__main__":
    main()