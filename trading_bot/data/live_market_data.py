import time

import pandas as pd
import requests

from trading_bot.config.strategy_config import (
    EMA_FAST,
    EMA_SLOW,
    EMA_TREND,
)


class LiveMarketData:

    def __init__(
        self,
        base_url="https://cdn-ind.testnet.deltaex.org",
    ):
        self.base_url = base_url.rstrip("/")

    def get_candles(
        self,
        symbol="BTCUSD",
        resolution="1h",
        candle_count=300,
    ):
        if candle_count <= 0:
            raise ValueError(
                "Candle count must be greater than zero"
            )

        seconds_per_candle = {
            "1h": 60 * 60,
        }

        if resolution not in seconds_per_candle:
            raise ValueError(
                "Unsupported resolution"
            )

        end_time = int(time.time())

        start_time = (
            end_time
            - (
                candle_count
                * seconds_per_candle[resolution]
            )
        )

        response = requests.get(
            f"{self.base_url}/v2/history/candles",
            params={
                "resolution": resolution,
                "symbol": symbol,
                "start": start_time,
                "end": end_time,
            },
            headers={
                "Accept": "application/json",
            },
            timeout=10,
        )

        response.raise_for_status()

        payload = response.json()

        if payload.get("success") is not True:
            raise ValueError(
                "Delta candle request failed"
            )

        candles = payload.get("result")

        if not isinstance(candles, list):
            raise ValueError(
                "Invalid candle response"
            )

        data = pd.DataFrame(candles)

        required_columns = [
            "time",
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]

        for column in required_columns:
            if column not in data.columns:
                raise ValueError(
                    f"Missing candle column: {column}"
                )

        data = data[required_columns].copy()

        data["time"] = pd.to_datetime(
            data["time"],
            unit="s",
            utc=True,
        )

        numeric_columns = [
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]

        for column in numeric_columns:
            data[column] = pd.to_numeric(
                data[column],
                errors="coerce",
            )

        data = data.dropna(
            subset=[
                "time",
                "open",
                "high",
                "low",
                "close",
            ]
        )

        data = (
            data
            .drop_duplicates(subset=["time"])
            .sort_values("time")
            .reset_index(drop=True)
        )

        # Remove the currently forming candle.
        current_hour = pd.Timestamp.now(tz="UTC").floor("h")

        data = data[
            data["time"] < current_hour
        ].reset_index(drop=True)

        return data