import pandas as pd

import trading_bot.execution.demo_controller as demo_module

from trading_bot.execution.demo_controller import DemoController


def run_controller_with_signal(signal):
    controller = DemoController()

    # --------------------------------------------------
    # Replace live market data with controlled test data
    # --------------------------------------------------

    class FakeMarketData:
        def get_candles(
            self,
            symbol,
            resolution,
            candle_count,
        ):
            return pd.DataFrame(
                [
                    {
                        "time": "2026-09-26 15:00:00+00:00",
                        "close": 83900.0,
                        "atr_14": 500.0,
                    }
                ]
            )

    controller.market_data = FakeMarketData()

    # --------------------------------------------------
    # Replace signal generation for this test
    # --------------------------------------------------

    import trading_bot.execution.demo_controller as demo_module

    original_calculate_indicators = (
        demo_module.calculate_indicators
    )

    original_generate_signals = (
        demo_module.generate_signals
    )

    def fake_calculate_indicators(data):
        return data.copy()

    def fake_generate_signals(data):
        data = data.copy()
        data["signal"] = signal
        return data

    demo_module.calculate_indicators = (
        fake_calculate_indicators
    )

    demo_module.generate_signals = (
        fake_generate_signals
    )

    try:
        result = controller.run()

    finally:
        demo_module.calculate_indicators = (
            original_calculate_indicators
        )

        demo_module.generate_signals = (
            original_generate_signals
        )

    return result


def check_dry_run(
    result,
    expected_action,
    expected_side,
):
    # --------------------------------------------------
    # Decision
    # --------------------------------------------------

    assert (
        result["decision"]["action"]
        == expected_action
    )

    # --------------------------------------------------
    # Execution state
    # --------------------------------------------------

    assert (
        result["execution_state"]
        == "READY"
    )

    # --------------------------------------------------
    # Trade plan
    # --------------------------------------------------

    trade_plan = result["trade_plan"]

    assert (
        trade_plan["side"]
        == expected_side
    )

    assert (
        trade_plan["contracts"]
        > 0
    )

    # --------------------------------------------------
    # DRY-RUN execution barrier
    # --------------------------------------------------

    execution = result["execution"]

    assert (
        execution["status"]
        == "NOT_SENT"
    )

    assert (
        execution["reason"]
        == "DRY_RUN_ENABLED"
    )

    # --------------------------------------------------
    # ExecutionManager validation
    # --------------------------------------------------

    validation = execution["validation"]

    assert (
        validation["success"]
        is True
    )

    assert (
        validation["reason"]
        == "TRADE_PLAN_VALID"
    )

    assert (
        validation["orders_sent"]
        is False
    )


def main():

    print("=" * 60)
    print(
        "DEMO CONTROLLER — FULL DRY-RUN PATH TEST"
    )
    print("=" * 60)

    # ==================================================
    # TEST 1 — LONG
    # ==================================================

    print(
        "\nTEST 1 — CONTROLLED LONG"
    )

    long_result = (
        run_controller_with_signal(1)
    )

    print(
        "Decision:",
        long_result["decision"],
    )

    print(
        "Execution state:",
        long_result["execution_state"],
    )

    print(
        "Trade plan:",
        long_result["trade_plan"],
    )

    print(
        "Execution:",
        long_result["execution"],
    )

    check_dry_run(
        long_result,
        expected_action="PREPARE_LONG",
        expected_side="long",
    )

    print(
        "LONG FULL DRY-RUN PATH PASSED"
    )

    # ==================================================
    # TEST 2 — SHORT
    # ==================================================

    print(
        "\nTEST 2 — CONTROLLED SHORT"
    )

    short_result = (
        run_controller_with_signal(-1)
    )

    print(
        "Decision:",
        short_result["decision"],
    )

    print(
        "Execution state:",
        short_result["execution_state"],
    )

    print(
        "Trade plan:",
        short_result["trade_plan"],
    )

    print(
        "Execution:",
        short_result["execution"],
    )

    check_dry_run(
        short_result,
        expected_action="PREPARE_SHORT",
        expected_side="short",
    )

    print(
        "SHORT FULL DRY-RUN PATH PASSED"
    )

    # ==================================================
    # FINAL
    # ==================================================

    print("\n" + "=" * 60)

    print(
        "FULL DRY-RUN CONTROLLER TESTS PASSED"
    )

    print(
        "VALID PLANS REACHED EXECUTION VALIDATION"
    )

    print(
        "NO ORDERS WERE SENT"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()
