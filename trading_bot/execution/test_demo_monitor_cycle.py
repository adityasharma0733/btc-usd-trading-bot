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

    print("\n=== DEMO MONITOR CYCLE TEST ===")

    result = monitor.cycle(
        PRODUCT_ID
    )

    print("\nSTATE")
    print("-----")
    print(result["state"])

    print("\nACTION")
    print("------")
    print(result["action"])

    print("\nPOSITION")
    print("--------")
    print(
        "Size:",
        result["reconciliation"]["position"]["size"]
    )
    print(
        "Entry price:",
        result["reconciliation"]["position"]["entry_price"]
    )

    print("\nOPEN ORDERS")
    print("-----------")
    print(
        "Count:",
        len(result["reconciliation"]["open_orders"])
    )

    print("\n=== DEMO MONITOR CYCLE COMPLETE ===")


if __name__ == "__main__":
    main()