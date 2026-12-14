"""
Margin utilities.

This module contains simple position-notional calculations.

Exact Delta Exchange liquidation and margin calculations
are intentionally NOT reproduced here.

For live positions, Delta provides exchange-calculated:
- margin
- liquidation_price
- bankruptcy_price
"""

def calculate_notional(
    contracts,
    contract_value_btc,
    mark_price
):
    """
    Calculate the USD notional value of a position.
    """

    return (
        contracts
        * contract_value_btc
        * mark_price
    )


def check_daily_loss_limit(
    realized_pnl_today: float,
    daily_loss_limit_usd: float
) -> bool:
    """
    Check if the realized losses for today have breached
    the daily loss limit.

    Returns True if trading should be BLOCKED (limit breached),
    False otherwise.
    """
    if daily_loss_limit_usd <= 0:
        return False

    # If realized_pnl_today is negative and its absolute value
    # exceeds the limit, block further trading.
    if realized_pnl_today <= -abs(daily_loss_limit_usd):
        return True

    return False


def check_position_exposure(
    notional_usd: float,
    equity: float,
    max_leverage: float = 3.0
) -> bool:
    """
    Check if a position's notional value exceeds maximum
    allowed leverage exposure based on equity.

    Returns True if exposure is within limits, False otherwise.
    """
    if equity <= 0:
        return False

    max_allowed_notional = equity * max_leverage
    if notional_usd > max_allowed_notional:
        return False

    return True