"""
Funding calculation utilities.

This module calculates estimated funding cash flow
for a BTCUSD perpetual position.

The historical funding rate comes from Delta's
funding-rate dataset.

The mark price at the funding timestamp is used
as the position-notional proxy.

This does NOT attempt to reproduce Delta's internal
funding TWAP calculation.
"""


def calculate_funding_payment(
    contracts,
    contract_value_btc,
    mark_price,
    funding_rate,
    position
):
    """
    Calculate estimated funding cash flow.

    Parameters
    ----------
    contracts : float
        Number of contracts.

    contract_value_btc : float
        BTC value represented by one contract.

    mark_price : float
        Mark price at the funding timestamp.

    funding_rate : float
        Historical funding rate.

    position : int
        1  = LONG
        -1 = SHORT

    Returns
    -------
    float
        Funding cash flow from the trader's perspective.

        Positive = receive funding
        Negative = pay funding
    """

    notional = (
        contracts
        * contract_value_btc
        * mark_price
    )

    payment = (
        notional
        * funding_rate
    )

    # Positive funding:
    # LONG pays, SHORT receives.
    #
    # Negative funding:
    # LONG receives, SHORT pays.

    cash_flow = -position * payment

    return cash_flow
