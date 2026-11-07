import math

from trading_bot.config.strategy_config import (
    RISK_PER_TRADE,
    MAX_LEVERAGE,
    CONTRACT_VALUE_BTC,
)


def calculate_position_size(
    equity,
    stop_distance,
    entry_price,
    product,
):
    """
    Calculate the number of contracts allowed by:

    1. Risk-per-trade limit
    2. Strategy maximum leverage
    3. Exchange position-size limit
    4. Exchange position-notional limit

    Returns zero contracts when trading is not operational
    or when the calculated size is not safe to trade.
    """

    # --------------------------------------------------------
    # BASIC INPUT VALIDATION
    # --------------------------------------------------------

    if equity <= 0:
        raise ValueError("Equity must be greater than zero")

    if stop_distance <= 0:
        raise ValueError("Stop distance must be greater than zero")

    if entry_price <= 0:
        raise ValueError("Entry price must be greater than zero")

    if not isinstance(product, dict):
        raise ValueError("Product data must be a dictionary")

    # --------------------------------------------------------
    # TRADING STATUS
    # --------------------------------------------------------

    trading_status = product.get("trading_status")

    if trading_status != "operational":
        return {
            "contracts": 0,
            "reason": "Trading is not operational",
        }

    # --------------------------------------------------------
    # REQUIRED EXCHANGE FIELDS
    # --------------------------------------------------------

    required_fields = (
        "contract_value",
        "position_size_limit",
        "position_notional_limit",
    )

    for field in required_fields:

        if field not in product:
            raise ValueError(
                f"Missing product field: {field}"
            )

    # --------------------------------------------------------
    # EXCHANGE PRODUCT INFORMATION
    # --------------------------------------------------------

    contract_value = float(
        product["contract_value"]
    )

    position_size_limit = int(
        product["position_size_limit"]
    )

    position_notional_limit = float(
        product["position_notional_limit"]
    )

    if contract_value <= 0:
        raise ValueError(
            "Contract value must be greater than zero"
        )

    if position_size_limit <= 0:
        raise ValueError(
            "Position size limit must be greater than zero"
        )

    if position_notional_limit <= 0:
        raise ValueError(
            "Position notional limit must be greater than zero"
        )

    # --------------------------------------------------------
    # 1. MAXIMUM MONEY WE ARE WILLING TO RISK
    # --------------------------------------------------------

    risk_amount = (
        equity * RISK_PER_TRADE
    )

    # --------------------------------------------------------
    # 2. RISK OF ONE CONTRACT
    # --------------------------------------------------------

    risk_per_contract = (
        stop_distance * contract_value
    )

    if risk_per_contract <= 0:
        raise ValueError(
            "Risk per contract must be greater than zero"
        )

    # --------------------------------------------------------
    # 3. CONTRACTS ALLOWED BY RISK
    # --------------------------------------------------------

    contracts_by_risk = (
        risk_amount / risk_per_contract
    )

    # --------------------------------------------------------
    # 4. MAXIMUM NOTIONAL ALLOWED BY OUR STRATEGY
    # --------------------------------------------------------

    max_notional = (
        equity * MAX_LEVERAGE
    )

    # --------------------------------------------------------
    # 5. NOTIONAL VALUE OF ONE CONTRACT
    # --------------------------------------------------------

    notional_per_contract = (
        entry_price * contract_value
    )

    if notional_per_contract <= 0:
        raise ValueError(
            "Notional per contract must be greater than zero"
        )

    # --------------------------------------------------------
    # 6. CONTRACTS ALLOWED BY OUR LEVERAGE LIMIT
    # --------------------------------------------------------

    contracts_by_leverage = (
        max_notional / notional_per_contract
    )

    # --------------------------------------------------------
    # 7. EXCHANGE POSITION SIZE LIMIT
    # --------------------------------------------------------

    contracts_by_position_limit = (
        position_size_limit
    )

    # --------------------------------------------------------
    # 8. EXCHANGE NOTIONAL LIMIT
    # --------------------------------------------------------

    contracts_by_notional_limit = (
        position_notional_limit
        / notional_per_contract
    )

    # --------------------------------------------------------
    # 9. FINAL CONTRACT COUNT
    # --------------------------------------------------------

    contracts = math.floor(
        min(
            contracts_by_risk,
            contracts_by_leverage,
            contracts_by_position_limit,
            contracts_by_notional_limit,
        )
    )

    # --------------------------------------------------------
    # 10. SAFETY CHECK
    # --------------------------------------------------------

    if contracts <= 0:
        return {
            "contracts": 0,
            "reason": "Calculated position size is zero",
            "risk_amount": risk_amount,
            "risk_per_contract": risk_per_contract,
        }

    # --------------------------------------------------------
    # RETURN FULL CALCULATION
    # --------------------------------------------------------

    return {
        "contracts": contracts,
        "risk_amount": risk_amount,
        "risk_per_contract": risk_per_contract,
        "contracts_by_risk": contracts_by_risk,
        "max_notional": max_notional,
        "notional_per_contract": notional_per_contract,
        "contracts_by_leverage": contracts_by_leverage,
        "contracts_by_position_limit": contracts_by_position_limit,
        "contracts_by_notional_limit": contracts_by_notional_limit,
    }