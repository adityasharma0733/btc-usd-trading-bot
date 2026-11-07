from trading_bot.execution.delta_executer import DeltaExecutor
from trading_bot.execution.reconciliation import Reconciliation


PRODUCT_ID = 84


def main():
    executor = DeltaExecutor()
    reconciliation = Reconciliation(executor)

    print("\n=== POSITION RECONCILIATION TEST ===")

    result = reconciliation.check(PRODUCT_ID)

    print("\nRECONCILIATION STATE")
    print("--------------------")
    print(result["state"])

    print("\nPOSITION")
    print("--------")
    print("Size:", result["position"]["size"])
    print(
        "Entry price:",
        result["position"]["entry_price"]
    )

    print("\nOPEN ORDERS")
    print("-----------")
    print(
        "Number of open orders:",
        len(result["open_orders"])
    )

    print("\n=== RECONCILIATION COMPLETE ===")


if __name__ == "__main__":
    main()