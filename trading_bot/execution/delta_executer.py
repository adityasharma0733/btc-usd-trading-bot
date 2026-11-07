
import os
import time
import hmac
import hashlib
import json
from pathlib import Path

import requests
from dotenv import load_dotenv


# ============================================================
# LOAD ENVIRONMENT
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class DeltaExecutor:



    def __init__(self):

        self.api_key = os.getenv("DELTA_API_KEY")
        self.api_secret = os.getenv("DELTA_API_SECRET")
        self.base_url = os.getenv(
            "DELTA_BASE_URL",
            "https://cdn-ind.testnet.deltaex.org"
        )

        if not self.api_key:
            raise ValueError("DELTA_API_KEY is not set")

        if not self.api_secret:
            raise ValueError("DELTA_API_SECRET is not set")


    # ========================================================
    # AUTHENTICATION
    # ========================================================

    def _sign_request(
        self,
        method,
        path,
        query_string="",
        body=""
    ):

        timestamp = str(int(time.time()))

        message = (
            method
            + timestamp
            + path
            + query_string
            + body
        )

        signature = hmac.new(
            self.api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()

        headers = {
            "api-key": self.api_key,
            "timestamp": timestamp,
            "signature": signature,
            "User-Agent": "trading-bot1-demo",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        return headers

    # ========================================================
    # GENERIC REQUEST
    # ========================================================

    def request(
        self,
        method,
        path,
        params=None,
        body=None
    ):

        if params is None:
            params = {}

        if body is None:
            body = {}

        # ----------------------------------------------------
        # QUERY STRING
        # ----------------------------------------------------

        query_string = ""

        if params:

            query_string = "?" + "&".join(
                f"{key}={value}"
                for key, value in params.items()
            )

        # ----------------------------------------------------
        # REQUEST BODY
        # ----------------------------------------------------

        body_string = ""

        if body:

            body_string = json.dumps(
                body,
                separators=(",", ":")
            )

        # ----------------------------------------------------
        # SIGN REQUEST
        # ----------------------------------------------------

        headers = self._sign_request(
            method,
            path,
            query_string,
            body_string
        )

        # ----------------------------------------------------
        # SEND REQUEST
        # ----------------------------------------------------

        response = requests.request(
            method=method,
            url=self.base_url + path,
            params=params,
            headers=headers,
            data=body_string if body_string else None,
            timeout=10,
        )

        response.raise_for_status()

        return response.json()

    # ========================================================
    # PRODUCT
    # ========================================================

    def get_product(self, symbol="BTCUSD"):

        return self.request(
            "GET",
            f"/v2/products/{symbol}"
        )

    # ========================================================
    # WALLET
    # ========================================================

    def get_wallet_balances(self):

        return self.request(
            "GET",
            "/v2/wallet/balances"
        )
    # ========================================================
    # ACCOUNT EQUITY
    # ========================================================

    def get_account_equity(self):

        wallet = self.get_wallet_balances()

        meta = wallet.get("meta")

        if not isinstance(meta, dict):
            raise ValueError("Invalid wallet metadata")

        net_equity = meta.get("net_equity")

        if net_equity is None:
            raise ValueError(
                "net_equity is missing from wallet response"
            )

        equity = float(net_equity)

        if equity <= 0:
            raise ValueError(
                "Account equity must be greater than zero"
            )

        return equity

    # ========================================================
    # POSITION
    # ========================================================

    def get_position(self, product_id):

        return self.request(
            "GET",
            "/v2/positions",
            params={
                "product_id": product_id
            }
        )

    # ========================================================
    # TICKER
    # ========================================================

    def get_ticker(self, symbol="BTCUSD"):

        return self.request(
            "GET",
            f"/v2/tickers/{symbol}"
        )

    # ========================================================
    # PLACE ORDER
    # ========================================================

    def place_order(
        self,
        product_id,
        size,
        side,
        order_type="market_order",
        reduce_only=False,
        client_order_id=None,
    ):

        if product_id <= 0:
            raise ValueError(
                "Product ID must be greater than zero"
            )

        if size <= 0:
            raise ValueError(
                "Order size must be greater than zero"
            )

        if side not in ("buy", "sell"):
            raise ValueError(
                "Side must be 'buy' or 'sell'"
            )

        body = {
            "product_id": product_id,
            "size": int(size),
            "side": side,
            "order_type": order_type,
            "reduce_only": reduce_only,
        }

        if client_order_id is not None:
            body["client_order_id"] = client_order_id

        return self.request(
            "POST",
            "/v2/orders",
            body=body,
        )

    def place_bracket_order(
        self,
        product_id,
        stop_loss_price,
        take_profit_price,
        stop_trigger_method="mark_price",
    ):
        """
        Create an exchange-native bracket order.

        The bracket contains:
            - Stop loss
            - Take profit

        This method sends the bracket request.
        """

        if product_id <= 0:
            raise ValueError(
                "Product ID must be greater than zero"
            )

        if stop_loss_price <= 0:
            raise ValueError(
                "Stop loss price must be greater than zero"
            )

        if take_profit_price <= 0:
            raise ValueError(
                "Take profit price must be greater than zero"
            )

        if stop_trigger_method not in (
            "mark_price",
            "last_traded_price",
            "spot_price",
        ):
            raise ValueError(
                "Invalid stop trigger method"
            )

        body = {
            "product_id": product_id,
            "stop_loss_order": {
                "order_type": "market_order",
                "stop_price": str(
                    stop_loss_price
                ),
            },
            "take_profit_order": {
                "order_type": "market_order",
                "stop_price": str(
                    take_profit_price
                ),
            },
            "bracket_stop_trigger_method":
                stop_trigger_method,
        }

        return self.request(
            "POST",
            "/v2/orders/bracket",
            body=body,
        )
    def get_open_orders(self, product_id):
        """
        Get currently open orders for a product.

        This method is read-only.
        It does not create, modify, or cancel orders.
        """

        if product_id <= 0:
            raise ValueError(
                "Product ID must be greater than zero"
            )

        return self.request(
            "GET",
            "/v2/orders",
            params={
                "product_id": product_id,
                "state": "open",
            },
        )
    def get_order(self, order_id):
        """
        Get a specific order by ID.

        Read-only.
        Does not create, modify, or cancel anything.
        """

        if order_id <= 0:
            raise ValueError(
                "Order ID must be greater than zero"
            )

        return self.request(
            "GET",
            f"/v2/orders/{order_id}",
        )
    def cancel_order(
        self,
        order_id,
        product_id,
    ):
        """
        Cancel one specific open order.

        This method only cancels the exact order ID supplied.
        """

        if order_id <= 0:
            raise ValueError(
                "Order ID must be greater than zero"
            )

        if product_id <= 0:
            raise ValueError(
                "Product ID must be greater than zero"
            )

        body = {
            "id": int(order_id),
            "product_id": int(product_id),
        }

        return self.request(
            "DELETE",
            "/v2/orders",
            body=body,
        )