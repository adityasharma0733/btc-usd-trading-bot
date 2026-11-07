from trading_bot.execution.execution_manager import (
    ExecutionManager,
)
from trading_bot.execution.protective_order_manager import (
    ProtectiveOrderManager,
)


# ==========================================================
# FAKE POSITION MANAGER
# ==========================================================

class FakePositionManager:

    def __init__(
        self,
        state="FLAT",
        size=0,
    ):
        self.state = state
        self.size = size

    def set_position(
        self,
        state,
        size,
    ):
        self.state = state
        self.size = size

    def set_flat(self):
        self.state = "FLAT"
        self.size = 0

    def get_position_state(
        self,
        product_id,
    ):
        return {
            "state": self.state,
            "size": self.size,
            "entry_price": (
                84000.0
                if self.state != "FLAT"
                else None
            ),
        }


# ==========================================================
# FAKE EXECUTOR
# ==========================================================

class FakeExecutor:

    def __init__(
        self,
        position_manager,
        entry_mode="success",
        bracket_mode="success",
        verification_mode="success",
    ):
        self.position_manager = position_manager

        self.entry_mode = entry_mode
        self.bracket_mode = bracket_mode
        self.verification_mode = (
            verification_mode
        )

        self.entry_called = False
        self.bracket_called = False
        self.emergency_close_called = False

        self.next_order_id = 1000

        self.orders = {}

    # ------------------------------------------------------
    # NORMAL / EMERGENCY ORDER
    # ------------------------------------------------------

    def place_order(
        self,
        product_id,
        size,
        side,
        order_type,
        reduce_only,
    ):

        # Emergency reduce-only close
        if reduce_only:

            self.emergency_close_called = True

            self.position_manager.set_flat()

            return {
                "success": True,
                "result": {
                    "state": "closed",
                    "average_fill_price": "83950",
                },
            }

        # Normal entry
        self.entry_called = True

        if self.entry_mode == "exception":
            raise RuntimeError(
                "Simulated entry failure"
            )

        if self.entry_mode == "not_filled":
            return {
                "success": True,
                "result": {
                    "state": "open",
                    "average_fill_price": None,
                },
            }

        if side == "buy":
            self.position_manager.set_position(
                state="LONG",
                size=size,
            )
        else:
            self.position_manager.set_position(
                state="SHORT",
                size=size,
            )

        return {
            "success": True,
            "result": {
                "state": "closed",
                "average_fill_price": "84000",
            },
        }

    # ------------------------------------------------------
    # BRACKET ORDER
    # ------------------------------------------------------

    def place_bracket_order(
        self,
        product_id,
        stop_loss_price,
        take_profit_price,
        stop_trigger_method,
    ):

        self.bracket_called = True

        if self.bracket_mode == "exception":
            raise RuntimeError(
                "Simulated bracket failure"
            )

        if self.bracket_mode == "invalid":
            return {
                "success": True,
                "result": {},
            }

        if self.bracket_mode == "not_pending":
            return {
                "success": True,
                "result": {
                    "stop_loss_order": {
                        "id": 1001,
                        "state": "cancelled",
                    },
                    "take_profit_order": {
                        "id": 1002,
                        "state": "pending",
                    },
                },
            }

        stop_id = self.next_order_id
        target_id = self.next_order_id + 1

        self.next_order_id += 2

        # Long protection uses SELL orders.
        if self.position_manager.state == "LONG":
            protection_side = "sell"
        else:
            protection_side = "buy"

        stop_order = {
            "id": stop_id,
            "state": "pending",
            "reduce_only": True,
            "size": 1,
            "product_id": product_id,
            "side": protection_side,
            "bracket_order": True,
            "stop_order_type": (
                "stop_loss_order"
            ),
            "stop_trigger_method": (
                stop_trigger_method
            ),
            "stop_price": str(
                stop_loss_price
            ),
        }

        target_order = {
            "id": target_id,
            "state": "pending",
            "reduce_only": True,
            "size": 1,
            "product_id": product_id,
            "side": protection_side,
            "bracket_order": True,
            "stop_order_type": (
                "take_profit_order"
            ),
            "stop_trigger_method": (
                stop_trigger_method
            ),
            "stop_price": str(
                take_profit_price
            ),
        }

        self.orders[stop_id] = stop_order
        self.orders[target_id] = target_order

        return {
            "success": True,
            "result": {
                "stop_loss_order": stop_order,
                "take_profit_order": target_order,
            },
        }

    # ------------------------------------------------------
    # READ ONE ORDER
    # ------------------------------------------------------

    def get_order(
        self,
        order_id,
    ):

        order = self.orders.get(order_id)

        if order is None:
            return {
                "success": True,
                "result": None,
            }

        result = dict(order)

        # --------------------------------------------------
        # Verification failure simulations
        # --------------------------------------------------

        if self.verification_mode == (
            "stop_cancelled"
        ):
            if (
                result["stop_order_type"]
                == "stop_loss_order"
            ):
                result["state"] = "cancelled"

        elif self.verification_mode == (
            "wrong_side"
        ):
            result["side"] = (
                "buy"
                if result["side"] == "sell"
                else "sell"
            )

        elif self.verification_mode == (
            "not_reduce_only"
        ):
            result["reduce_only"] = False

        elif self.verification_mode == (
            "wrong_trigger"
        ):
            result["stop_trigger_method"] = (
                "last_traded_price"
            )

        elif self.verification_mode == (
            "wrong_price"
        ):
            result["stop_price"] = "99999"

        return {
            "success": True,
            "result": result,
        }


# ==========================================================
# HELPER
# ==========================================================

def create_manager(
    entry_mode="success",
    bracket_mode="success",
    verification_mode="success",
):

    position_manager = (
        FakePositionManager()
    )

    executor = FakeExecutor(
        position_manager=position_manager,
        entry_mode=entry_mode,
        bracket_mode=bracket_mode,
        verification_mode=verification_mode,
    )

    protective_manager = (
        ProtectiveOrderManager()
    )

    manager = ExecutionManager(
        executor=executor,
        position_manager=position_manager,
        protective_order_manager=protective_manager,
    )

    return (
        manager,
        executor,
        position_manager,
    )


# ==========================================================
# TEST 1
# COMPLETE SUCCESS + EXCHANGE VERIFICATION
# ==========================================================

def test_success():

    manager, executor, position_manager = (
        create_manager()
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is True

    assert (
        result["state"]
        == "MANAGING_POSITION"
    )

    assert (
        result["reason"]
        == "TRADE_PROTECTED"
    )

    assert executor.entry_called is True

    assert executor.bracket_called is True

    assert (
        executor.emergency_close_called
        is False
    )

    assert (
        result["verification"]["success"]
        is True
    )

    assert (
        result["verification"]["reason"]
        == "PROTECTION_VERIFIED"
    )

    assert (
        position_manager.state
        == "LONG"
    )

    print(
        "TEST 1 PASSED — "
        "successful execution + "
        "exchange verification"
    )


# ==========================================================
# TEST 2
# ENTRY FAILURE
# ==========================================================

def test_entry_failure():

    manager, executor, position_manager = (
        create_manager(
            entry_mode="exception"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["state"]
        == "ENTRY_FAILED"
    )

    assert (
        result["reason"]
        == "ENTRY_FAILED"
    )

    assert executor.entry_called is True

    assert executor.bracket_called is False

    assert (
        executor.emergency_close_called
        is False
    )

    print(
        "TEST 2 PASSED — "
        "entry failure handled"
    )


# ==========================================================
# TEST 3
# FILL NOT CONFIRMED
# ==========================================================

def test_fill_failure():

    manager, executor, position_manager = (
        create_manager(
            entry_mode="not_filled"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["state"]
        == "ENTRY_FAILED"
    )

    assert (
        result["reason"]
        == "FILL_NOT_CONFIRMED"
    )

    assert executor.bracket_called is False

    assert (
        executor.emergency_close_called
        is False
    )

    print(
        "TEST 3 PASSED — "
        "unconfirmed fill handled"
    )


# ==========================================================
# TEST 4
# POSITION MISMATCH + RECOVERY
# ==========================================================

def test_position_mismatch():

    manager, executor, position_manager = (
        create_manager()
    )

    original_place_order = executor.place_order

    def mismatched_entry(
        product_id,
        size,
        side,
        order_type,
        reduce_only,
    ):

        response = original_place_order(
            product_id=product_id,
            size=size,
            side=side,
            order_type=order_type,
            reduce_only=reduce_only,
        )

        # Deliberately create the wrong position
        # ONLY for the normal entry.
        #
        # Emergency reduce-only orders must be
        # allowed to flatten the position.
        if not reduce_only:
            position_manager.set_position(
                state="SHORT",
                size=size,
            )

        return response

    executor.place_order = mismatched_entry

    # ------------------------------------------------------
    # Execute the trade.
    # ------------------------------------------------------

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    # ------------------------------------------------------
    # Execution must detect the mismatch.
    # ------------------------------------------------------

    assert result["success"] is False

    assert (
        result["state"]
        == "POSITION_MISMATCH"
    )

    assert (
        result["reason"]
        == "POSITION_MISMATCH"
    )

    # ------------------------------------------------------
    # Emergency close must have been attempted.
    # ------------------------------------------------------

    assert (
        executor.emergency_close_called
        is True
    )

    # ------------------------------------------------------
    # Emergency close must succeed.
    # ------------------------------------------------------

    assert (
        result["recovery"]["success"]
        is True
    )

    assert (
        result["recovery"]["reason"]
        == "EMERGENCY_CLOSE_COMPLETE"
    )

    # ------------------------------------------------------
    # Final position must be FLAT.
    # ------------------------------------------------------

    assert (
        position_manager.state
        == "FLAT"
    )

    assert (
        position_manager.size
        == 0
    )

    print(
        "TEST 4 PASSED — "
        "position mismatch handled "
        "with emergency close"
    )


# ==========================================================
# TEST 5
# BRACKET FAILURE + RECOVERY
# ==========================================================


def test_bracket_failure_recovery():

    manager, executor, position_manager = (
        create_manager(
            bracket_mode="exception"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["state"]
        == "PROTECTION_FAILED"
    )

    assert (
        result["reason"]
        == "PROTECTION_FAILED"
    )

    assert executor.bracket_called is True

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        result["recovery"]["success"]
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 5 PASSED — "
        "bracket failure + "
        "emergency recovery"
    )


# ==========================================================
# TEST 6
# INVALID BRACKET RESPONSE + RECOVERY
# ==========================================================

def test_invalid_bracket_recovery():

    manager, executor, position_manager = (
        create_manager(
            bracket_mode="invalid"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["state"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        result["recovery"]["success"]
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 6 PASSED — "
        "invalid bracket + "
        "emergency recovery"
    )


# ==========================================================
# TEST 7
# PROTECTION NOT PENDING + RECOVERY
# ==========================================================

def test_protection_not_pending():

    manager, executor, position_manager = (
        create_manager(
            bracket_mode="not_pending"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["state"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        result["recovery"]["success"]
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 7 PASSED — "
        "protection not pending + "
        "emergency recovery"
    )


# ==========================================================
# TEST 8
# SHORT SUCCESS + VERIFICATION
# ==========================================================

def test_short_success():

    manager, executor, position_manager = (
        create_manager()
    )

    result = manager.execute_trade(
        product_id=84,
        side="short",
        contracts=1,
        entry_price=83900.0,
        stop_price=84400.0,
        target_price=82400.0,
    )

    assert result["success"] is True

    assert (
        result["state"]
        == "MANAGING_POSITION"
    )

    assert (
        result["reason"]
        == "TRADE_PROTECTED"
    )

    assert (
        result["verification"]["success"]
        is True
    )

    assert (
        position_manager.state
        == "SHORT"
    )

    print(
        "TEST 8 PASSED — "
        "short execution + "
        "exchange verification"
    )


# ==========================================================
# TEST 9
# STOP ORDER VERIFICATION FAILURE
# ==========================================================

def test_stop_verification_failure():

    manager, executor, position_manager = (
        create_manager(
            verification_mode="stop_cancelled"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["state"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        result["verification"]["success"]
        is False
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 9 PASSED — "
        "cancelled stop detected + "
        "emergency recovery"
    )


# ==========================================================
# TEST 10
# WRONG SIDE DETECTED
# ==========================================================

def test_wrong_side_verification():

    manager, executor, position_manager = (
        create_manager(
            verification_mode="wrong_side"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        result["verification"]["success"]
        is False
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 10 PASSED — "
        "wrong protection side detected"
    )


# ==========================================================
# TEST 11
# REDUCE-ONLY VALIDATION
# ==========================================================

def test_reduce_only_verification():

    manager, executor, position_manager = (
        create_manager(
            verification_mode="not_reduce_only"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 11 PASSED — "
        "reduce-only requirement verified"
    )


# ==========================================================
# TEST 12
# TRIGGER METHOD VALIDATION
# ==========================================================

def test_trigger_method_verification():

    manager, executor, position_manager = (
        create_manager(
            verification_mode="wrong_trigger"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 12 PASSED — "
        "trigger method verified"
    )


# ==========================================================
# TEST 13
# PRICE VALIDATION
# ==========================================================

def test_price_verification():

    manager, executor, position_manager = (
        create_manager(
            verification_mode="wrong_price"
        )
    )

    result = manager.execute_trade(
        product_id=84,
        side="long",
        contracts=1,
        entry_price=83900.0,
        stop_price=83400.0,
        target_price=85400.0,
    )

    assert result["success"] is False

    assert (
        result["reason"]
        == "PROTECTION_VERIFICATION_FAILED"
    )

    assert (
        executor.emergency_close_called
        is True
    )

    assert (
        position_manager.state
        == "FLAT"
    )

    print(
        "TEST 13 PASSED — "
        "protection price verified"
    )


# ==========================================================
# MAIN
# ==========================================================

def main():

    test_success()

    test_entry_failure()

    test_fill_failure()

    test_position_mismatch()

    test_bracket_failure_recovery()

    test_invalid_bracket_recovery()

    test_protection_not_pending()

    test_short_success()

    test_stop_verification_failure()

    test_wrong_side_verification()

    test_reduce_only_verification()

    test_trigger_method_verification()

    test_price_verification()

    print()

    print("=" * 60)

    print(
        "ALL EXECUTION MANAGER VERIFICATION TESTS PASSED"
    )

    print(
        "NO REAL API ORDERS WERE SENT"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()