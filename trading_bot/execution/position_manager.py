from trading_bot.execution.delta_executer import DeltaExecutor


class PositionManager:

    def __init__(self, executor):
        self.executor = executor

    def get_position_state(self, product_id):
        """
        Read the actual exchange position and return
        a normalized bot state.

        Returns:
            {
                "state": "FLAT" / "LONG" / "SHORT",
                "size": int,
                "entry_price": float or None,
            }
        """

        response = self.executor.get_position(
            product_id
        )

        if not isinstance(response, dict):
            raise ValueError(
                "Invalid position response"
            )

        position = response.get("result")

        if not isinstance(position, dict):
            raise ValueError(
                "Invalid position data"
            )

        size = int(
            position.get("size", 0)
        )

        entry_price = position.get(
            "entry_price"
        )

        if size == 0:
            return {
                "state": "FLAT",
                "size": 0,
                "entry_price": None,
            }

        if size > 0:
            state = "LONG"

        else:
            state = "SHORT"

        if entry_price is not None:
            entry_price = float(
                entry_price
            )

        return {
            "state": state,
            "size": abs(size),
            "entry_price": entry_price,
        }