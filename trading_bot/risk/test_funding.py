from trading_bot.risk.funding import (
    calculate_funding_payment
)


CONTRACT_VALUE_BTC = 0.001


def main():

    contracts = 10
    mark_price = 76702.31187731
    funding_rate = -0.00643888

    long_payment = calculate_funding_payment(
        contracts=contracts,
        contract_value_btc=CONTRACT_VALUE_BTC,
        mark_price=mark_price,
        funding_rate=funding_rate,
        position=1
    )

    short_payment = calculate_funding_payment(
        contracts=contracts,
        contract_value_btc=CONTRACT_VALUE_BTC,
        mark_price=mark_price,
        funding_rate=funding_rate,
        position=-1
    )

    print("\n=== FUNDING UNIT TEST ===")

    print(
        f"LONG cash flow:  "
        f"${long_payment:.4f}"
    )

    print(
        f"SHORT cash flow: "
        f"${short_payment:.4f}"
    )

    assert long_payment > 0
    assert short_payment < 0

    print("\nPASS")


if __name__ == "__main__":
    main()