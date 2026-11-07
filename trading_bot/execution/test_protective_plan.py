from trading_bot.execution.protective_order_manager import (
    ProtectiveOrderManager,
)

from trading_bot.risk.trade_risk import (
    calculate_trade_risk,
)


def main():

    manager = ProtectiveOrderManager()

    product = {
        "id": 84,
        "trading_status": "operational",
        "contract_value": 0.001,
        "position_size_limit": 5000,
        "position_notional_limit": 10000,
        "tick_size": 0.1,
    }

    equity = 199.82348505
    entry_price = 83800.0
    atr = 500.0

    print("=" * 60)
    print("PROTECTIVE TRADE PLAN TEST")
    print("=" * 60)

    for side in ("long", "short"):

        print(f"\nTesting: {side.upper()}")

        plan = calculate_trade_risk(
            equity=equity,
            entry_price=entry_price,
            atr=atr,
            side=side,
            product=product,
        )

        manager.validate_prices(
            side=side,
            entry_price=plan["entry_price"],
            stop_price=plan["stop_price"],
            target_price=plan["target_price"],
        )

        print(
            f"Entry:     {plan['entry_price']}"
        )

        print(
            f"Stop:      {plan['stop_price']}"
        )

        print(
            f"Target:    {plan['target_price']}"
        )

        print(
            f"Contracts: {plan['contracts']}"
        )

        print(
            f"Risk:      {plan['risk_amount']}"
        )

        print(
            "Protective prices: VALID"
        )

    print("\n" + "=" * 60)
    print("TEST PASSED")
    print("NO ORDER SENT")
    print("=" * 60)


if __name__ == "__main__":
    main()