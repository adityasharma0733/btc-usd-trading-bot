class DecisionEngine:

    def decide(self, signal, position_state):
        """
        Decide what the bot should do.

        This function does NOT place orders.

        signal:
            1  = LONG
           -1  = SHORT
            0  = NO TRADE

        position_state:
            FLAT
            LONG
            SHORT
        """

        if signal not in (-1, 0, 1):
            raise ValueError(
                "Signal must be -1, 0, or 1"
            )

        state = position_state.get("state")

        if state not in (
            "FLAT",
            "LONG",
            "SHORT",
        ):
            raise ValueError(
                "Invalid position state"
            )

        # No strategy signal.
        if signal == 0:

            return {
                "action": "WAIT",
                "reason": "NO_TRADE_SIGNAL",
            }

        # Account is flat.
        if state == "FLAT":

            if signal == 1:
                return {
                    "action": "PREPARE_LONG",
                    "reason": "LONG_SIGNAL_WHILE_FLAT",
                }

            if signal == -1:
                return {
                    "action": "PREPARE_SHORT",
                    "reason": "SHORT_SIGNAL_WHILE_FLAT",
                }

        # Already long.
        if state == "LONG":

            if signal == 1:
                return {
                    "action": "HOLD",
                    "reason": "ALREADY_LONG",
                }

            if signal == -1:
                return {
                    "action": "BLOCK",
                    "reason": "SHORT_SIGNAL_WHILE_LONG",
                }

        # Already short.
        if state == "SHORT":

            if signal == -1:
                return {
                    "action": "HOLD",
                    "reason": "ALREADY_SHORT",
                }

            if signal == 1:
                return {
                    "action": "BLOCK",
                    "reason": "LONG_SIGNAL_WHILE_SHORT",
                }

        raise ValueError(
            "Unable to determine decision"
        )