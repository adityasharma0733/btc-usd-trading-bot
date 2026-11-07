from trading_bot.config.strategy_config import ATR_MULTIPLIER


def calculate_stop_distance(atr):
    """
    Calculate stop distance from ATR.

    Uses the same ATR multiplier configured
    for the trading strategy.
    """

    if atr <= 0:
        raise ValueError(
            "ATR must be greater than zero"
        )

    stop_distance = (
        atr * ATR_MULTIPLIER
    )

    if stop_distance <= 0:
        raise ValueError(
            "Stop distance must be greater than zero"
        )

    return stop_distance


def calculate_stop_price(
    entry_price,
    atr,
    side,
):
    """
    Calculate the stop-loss price.

    LONG:
        stop below entry

    SHORT:
        stop above entry
    """

    if entry_price <= 0:
        raise ValueError(
            "Entry price must be greater than zero"
        )

    stop_distance = calculate_stop_distance(atr)

    if side == "long":

        stop_price = (
            entry_price - stop_distance
        )

    elif side == "short":

        stop_price = (
            entry_price + stop_distance
        )

    else:
        raise ValueError(
            "Side must be 'long' or 'short'"
        )

    if stop_price <= 0:
        raise ValueError(
            "Calculated stop price must be greater than zero"
        )

    return stop_price