from trading_bot.data.live_market_data import (
    LiveMarketData,
)

from trading_bot.features.indicators import (
    calculate_indicators,
)

from trading_bot.strategies.signal_engine import (
    generate_signals,
)

from trading_bot.execution.delta_executer import (
    DeltaExecutor,
)

from trading_bot.execution.position_manager import (
    PositionManager,
)

from trading_bot.execution.decision_engine import (
    DecisionEngine,
)

from trading_bot.execution.protective_order_manager import (
    ProtectiveOrderManager,
)

from trading_bot.risk.trade_risk import (
    calculate_trade_risk,
)


class DryRunEngine:

    def __init__(self):
        self.market_data = LiveMarketData()

        self.executor = DeltaExecutor()

        self.position_manager = PositionManager(
            self.executor
        )

        self.decision_engine = DecisionEngine()

        self.protective_order_manager = (
            ProtectiveOrderManager()
        )

    def run(self):
        """
        Run the complete trading pipeline.

        IMPORTANT:
        This function NEVER places an order.
        """

        # --------------------------------------------------
        # 1. Get closed candles
        # --------------------------------------------------

        data = self.market_data.get_candles(
            symbol="BTCUSD",
            resolution="1h",
            candle_count=300,
        )

        # --------------------------------------------------
        # 2. Calculate indicators
        # --------------------------------------------------

        data = calculate_indicators(data)

        # --------------------------------------------------
        # 3. Generate strategy signal
        # --------------------------------------------------

        data = generate_signals(data)

        latest = data.iloc[-1]

        signal = int(
            latest["signal"]
        )

        # --------------------------------------------------
        # 4. Get current Demo product
        # --------------------------------------------------

        product_response = (
            self.executor.get_product(
                "BTCUSD"
            )
        )

        product = product_response.get(
            "result"
        )

        if not isinstance(product, dict):
            raise ValueError(
                "Invalid product response"
            )

        product_id = int(
            product["id"]
        )

        # --------------------------------------------------
        # 5. Get actual exchange position
        # --------------------------------------------------

        position = (
            self.position_manager.get_position_state(
                product_id
            )
        )

        # --------------------------------------------------
        # 6. Make trading decision
        # --------------------------------------------------

        decision = (
            self.decision_engine.decide(
                signal=signal,
                position_state=position,
            )
        )

        result = {
            "candle_time": latest["time"],
            "close": float(
                latest["close"]
            ),
            "signal": signal,
            "position": position,
            "decision": decision,
        }

        # --------------------------------------------------
        # 7. Calculate trade plan only when needed
        # --------------------------------------------------

        if decision["action"] in (
            "PREPARE_LONG",
            "PREPARE_SHORT",
        ):

            if signal == 1:
                side = "long"
            else:
                side = "short"

            equity = (
                self.executor.get_account_equity()
            )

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
            # 9. Store validated trade plan
            # --------------------------------------------------

            result["trade_plan"] = {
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
            }

        return result


if __name__ == "__main__":

    engine = DryRunEngine()

    result = engine.run()

    print("=" * 60)
    print("TRADING BOT — FULL DRY RUN")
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
        f"Position size:"
        f" {result['position']['size']}"
    )

    print(
        f"Decision:    "
        f"{result['decision']['action']}"
    )

    print(
        f"Reason:      "
        f"{result['decision']['reason']}"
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

        print(
            "\nREADY FOR PROTECTIVE "
            "ORDER VALIDATION"
        )

    print("\nDRY RUN — NO ORDER SENT")

    print("\n" + "=" * 60)