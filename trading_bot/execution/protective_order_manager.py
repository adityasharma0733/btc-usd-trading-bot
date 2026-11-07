class ProtectiveOrderManager:

    def validate_prices(
        self,
        side,
        entry_price,
        stop_price,
        target_price,
    ):
        """
        Validate the relationship between entry,
        stop loss, and take profit.

        This function does NOT place an order.
        """

        if side not in ("long", "short"):
            raise ValueError(
                "Side must be 'long' or 'short'"
            )

        if entry_price <= 0:
            raise ValueError(
                "Entry price must be greater than zero"
            )

        if stop_price <= 0:
            raise ValueError(
                "Stop price must be greater than zero"
            )

        if target_price <= 0:
            raise ValueError(
                "Target price must be greater than zero"
            )

        if side == "long":

            if stop_price >= entry_price:
                raise ValueError(
                    "LONG stop must be below entry"
                )

            if target_price <= entry_price:
                raise ValueError(
                    "LONG target must be above entry"
                )

        elif side == "short":

            if stop_price <= entry_price:
                raise ValueError(
                    "SHORT stop must be above entry"
                )

            if target_price >= entry_price:
                raise ValueError(
                    "SHORT target must be below entry"
                )

        return True