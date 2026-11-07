from trading_bot.execution.reconciliation import Reconciliation


class PositionMonitor:
    def __init__(self, reconciliation):
        self.reconciliation = reconciliation

    @staticmethod
    def decide(state):
        """
        Decide what the monitor should do
        based on the reconciled exchange state.
        """

        if state == "FLAT_CLEAN":
            return "WAIT_FOR_SIGNAL"

        if state == "POSITION_PROTECTED":
            return "CONTINUE_MONITORING"

        return "STOP_NORMAL_OPERATION"

    def cycle(self, product_id):
        """
        Perform one monitoring cycle.

        This method is read-only.
        It checks the exchange state and decides
        what normal monitoring should do.
        """

        reconciliation = self.check(
            product_id
        )

        action = self.decide(
            reconciliation["state"]
        )

        return {
            "state": reconciliation["state"],
            "action": action,
            "reconciliation": reconciliation,
        }



    def check(self, product_id):
        """
        Read the current exchange state through reconciliation.

        This method is read-only.
        It does not create, modify, or cancel orders.
        """

        result = self.reconciliation.check(
            product_id
        )

        return result