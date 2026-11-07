from trading_bot.data.live_market_data import (
    LiveMarketData,
)

from trading_bot.features.indicators import (
    calculate_indicators,
)

from trading_bot.strategies.signal_engine import (
    generate_signals,
)


def get_latest_signal():
    """
    Fetch closed BTCUSD candles, calculate indicators,
    and generate the current strategy signal.

    This function does NOT place orders.
    """

    # ========================================================
    # GET MARKET DATA
    # ========================================================

    market_data = LiveMarketData()

    data = market_data.get_candles(
        symbol="BTCUSD",
        resolution="1h",
        candle_count=300,
    )

    # ========================================================
    # CALCULATE INDICATORS
    # ========================================================

    data = calculate_indicators(data)

    # ========================================================
    # GENERATE SIGNAL
    # ========================================================

    data = generate_signals(data)

    # ========================================================
    # GET LATEST CLOSED CANDLE
    # ========================================================

    latest = data.iloc[-1]

    return {
        "time": latest["time"],
        "close": float(latest["close"]),
        "ema_20": float(latest["ema_20"]),
        "ema_50": float(latest["ema_50"]),
        "ema_200": float(latest["ema_200"]),
        "rsi_14": float(latest["rsi_14"]),
        "atr_14": float(latest["atr_14"]),
        "adx": float(latest["adx"]),
        "signal": int(latest["signal"]),
    }


if __name__ == "__main__":

    result = get_latest_signal()

    print("=" * 50)
    print("LIVE SIGNAL — DRY RUN")
    print("=" * 50)

    print(f"\nCandle time: {result['time']}")
    print(f"Close:       {result['close']}")
    print(f"EMA20:       {result['ema_20']}")
    print(f"EMA50:       {result['ema_50']}")
    print(f"EMA200:      {result['ema_200']}")
    print(f"RSI14:       {result['rsi_14']}")
    print(f"ATR14:       {result['atr_14']}")
    print(f"ADX:         {result['adx']}")

    if result["signal"] == 1:
        signal_name = "LONG"
    elif result["signal"] == -1:
        signal_name = "SHORT"
    else:
        signal_name = "NO TRADE"

    print(f"\nSIGNAL: {signal_name}")

    print("\nDRY RUN — NO ORDER SENT")

    print("\n" + "=" * 50)