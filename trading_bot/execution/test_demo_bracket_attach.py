
from trading_bot.execution.delta_executer import (
    DeltaExecutor,
)

from trading_bot.execution.protective_order_manager import (
    ProtectiveOrderManager,
)


PRODUCT_ID = 84

ENTRY_PRICE = 83900.0
STOP_PRICE = 83400.0
TARGET_PRICE = 85400.0


def main():

    executor = DeltaExecutor()

    validator = ProtectiveOrderManager()

    print("=" * 60)
    print("DEMO BRACKET TEST — STEP 2")
    print("=" * 60)

    # --------------------------------------------------
    # 1. Verify current position
    # --------------------------------------------------

    position_response = executor.get_position(
        PRODUCT_ID
    )

    position = position_response.get(
        "result"
    )

    print("\nRaw position:")
    print(position)

    if not isinstance(position, dict):
        raise RuntimeError(
            "Invalid position response."
        )

    size = int(position.get("size", 0))

    if size != 1:
        raise RuntimeError(
            "Expected exactly 1 LONG contract. "
            f"Current position size: {size}"
        )

    raw_entry_price = position.get("entry_price")

    if raw_entry_price is None:
        raise RuntimeError(
            "Position is LONG but entry price is missing."
        )

    entry_price = float(raw_entry_price)

    if entry_price <= 0:
        raise RuntimeError(
            "Invalid entry price."
        )

    # --------------------------------------------------
    # 2. Validate our protective prices
    # --------------------------------------------------

    validator.validate_prices(
        side="long",
        entry_price=ENTRY_PRICE,
        stop_price=STOP_PRICE,
        target_price=TARGET_PRICE,
    )

    print("\nProtective prices:")
    print(f"Entry:  {ENTRY_PRICE}")
    print(f"Stop:   {STOP_PRICE}")
    print(f"Target: {TARGET_PRICE}")

    print(
        "\nProtective prices: VALID"
    )

    # --------------------------------------------------
    # 3. Attach bracket
    # --------------------------------------------------

    print(
        "\nAttaching exchange-native bracket..."
    )

    response = executor.place_bracket_order(
        product_id=PRODUCT_ID,
        stop_loss_price=STOP_PRICE,
        take_profit_price=TARGET_PRICE,
        stop_trigger_method="mark_price",
    )

    print("\nBracket response:")
    print(response)

    if response.get("success") is not True:
        raise RuntimeError(
            "Delta rejected the bracket."
        )

    print("\nBRACKET ATTACHMENT PASSED")

    print(
        "Stop loss:   83400"
    )

    print(
        "Take profit: 85400"
    )

    print(
        "Trigger:     mark_price"
    )

    print(
        "\nSTOPPING HERE."
    )

    print(
        "NO AUTOMATIC BOT LOOP."
    )

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()