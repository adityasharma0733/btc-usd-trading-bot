import requests
import pandas as pd


class DeltaClient:
    """
    Small client for reading public market data
    from Delta Exchange India.
    """

    BASE_URL = "https://api.india.delta.exchange"

    def __init__(self):
        self.session = requests.Session()

        self.session.headers.update({
            "Accept": "application/json"
        })

    def get_candles(
        self,
        symbol="BTCUSD",
        resolution="1h",
        start=None,
        end=None
    ):
        """
        Download historical candles from Delta.

        start and end must be Unix timestamps in seconds.
        """

        url = (
            f"{self.BASE_URL}"
            "/v2/history/candles"
        )

        params = {
            "symbol": symbol,
            "resolution": resolution,
            "start": start,
            "end": end
        }

        response = self.session.get(
            url,
            params=params,
            timeout=10
        )

        response.raise_for_status()

        result = response.json()

        candles = result["result"]

        if not candles:
            return pd.DataFrame()

        data = pd.DataFrame(candles)

        # Convert timestamp
        data["time"] = pd.to_datetime(
            data["time"],
            unit="s",
            utc=True
        )

        # Remove duplicate candles
        data = data.drop_duplicates(
            subset="time"
        )

        # Sort chronologically
        data = data.sort_values(
            "time"
        )

        # Reset index
        data = data.reset_index(
            drop=True
        )

        return data

    def get_product(self, symbol="BTCUSD"):

        # Get current product specifications from Delta Exchange.


        url = (
            f"{self.BASE_URL}"
            f"/v2/products/{symbol}"
        )

        response = self.session.get(
            url,
            timeout=10
        )

        response.raise_for_status()

        result = response.json()

        return result["result"]