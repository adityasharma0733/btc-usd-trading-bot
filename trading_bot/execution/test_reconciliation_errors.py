from trading_bot.execution.reconciliation import Reconciliation


class FakeExecutor:
    def __init__(self, position_response, orders_response):
        self._position = position_response
        self._orders = orders_response

    def get_position(self, product_id):
        return self._position

    def get_open_orders(self, product_id):
        return self._orders


def _state(position_response, orders_response):
    reconciliation = Reconciliation(
        FakeExecutor(position_response, orders_response)
    )
    return reconciliation.check(84)["state"]


ERROR_BODY = {"success": False, "error": {"code": "internal_error"}}


def test_position_error_body_is_not_safe():
    state = _state(ERROR_BODY, {"result": []})
    assert not Reconciliation.is_safe_state(state)


def test_orders_error_body_is_not_safe():
    state = _state({"result": {"size": 0}}, ERROR_BODY)
    assert not Reconciliation.is_safe_state(state)
