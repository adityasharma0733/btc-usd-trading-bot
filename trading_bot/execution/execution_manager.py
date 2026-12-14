from trading_bot.execution.daily_tracker import DailyTracker
from trading_bot.risk.margin import (
    check_daily_loss_limit,
    check_position_exposure,
)
from trading_bot.execution.execution_state_machine import (
    ExecutionStateMachine,
)



class ExecutionManager:

    def __init__(
        self,
        executor,
        position_manager,
        protective_order_manager,
    ):
        self.executor = executor
        self.position_manager = position_manager
        self.protective_order_manager = (
            protective_order_manager
        )
        self.state_machine = (
            ExecutionStateMachine()
        )
        self.daily_tracker = DailyTracker()

    def validate_trade_plan(
        self,
        product_id,
        side,
        contracts,
        entry_price,
        stop_price,
        target_price,
    ):
        """
        Validate a trade plan without sending
        any order to the exchange.

        This method is safe for DRY_RUN usage.
        """

        if product_id <= 0:
            return {
                "success": False,
                "reason": "INVALID_PRODUCT_ID",
            }

        if contracts <= 0:
            return {
                "success": False,
                "reason": "INVALID_CONTRACTS",
            }

        if side not in (
            "long",
            "short",
        ):
            return {
                "success": False,
                "reason": "INVALID_SIDE",
            }

        try:
            self.protective_order_manager.validate_prices(
                side=side,
                entry_price=float(entry_price),
                stop_price=float(stop_price),
                target_price=float(target_price),
            )
        except Exception as exc:
            return {
                "success": False,
                "reason": "INVALID_PROTECTIVE_PRICES",
                "error": str(exc),
            }

        # CHECK DAILY LOSS LIMIT
        daily_pnl = self.daily_tracker.get_daily_realized_pnl()
        # Assume from config
        from trading_bot.config.strategy_config import DAILY_LOSS_LIMIT_USD
        if check_daily_loss_limit(daily_pnl, DAILY_LOSS_LIMIT_USD):
            return {
                "success": False,
                "reason": "DAILY_LOSS_LIMIT_BREACHED",
                "realized_pnl_today": daily_pnl,
            }

        return {
            "success": True,
            "reason": "TRADE_PLAN_VALID",
            "product_id": product_id,
            "side": side,
            "contracts": contracts,
            "entry_price": float(entry_price),
            "stop_price": float(stop_price),
            "target_price": float(target_price),
            "orders_sent": False,
        }
    def _emergency_close(
        self,
        product_id,
        side,
        contracts,
    ):
        """
        Attempt to flatten the position using
        a reduce-only market order.
        """

        close_side = (
            "sell"
            if side == "long"
            else "buy"
        )

        try:
            response = self.executor.place_order(
                product_id=product_id,
                size=contracts,
                side=close_side,
                order_type="market_order",
                reduce_only=True,
            )
        except Exception:
            return {
                "success": False,
                "reason": "EMERGENCY_CLOSE_FAILED",
            }

        result = response.get("result")

        if not isinstance(result, dict):
            return {
                "success": False,
                "reason": (
                    "INVALID_EMERGENCY_CLOSE_RESPONSE"
                ),
            }

        if result.get("state") != "closed":
            return {
                "success": False,
                "reason": "EMERGENCY_CLOSE_NOT_FILLED",
            }

        try:
            position = (
                self.position_manager
                .get_position_state(
                    product_id
                )
            )
        except Exception:
            return {
                "success": False,
                "reason": (
                    "EMERGENCY_CLOSE_POSITION_CHECK_FAILED"
                ),
            }

        if position["state"] != "FLAT":
            return {
                "success": False,
                "reason": (
                    "EMERGENCY_CLOSE_POSITION_NOT_FLAT"
                ),
                "position": position,
            }

        return {
            "success": True,
            "reason": "EMERGENCY_CLOSE_COMPLETE",
            "position": position,
        }

    def _get_order_result(
        self,
        order_id,
    ):
        """
        Read one exchange order.
        """

        response = self.executor.get_order(
            order_id
        )

        if not isinstance(response, dict):
            return None

        result = response.get("result")

        if not isinstance(result, dict):
            return None

        return result

    def _verify_protection_order(
        self,
        order,
        product_id,
        contracts,
        expected_side,
        expected_order_type,
        expected_stop_price,
    ):
        """
        Verify one exchange-native protective order.
        """

        if not isinstance(order, dict):
            return False

        if order.get("product_id") != product_id:
            return False

        if order.get("state") != "pending":
            return False

        if order.get("side") != expected_side:
            return False

        if order.get("size") != contracts:
            return False

        if order.get("reduce_only") is not True:
            return False

        if order.get("bracket_order") is not True:
            return False

        if (
            order.get("stop_order_type")
            != expected_order_type
        ):
            return False

        if (
            order.get("stop_trigger_method")
            != "mark_price"
        ):
            return False

        actual_stop_price = order.get(
            "stop_price"
        )

        if actual_stop_price is None:
            return False

        try:
            actual_stop_price = float(
                actual_stop_price
            )
        except (TypeError, ValueError):
            return False

        if abs(
            actual_stop_price
            - float(expected_stop_price)
        ) > 1e-9:
            return False

        return True

    def _verify_protection(
        self,
        product_id,
        side,
        contracts,
        stop_order_id,
        target_order_id,
        stop_price,
        target_price,
    ):
        """
        Re-query the exchange and verify both
        protective orders and the position.
        """

        if side == "long":
            expected_side = "sell"
        else:
            expected_side = "buy"

        stop_order = self._get_order_result(
            stop_order_id
        )

        target_order = self._get_order_result(
            target_order_id
        )

        stop_valid = (
            self._verify_protection_order(
                order=stop_order,
                product_id=product_id,
                contracts=contracts,
                expected_side=expected_side,
                expected_order_type=(
                    "stop_loss_order"
                ),
                expected_stop_price=stop_price,
            )
        )

        target_valid = (
            self._verify_protection_order(
                order=target_order,
                product_id=product_id,
                contracts=contracts,
                expected_side=expected_side,
                expected_order_type=(
                    "take_profit_order"
                ),
                expected_stop_price=target_price,
            )
        )

        if not stop_valid or not target_valid:
            return {
                "success": False,
                "reason": "PROTECTION_VERIFICATION_FAILED",
                "stop_order": stop_order,
                "target_order": target_order,
            }

        try:
            position = (
                self.position_manager
                .get_position_state(
                    product_id
                )
            )
        except Exception:
            return {
                "success": False,
                "reason": (
                    "POSITION_VERIFICATION_FAILED"
                ),
            }

        expected_state = (
            "LONG"
            if side == "long"
            else "SHORT"
        )

        if (
            position["state"] != expected_state
            or position["size"] != contracts
        ):
            return {
                "success": False,
                "reason": (
                    "POSITION_VERIFICATION_FAILED"
                ),
                "position": position,
            }

        return {
            "success": True,
            "reason": "PROTECTION_VERIFIED",
            "stop_order": stop_order,
            "target_order": target_order,
            "position": position,
        }

    def execute_trade(
        self,
        product_id,
        side,
        contracts,
        entry_price,
        stop_price,
        target_price,
    ):
        """
        Execute a complete trade lifecycle.

        After bracket submission, the exchange is
        queried again to verify the actual orders.
        """

        if product_id <= 0:
            raise ValueError(
                "Product ID must be greater than zero"
            )

        if contracts <= 0:
            raise ValueError(
                "Contracts must be greater than zero"
            )

        if side not in (
            "long",
            "short",
        ):
            raise ValueError(
                "Side must be 'long' or 'short'"
            )

        self.protective_order_manager.validate_prices(
            side=side,
            entry_price=entry_price,
            stop_price=stop_price,
            target_price=target_price,
        )

        self.state_machine.prepare()

        order_side = (
            "buy"
            if side == "long"
            else "sell"
        )

        try:
            entry_response = self.executor.place_order(
                product_id=product_id,
                size=contracts,
                side=order_side,
                order_type="market_order",
                reduce_only=False,
            )
        except Exception:
            self.state_machine.entry_failed()

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": "ENTRY_FAILED",
            }

        self.state_machine.entry_submitted()

        entry_result = entry_response.get(
            "result"
        )

        if not isinstance(entry_result, dict):
            self.state_machine.entry_failed()

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": "INVALID_ENTRY_RESPONSE",
            }

        entry_state = entry_result.get(
            "state"
        )

        average_fill_price = (
            entry_result.get(
                "average_fill_price"
            )
        )

        if (
            entry_state != "closed"
            or average_fill_price is None
        ):
            self.state_machine.entry_failed()

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": "FILL_NOT_CONFIRMED",
            }

        actual_entry_price = float(
            average_fill_price
        )

        self.state_machine.fill_confirmed()

        try:
            position = (
                self.position_manager
                .get_position_state(
                    product_id
                )
            )
        except Exception:
            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": "POSITION_CHECK_FAILED",
                "recovery": recovery,
            }

        expected_state = (
            "LONG"
            if side == "long"
            else "SHORT"
        )

        if (
            position["state"]
            != expected_state
            or position["size"]
            != contracts
        ):
            self.state_machine.position_failed()

            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": "POSITION_MISMATCH",
                "position": position,
                "recovery": recovery,
            }

        self.state_machine.position_confirmed()

        stop_distance = abs(
            entry_price - stop_price
        )

        target_distance = abs(
            target_price - entry_price
        )

        if side == "long":
            actual_stop = (
                actual_entry_price
                - stop_distance
            )

            actual_target = (
                actual_entry_price
                + target_distance
            )
        else:
            actual_stop = (
                actual_entry_price
                + stop_distance
            )

            actual_target = (
                actual_entry_price
                - target_distance
            )

        self.protective_order_manager.validate_prices(
            side=side,
            entry_price=actual_entry_price,
            stop_price=actual_stop,
            target_price=actual_target,
        )

        try:
            bracket_response = (
                self.executor.place_bracket_order(
                    product_id=product_id,
                    stop_loss_price=actual_stop,
                    take_profit_price=actual_target,
                    stop_trigger_method="mark_price",
                )
            )
        except Exception:
            self.state_machine.protection_failed()

            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": "PROTECTION_FAILED",
                "recovery": recovery,
            }

        self.state_machine.protection_submitted()

        bracket_result = bracket_response.get(
            "result"
        )

        if not isinstance(
            bracket_result,
            dict,
        ):
            self.state_machine.protection_verification_failed()

            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": (
                    "PROTECTION_VERIFICATION_FAILED"
                ),
                "recovery": recovery,
            }

        stop_order = bracket_result.get(
            "stop_loss_order"
        )

        target_order = bracket_result.get(
            "take_profit_order"
        )

        if not isinstance(
            stop_order,
            dict,
        ) or not isinstance(
            target_order,
            dict,
        ):
            self.state_machine.protection_verification_failed()

            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": (
                    "PROTECTION_VERIFICATION_FAILED"
                ),
                "recovery": recovery,
            }

        stop_order_id = stop_order.get("id")
        target_order_id = target_order.get("id")

        if (
            stop_order_id is None
            or target_order_id is None
        ):
            self.state_machine.protection_verification_failed()

            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": (
                    "PROTECTION_VERIFICATION_FAILED"
                ),
                "recovery": recovery,
            }

        verification = (
            self._verify_protection(
                product_id=product_id,
                side=side,
                contracts=contracts,
                stop_order_id=stop_order_id,
                target_order_id=target_order_id,
                stop_price=actual_stop,
                target_price=actual_target,
            )
        )

        if not verification["success"]:
            self.state_machine.protection_verification_failed()

            recovery = self._emergency_close(
                product_id=product_id,
                side=side,
                contracts=contracts,
            )

            return {
                "success": False,
                "state": self.state_machine.state,
                "reason": (
                    "PROTECTION_VERIFICATION_FAILED"
                ),
                "verification": verification,
                "recovery": recovery,
            }

        self.state_machine.protection_verified()

        return {
            "success": True,
            "state": self.state_machine.state,
            "reason": "TRADE_PROTECTED",
            "actual_entry_price": actual_entry_price,
            "stop_price": actual_stop,
            "target_price": actual_target,
            "position": verification["position"],
            "bracket": bracket_result,
            "verification": verification,
        }