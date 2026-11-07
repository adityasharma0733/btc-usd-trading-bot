from trading_bot.execution.reconciliation import Reconciliation


def test_flat_clean_is_safe():
    assert Reconciliation.is_safe_state(
        "FLAT_CLEAN"
    ) is True

    print("PASS: FLAT_CLEAN is SAFE")


def test_protected_position_is_safe():
    assert Reconciliation.is_safe_state(
        "POSITION_PROTECTED"
    ) is True

    print("PASS: POSITION_PROTECTED is SAFE")


def test_orphan_orders_are_not_safe():
    assert Reconciliation.is_safe_state(
        "FLAT_WITH_ORPHAN_ORDERS"
    ) is False

    print(
        "PASS: FLAT_WITH_ORPHAN_ORDERS is NOT SAFE"
    )


def test_unprotected_position_is_not_safe():
    assert Reconciliation.is_safe_state(
        "POSITION_UNPROTECTED"
    ) is False

    print(
        "PASS: POSITION_UNPROTECTED is NOT SAFE"
    )


def test_partially_protected_position_is_not_safe():
    assert Reconciliation.is_safe_state(
        "POSITION_PARTIALLY_PROTECTED"
    ) is False

    print(
        "PASS: POSITION_PARTIALLY_PROTECTED is NOT SAFE"
    )


def test_unclassified_is_not_safe():
    assert Reconciliation.is_safe_state(
        "UNCLASSIFIED"
    ) is False

    print("PASS: UNCLASSIFIED is NOT SAFE")


def main():
    print("\n=== RECONCILIATION GATE TESTS ===\n")

    test_flat_clean_is_safe()
    test_protected_position_is_safe()
    test_orphan_orders_are_not_safe()
    test_unprotected_position_is_not_safe()
    test_partially_protected_position_is_not_safe()
    test_unclassified_is_not_safe()

    print("\nALL GATE TESTS PASSED")


if __name__ == "__main__":
    main()
