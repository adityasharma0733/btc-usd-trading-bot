class OrderValidator:

    def __init__(self, executor):
        self.executor = executor

    def validate(
        self,
        product,
        product_id,
        size,
        side,
        reduce_only=False,
    ):
        # ----------------------------------------------------
        # PRODUCT ID
        # ----------------------------------------------------

        if product_id <= 0:
            raise ValueError(
                "Product ID must be greater than zero"
            )

        # ----------------------------------------------------
        # ORDER SIZE
        # ----------------------------------------------------

        if size <= 0:
            raise ValueError(
                "Order size must be greater than zero"
            )

        # ----------------------------------------------------
        # SIDE
        # ----------------------------------------------------

        if side not in ("buy", "sell"):
            raise ValueError(
                "Side must be 'buy' or 'sell'"
            )

        # ----------------------------------------------------
        # PRODUCT STATUS
        # ----------------------------------------------------

        trading_status = product.get(
            "trading_status"
        )

        if trading_status != "operational":
            raise ValueError(
                "Product is not operational"
            )

        # ----------------------------------------------------
        # PRODUCT ID MATCH
        # ----------------------------------------------------

        actual_product_id = product.get("id")

        if actual_product_id != product_id:
            raise ValueError(
                "Product ID does not match product data"
            )

        # ----------------------------------------------------
        # POSITION SIZE LIMIT
        # ----------------------------------------------------

        position_size_limit = int(
            product["position_size_limit"]
        )

        if size > position_size_limit:
            raise ValueError(
                "Order size exceeds exchange position limit"
            )

        # ----------------------------------------------------
        # REDUCE-ONLY VALIDATION
        # ----------------------------------------------------

        if reduce_only:

            position_response = (
                self.executor.get_position(
                    product_id
                )
            )

            position = position_response.get(
                "result"
            )

            if not isinstance(position, dict):
                raise ValueError(
                    "Invalid position response"
                )

            current_size = int(
                position.get("size", 0)
            )

            if current_size == 0:
                raise ValueError(
                    "Cannot place reduce-only order "
                    "when position is flat"
                )

        return True
