import pytest
from trading_bot.risk.margin import (
    check_daily_loss_limit,
    check_position_exposure,
)


def test_daily_loss_limit_not_breached():
    # Limit is $100, loss today is $50 -> Should NOT block (return False)
    assert check_daily_loss_limit(-50.0, 100.0) is False
    # No loss -> Should NOT block
    assert check_daily_loss_limit(10.0, 100.0) is False


def test_daily_loss_limit_breached():
    # Limit is $100, loss today is exactly $100 -> Should block (return True)
    assert check_daily_loss_limit(-100.0, 100.0) is True
    # Limit is $100, loss today is $150 -> Should block
    assert check_daily_loss_limit(-150.0, 100.0) is True


def test_daily_loss_limit_disabled():
    # Limit is 0 or negative -> Should never block
    assert check_daily_loss_limit(-500.0, 0.0) is False


def test_position_exposure_within_limits():
    # Equity $1000, leverage 3.0 -> Max notional $3000
    # Position notional $1500 -> Within limit (return True)
    assert check_position_exposure(1500.0, 1000.0, 3.0) is True


def test_position_exposure_exceeded():
    # Equity $1000, leverage 3.0 -> Max notional $3000
    # Position notional $3500 -> Exceeded (return False)
    assert check_position_exposure(3500.0, 1000.0, 3.0) is False


def test_position_exposure_invalid_equity():
    assert check_position_exposure(1500.0, 0.0, 3.0) is False
