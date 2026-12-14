class Reconciliation:
    def __init__(self, executor):
        self.executor = executor

    @staticmethod
    def is_safe_state(state):
        """
        Return True only when the exchange state is safe
        for normal bot operation.
        """

        return state in (
            "FLAT_CLEAN",
            "POSITION_PROTECTED",
        )

    def _is_protective_order(
        self,
        order,
        position_size,
        position_state,
        entry_price,
    ):
        if not isinstance(order, dict):
            return False

        if order.get("state") != "pending":
            return False

        expected_side = (
            "sell"
            if position_state == "LONG"
            else "buy"
        )

        if order.get("side") != expected_side:
            return False

        try:
            order_size = int(order.get("size", 0))
        except (TypeError, ValueError):
            return False

        if order_size != abs(position_size):
            return False

        if order.get("reduce_only") is not True:
            return False

        if order.get("bracket_order") is not True:
            return False

        if order.get("stop_trigger_method") != "mark_price":
            return False

        order_type = order.get("stop_order_type")

        if order_type not in (
            "stop_loss_order",
            "take_profit_order",
        ):
            return False

        stop_price = order.get("stop_price")

        if stop_price is None:
            return False

        try:
            stop_price = float(stop_price)
            entry_price = float(entry_price)
        except (TypeError, ValueError):
            return False

        if position_state == "LONG":
            if order_type == "stop_loss_order":
                return stop_price < entry_price

            return stop_price > entry_price

        else:
            if order_type == "stop_loss_order":
                return stop_price > entry_price

            return stop_price < entry_price

    def check(self, product_id):
        """
        Read the exchange state and classify it.
        This method is read-only.
        """

        position_response = self.executor.get_position(product_id)

        if (
            not isinstance(position_response, dict)
            or position_response.get("success") is False
            or not isinstance(position_response.get("result"), dict)
        ):
            return {
                "state": "EXCHANGE_API_ERROR",
                "position": None,
                "open_orders": None,
            }

        position = position_response["result"]

        try:
            size = int(position.get("size", 0))
        except (TypeError, ValueError, OverflowError):
            return {
                "state": "EXCHANGE_API_ERROR",
                "position": None,
                "open_orders": None,
            }

        entry_price = position.get("entry_price")

        orders_response = self.executor.get_open_orders(product_id)

        if (
            not isinstance(orders_response, dict)
            or orders_response.get("success") is False
            or not isinstance(orders_response.get("result"), list)
        ):
            return {
                "state": "EXCHANGE_API_ERROR",
                "position": {"size": size, "entry_price": entry_price},
                "open_orders": None,
            }

        orders = orders_response["result"]

        if size == 0 and len(orders) == 0:
            state = "FLAT_CLEAN"

        elif size == 0 and len(orders) > 0:
            state = "FLAT_WITH_ORPHAN_ORDERS"

        elif size != 0 and len(orders) == 0:
            state = "POSITION_UNPROTECTED"

        else:
            position_state = "LONG" if size > 0 else "SHORT"

            valid_protective_orders = [
                order
                for order in orders
                if self._is_protective_order(
                    order=order,
                    position_size=size,
                    position_state=position_state,
                    entry_price=entry_price,
                )
            ]

            stop_orders = [
                order for order in valid_protective_orders
                if order.get("stop_order_type") == "stop_loss_order"
            ]

            target_orders = [
                order for order in valid_protective_orders
                if order.get("stop_order_type") == "take_profit_order"
            ]

            if (
                len(orders) == 2
                and len(stop_orders) == 1
                and len(target_orders) == 1
            ):
                state = "POSITION_PROTECTED"

            elif (
                len(orders) == 1
                and (len(stop_orders) == 1 or len(target_orders) == 1)
            ):
                state = "POSITION_PARTIALLY_PROTECTED"

            else:
                state = "UNCLASSIFIED"

        return {
            "state": state,
            "position": {
                "size": size,
                "entry_price": entry_price,
            },
            "open_orders": orders,
        }
