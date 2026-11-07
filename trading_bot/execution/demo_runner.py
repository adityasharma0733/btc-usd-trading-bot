

import time
from datetime import datetime, timedelta, timezone

from trading_bot.data.live_market_data import LiveMarketData
from trading_bot.execution.demo_controller import DemoController

import json
from pathlib import Path

RESOLUTION = "1h"
CANDLE_COUNT = 300

# Safety buffer after the hour changes.
CYCLE_DELAY_SECONDS = 10

STATE_FILE = Path(__file__).parent / "runtime_state.json"


class DemoRunner:

    def __init__(self):
        self.market_data = LiveMarketData()
        self.controller = DemoController()

        self.last_processed_candle = self.load_state()

    def get_latest_closed_candle(self):
        data = self.market_data.get_candles(
            symbol="BTCUSD",
            resolution=RESOLUTION,
            candle_count=CANDLE_COUNT,
        )

        if data.empty:
            raise RuntimeError(
                "No closed candles available."
            )

        return str(
            data.iloc[-1]["time"]
        )

    def seconds_until_next_cycle(self):
        now = datetime.now(timezone.utc)

        next_cycle = now.replace(
            minute=0,
            second=CYCLE_DELAY_SECONDS,
            microsecond=0,
        )

        if next_cycle <= now:
            next_cycle += timedelta(hours=1)

        return (
            next_cycle - now
        ).total_seconds()

    def run_once(self):
        latest_candle = (
            self.get_latest_closed_candle()
        )

        print()
        print("=" * 60)
        print("DEMO RUNNER — CYCLE")
        print("=" * 60)

        print(
            f"Latest closed candle: "
            f"{latest_candle}"
        )

        if (
            latest_candle
            == self.last_processed_candle
        ):
            print(
                "Candle already processed."
            )
            print(
                "Skipping this cycle."
            )
            return

        print(
            "New closed candle detected."
        )

        result = self.controller.run()

        self.last_processed_candle = latest_candle

        self.save_state()

        print(
            "Controller cycle completed."
        )

        print(
            f"Reconciliation: "
            f"{result['reconciliation']}"
        )

        print(
            f"Decision: "
            f"{result['decision']['action']}"
        )

        print(
            f"Reason: "
            f"{result['decision']['reason']}"
        )

        print("=" * 60)

    def run(self):
        print("=" * 60)
        print("TRADING BOT — DEMO RUNNER")
        print("=" * 60)

        while True:

            wait_seconds = (
                self.seconds_until_next_cycle()
            )

            print()
            print(
                f"Next cycle in "
                f"{wait_seconds:.1f} seconds."
            )

            time.sleep(wait_seconds)

            try:
                self.run_once()

            except Exception as exc:
                print()
                print(
                    "RUNNER ERROR:"
                )
                print(exc)

    def load_state(self):

        if not STATE_FILE.exists():
            return None

        with open(
            STATE_FILE,
            "r"
        ) as file:

            state = json.load(file)

        return state.get(
            "last_processed_candle"
        )


    def save_state(self):

        with open(
            STATE_FILE,
            "w"
        ) as file:

            json.dump(
                {
                    "last_processed_candle":
                        str(self.last_processed_candle)
                },
                file,
                indent=4,
            )

def main():
    runner = DemoRunner()

    runner.run
    ()


if __name__ == "__main__":
    main()