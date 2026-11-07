from trading_bot.config.strategy_config import REWARD_RISK

from trading_bot.risk.stop_calculator import (
    calculate_stop_distance,
    calculate_stop_price,
)

from trading_bot.risk.position_sizing import (
    calculate_position_size,
)

from trading_bot.risk.price_rounding import (
    round_price,
)


def calculate_target_price(
    entry_price,
    stop_distance,
    side,
):
    """
    Calculate take-profit price using the configured
    reward-to-risk ratio.
    """

    if entry_price <= 0:
        raise ValueError(
            "Entry price must be greater than zero"
        )

    if stop_distance <= 0:
        raise ValueError(
            "Stop distance must be greater than zero"
        )

    if REWARD_RISK <= 0:
        raise ValueError(
            "Reward-to-risk ratio must be greater than zero"
        )

    target_distance = (
        stop_distance * REWARD_RISK
    )

    if side == "long":

        target_price = (
            entry_price + target_distance
        )

    elif side == "short":

        target_price = (
            entry_price - target_distance
        )

    else:
        raise ValueError(
            "Side must be 'long' or 'short'"
        )

    if target_price <= 0:
        raise ValueError(
            "Calculated target price must be greater than zero"
        )

    return target_price


def calculate_trade_risk(
    equity,
    entry_price,
    atr,
    side,
    product,
):
    """
    Calculate the complete exchange-aware risk setup.

    Returns:

    - entry price
    - rounded stop price
    - rounded target price
    - stop distance
    - reward/risk ratio
    - position size
    - risk amount
    """

    if side not in ("long", "short"):
        raise ValueError(
            "Side must be 'long' or 'short'"
        )

    # --------------------------------------------------------
    # EXCHANGE TICK SIZE
    # --------------------------------------------------------

    if "tick_size" not in product:
        raise ValueError(
            "tick_size is missing from product"
        )

    tick_size = float(
        product["tick_size"]
    )

    if tick_size <= 0:
        raise ValueError(
            "Tick size must be greater than zero"
        )

    # --------------------------------------------------------
    # STOP CALCULATION
    # --------------------------------------------------------

    stop_distance = calculate_stop_distance(
        atr
    )

    raw_stop_price = calculate_stop_price(
        entry_price=entry_price,
        atr=atr,
        side=side,
    )

    # --------------------------------------------------------
    # TARGET CALCULATION
    # --------------------------------------------------------

    raw_target_price = calculate_target_price(
        entry_price=entry_price,
        stop_distance=stop_distance,
        side=side,
    )

    # --------------------------------------------------------
    # PRICE ROUNDING
    # --------------------------------------------------------

    if side == "long":

        stop_price = round_price(
            raw_stop_price,
            tick_size,
            "down",
        )

        target_price = round_price(
            raw_target_price,
            tick_size,
            "up",
        )

    else:

        stop_price = round_price(
            raw_stop_price,
            tick_size,
            "up",
        )

        target_price = round_price(
            raw_target_price,
            tick_size,
            "down",
        )

    # --------------------------------------------------------
    # POSITION SIZING
    # --------------------------------------------------------

    sizing = calculate_position_size(
        equity=equity,
        stop_distance=stop_distance,
        entry_price=entry_price,
        product=product,
    )

    # --------------------------------------------------------
    # RETURN COMPLETE TRADE RISK
    # --------------------------------------------------------

    return {
        "side": side,
        "entry_price": entry_price,
        "stop_price": stop_price,
        "target_price": target_price,
        "stop_distance": stop_distance,
        "reward_risk": REWARD_RISK,
        "tick_size": tick_size,
        "contracts": sizing["contracts"],
        "risk_amount": sizing.get(
            "risk_amount"
        ),
        "risk_per_contract": sizing.get(
            "risk_per_contract"
        ),
        "sizing": sizing,
    }