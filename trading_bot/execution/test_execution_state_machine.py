from trading_bot.execution.execution_state_machine import (
    ExecutionStateMachine,
)


def test_successful_execution():

    machine = ExecutionStateMachine()

    assert machine.state == "IDLE"

    assert machine.prepare() == "READY"

    assert machine.entry_submitted() == "ENTRY_SUBMITTED"

    assert machine.fill_confirmed() == "FILL_CONFIRMED"

    assert machine.position_confirmed() == "POSITION_CONFIRMED"

    assert (
        machine.protection_submitted()
        == "PROTECTION_SUBMITTED"
    )

    assert (
        machine.protection_verified()
        == "MANAGING_POSITION"
    )

    print(
        "TEST 1 PASSED — "
        "successful execution path"
    )


def test_entry_failure():

    machine = ExecutionStateMachine()

    machine.prepare()

    assert (
        machine.entry_failed()
        == "ENTRY_FAILED"
    )

    print(
        "TEST 2 PASSED — "
        "entry failure detected"
    )


def test_position_failure():

    machine = ExecutionStateMachine()

    machine.prepare()

    machine.entry_submitted()

    machine.fill_confirmed()

    assert (
        machine.position_failed()
        == "POSITION_MISMATCH"
    )

    print(
        "TEST 3 PASSED — "
        "position mismatch detected"
    )


def test_protection_failure():

    machine = ExecutionStateMachine()

    machine.prepare()

    machine.entry_submitted()

    machine.fill_confirmed()

    machine.position_confirmed()

    assert (
        machine.protection_failed()
        == "PROTECTION_FAILED"
    )

    print(
        "TEST 4 PASSED — "
        "protection failure detected"
    )


def test_protection_verification_failure():

    machine = ExecutionStateMachine()

    machine.prepare()

    machine.entry_submitted()

    machine.fill_confirmed()

    machine.position_confirmed()

    machine.protection_submitted()

    assert (
        machine.protection_verification_failed()
        == "PROTECTION_VERIFICATION_FAILED"
    )

    print(
        "TEST 5 PASSED — "
        "protection verification failure detected"
    )


def main():

    test_successful_execution()

    test_entry_failure()

    test_position_failure()

    test_protection_failure()

    test_protection_verification_failure()

    print()
    print("=" * 60)
    print("EXECUTION STATE MACHINE TESTS PASSED")
    print("NO API ORDERS WERE SENT")
    print("=" * 60)


if __name__ == "__main__":
    main()