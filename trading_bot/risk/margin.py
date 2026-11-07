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