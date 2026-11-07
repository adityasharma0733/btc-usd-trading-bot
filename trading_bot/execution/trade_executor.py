from trading_bot.execution.order_validator import OrderValidator


class TradeExecutor:

    def __init__(self, executor):
        self.executor = executor
        self.validator = OrderValidator(executor)

    def execute(
        self,
        product,
        product_id,
        size,
        side,
        reduce_only=False,
        client_order_id=None,
    ):
        # Validate the order before sending anything.
        self.validator.validate(
            product=product,
            product_id=product_id,
            size=size,
            side=side,
            reduce_only=reduce_only,
        )

        # Only reach this point if validation passed.
        response = self.executor.place_order(
            product_id=product_id,
            size=size,
            side=side,
            order_type="market_order",
            reduce_only=reduce_only,
            client_order_id=client_order_id,
        )

        # Verify that Delta reported success.
        if not isinstance(response, dict):
            raise ValueError(
                "Invalid order response"
            )

        if response.get("success") is not True:
            raise ValueError(
                "Exchange rejected the order"
            )

        return response
