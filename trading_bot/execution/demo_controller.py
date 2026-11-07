from trading_bot.data.live_market_data import LiveMarketData
from trading_bot.features.indicators import calculate_indicators
from trading_bot.strategies.signal_engine import generate_signals
from trading_bot.execution.delta_executer import DeltaExecutor
from trading_bot.execution.position_manager import PositionManager
from trading_bot.execution.decision_engine import DecisionEngine
from trading_bot.execution.protective_order_manager import ProtectiveOrderManager
from trading_bot.execution.execution_state_machine import ExecutionStateMachine
from trading_bot.execution.reconciliation import Reconciliation
from trading_bot.execution.monitor import PositionMonitor
from trading_bot.risk.trade_risk import calculate_trade_risk
from trading_bot.execution.execution_manager import (
    ExecutionManager,
)

# ==========================================================
# SAFETY SWITCH
# ==========================================================

DRY_RUN = True
DEMO_EXECUTION_ENABLED = False

PRODUCT_SYMBOL = "BTCUSD"
RESOLUTION = "1h"
CANDLE_COUNT = 300


class DemoController:

    def __init__(self):

        self.market_data = LiveMarketData()

        self.executor = DeltaExecutor()

        self.reconciliation = Reconciliation(
            self.executor
        )

        self.position_monitor = PositionMonitor(
            self.reconciliation
        )

        self.position_manager = PositionManager(
            self.executor
        )

        self.decision_engine = DecisionEngine()

        self.protective_order_manager = (
            ProtectiveOrderManager()
        )

        self.execution_manager = ExecutionManager(
            executor=self.executor,
            position_manager=self.position_manager,
            protective_order_manager=(
                self.protective_order_manager
            ),
        )

        self.state_machine = (
            ExecutionStateMachine()
        )

    def prepare_trade_plan(
        self,
        signal,
        position,
        latest,
        product,
    ):
        """
        Build and validate a trade plan.

        This method NEVER places an order.
        """

        # --------------------------------------------------
        # 1. Make decision
        # --------------------------------------------------

        decision = self.decision_engine.decide(
            signal=signal,
            position_state=position,
        )

        # --------------------------------------------------
        # 2. Only prepare when explicitly allowed
        # --------------------------------------------------

        if decision["action"] not in (
            "PREPARE_LONG",
            "PREPARE_SHORT",
        ):
            return {
                "decision": decision,
                "execution_state": (
                    self.state_machine.state
                ),
            }

        # --------------------------------------------------
        # 3. Move state machine to READY
        # --------------------------------------------------

        self.state_machine.prepare()

        # --------------------------------------------------
        # 4. Determine side
        # --------------------------------------------------

        if signal == 1:
            side = "long"

        elif signal == -1:
            side = "short"

        else:
            raise ValueError(
                "Unexpected signal"
            )

        # --------------------------------------------------
        # 5. Get account equity
        # --------------------------------------------------

        equity = (
            self.executor.get_account_equity()
        )

        # --------------------------------------------------
        # 6. Calculate trade risk
        # --------------------------------------------------

        trade_risk = calculate_trade_risk(
            equity=equity,
            entry_price=float(
                latest["close"]
            ),
            atr=float(
                latest["atr_14"]
            ),
            side=side,
            product=product,
        )

        # --------------------------------------------------
        # 7. Extract prices
        # --------------------------------------------------

        entry_price = trade_risk[
            "entry_price"
        ]

        stop_price = trade_risk[
            "stop_price"
        ]

        target_price = trade_risk[
            "target_price"
        ]

        # --------------------------------------------------
        # 8. Validate protective prices
        # --------------------------------------------------

        self.protective_order_manager.validate_prices(
            side=side,
            entry_price=entry_price,
            stop_price=stop_price,
            target_price=target_price,
        )

        # --------------------------------------------------
        # 9. Return complete trade plan
        # --------------------------------------------------

        return {
            "decision": decision,
            "execution_state": (
                self.state_machine.state
            ),
            "trade_plan": {
                "side": side,
                "entry_price": entry_price,
                "stop_price": stop_price,
                "target_price": target_price,
                "contracts": trade_risk[
                    "contracts"
                ],
                "risk_amount": trade_risk[
                    "risk_amount"
                ],
                "risk_per_contract": trade_risk[
                    "risk_per_contract"
                ],
                "protective_prices_valid": True,
            },
        }

    def run(self):

        # --------------------------------------------------
        # 1. Get closed candles
        # --------------------------------------------------

        data = self.market_data.get_candles(
            symbol=PRODUCT_SYMBOL,
            resolution=RESOLUTION,
            candle_count=CANDLE_COUNT,
        )

        # --------------------------------------------------
        # 2. Calculate indicators
        # --------------------------------------------------

        data = calculate_indicators(data)

        # --------------------------------------------------
        # 3. Generate signal
        # --------------------------------------------------

        data = generate_signals(data)

        latest = data.iloc[-1]

        signal = int(
            latest["signal"]
        )

        # --------------------------------------------------
        # 4. Get Demo product
        # --------------------------------------------------

        product_response = self.executor.get_product(
            PRODUCT_SYMBOL
        )

        product = product_response.get("result")

        if not isinstance(product, dict):
            raise ValueError(
                "Invalid product response"
            )

        product_id = int(
            product["id"]
        )

        # --------------------------------------------------
        # 5. Get current position
        # --------------------------------------------------

        position = (
            self.position_manager.get_position_state(
                product_id
            )
        )

        reconciliation = self.position_monitor.check(
            product_id
        )

        monitor_action = self.position_monitor.decide(
            reconciliation["state"]
        )

        if monitor_action == "STOP_NORMAL_OPERATION":

            return {
                "candle_time": latest["time"],
                "close": float(latest["close"]),
                "signal": signal,
                "position": position,
                "reconciliation": reconciliation["state"],
                "decision": {
                    "action": "BLOCK",
                    "reason": "RECONCILIATION_UNSAFE",
                },
                "dry_run": DRY_RUN,
                "execution_state": (
                    self.state_machine.state
                ),
            }

        # --------------------------------------------------
        # 6. Make decision
        # --------------------------------------------------

        decision = self.decision_engine.decide(
            signal=signal,
            position_state=position,
        )

        result = {
            "candle_time": latest["time"],
            "close": float(latest["close"]),
            "signal": signal,
            "position": position,
            "reconciliation": reconciliation["state"],
            "decision": decision,
            "dry_run": DRY_RUN,
            "execution_state": (
                self.state_machine.state
            ),
        }

        # --------------------------------------------------
        # 7. WAIT / HOLD / BLOCK
        # --------------------------------------------------

        if decision["action"] in (
            "WAIT",
            "HOLD",
            "BLOCK",
        ):
            return result

        # --------------------------------------------------
        # 8. PREPARE trade
        # --------------------------------------------------

        prepared = self.prepare_trade_plan(
            signal=signal,
            position=position,
            latest=latest,
            product=product,
        )

        result.update(prepared)

        # --------------------------------------------------
        # 9. Dry-run execution barrier
        # --------------------------------------------------

        if DRY_RUN:

            validation = (
                self.execution_manager.validate_trade_plan(
                    product_id=product_id,
                    side=prepared["trade_plan"]["side"],
                    contracts=prepared["trade_plan"]["contracts"],
                    entry_price=prepared["trade_plan"]["entry_price"],
                    stop_price=prepared["trade_plan"]["stop_price"],
                    target_price=prepared["trade_plan"]["target_price"],
                )
            )

            result["execution"] = {
                "status": "NOT_SENT",
                "reason": "DRY_RUN_ENABLED",
                "validation": validation,
            }

            return result

        # --------------------------------------------------
        # 10. Explicit Demo execution gate
        # --------------------------------------------------

        if not DEMO_EXECUTION_ENABLED:
            raise RuntimeError(
                "Demo execution is disabled."
            )

        # --------------------------------------------------
        # 11. Real Demo execution
        # --------------------------------------------------

        trade_plan = prepared["trade_plan"]

        execution_result = (
            self.execution_manager.execute_trade(
                product_id=product_id,
                side=trade_plan["side"],
                contracts=trade_plan["contracts"],
                entry_price=trade_plan["entry_price"],
                stop_price=trade_plan["stop_price"],
                target_price=trade_plan["target_price"],
            )
        )

        result["execution"] = execution_result

        return result


def main():

    controller = DemoController()

    result = controller.run()

    print("=" * 60)
    print("TRADING BOT — DEMO CONTROLLER")
    print("=" * 60)

    print(
        f"\nCandle time: "
        f"{result['candle_time']}"
    )

    print(
        f"Close:       "
        f"{result['close']}"
    )

    print(
        f"Signal:      "
        f"{result['signal']}"
    )

    print(
        f"Position:    "
        f"{result['position']['state']}"
    )

    print(
        f"Position size: "
        f"{result['position']['size']}"
    )

    print(
        f"Reconciliation: "
        f"{result['reconciliation']}"
    )

    print(
        f"Decision:    "
        f"{result['decision']['action']}"
    )

    print(
        f"Reason:      "
        f"{result['decision']['reason']}"
    )

    print(
        f"Execution state: "
        f"{result['execution_state']}"
    )

    if "trade_plan" in result:

        plan = result["trade_plan"]

        print("\nTRADE PLAN")

        print(
            f"Side:          "
            f"{plan['side']}"
        )

        print(
            f"Entry:         "
            f"{plan['entry_price']}"
        )

        print(
            f"Stop:          "
            f"{plan['stop_price']}"
        )

        print(
            f"Target:        "
            f"{plan['target_price']}"
        )

        print(
            f"Contracts:     "
            f"{plan['contracts']}"
        )

        print(
            f"Risk amount:   "
            f"{plan['risk_amount']}"
        )

        print(
            f"Risk/contract: "
            f"{plan['risk_per_contract']}"
        )

        print(
            f"Protective prices valid: "
            f"{plan['protective_prices_valid']}"
        )

    if "execution" in result:

        print("\nEXECUTION")

        print(
            f"Status: "
            f"{result['execution']['status']}"
        )

        print(
            f"Reason: "
            f"{result['execution']['reason']}"
        )

    print("\nDRY RUN — ZERO ORDERS SENT")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
