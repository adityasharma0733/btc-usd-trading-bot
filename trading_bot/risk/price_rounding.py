from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR


def round_price(price, tick_size, direction):
    """
    Round a price to the exchange tick size.

    direction:
        "down" → round toward lower price
        "up"   → round toward higher price
    """

    if price <= 0:
        raise ValueError(
            "Price must be greater than zero"
        )

    if tick_size <= 0:
        raise ValueError(
            "Tick size must be greater than zero"
        )

    price_decimal = Decimal(str(price))
    tick_decimal = Decimal(str(tick_size))

    if direction == "down":

        rounded_price = (
            (price_decimal / tick_decimal)
            .to_integral_value(rounding=ROUND_FLOOR)
            * tick_decimal
        )

    elif direction == "up":

        rounded_price = (
            (price_decimal / tick_decimal)
            .to_integral_value(rounding=ROUND_CEILING)
            * tick_decimal
        )

    else:
        raise ValueError(
            "Direction must be 'down' or 'up'"
        )

    return float(rounded_price)