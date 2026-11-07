# BTCUSD Trading Bot

A modular Python-based BTCUSD trading research and execution system built around Delta Exchange India.

The project combines historical market-data processing, technical indicators, strategy development, backtesting, risk management, and exchange execution.

> **Disclaimer:** Educational and research purposes only. This project is not financial advice. Cryptocurrency and leveraged derivatives trading involve substantial financial risk.

## Features

- Historical BTCUSD market-data processing
- EMA, RSI, ADX and ATR technical indicators
- Trend-based signal generation
- Market-regime analysis
- Historical backtesting with chronological 70/30 train/test split
- Position sizing and risk management
- Stop-loss and reward-to-risk calculations
- Funding-payment calculations
- Delta Exchange API integration
- Order management and position reconciliation

## Architecture

```text
trading_bot/
├── backtesting/    # Backtesting and strategy analysis
├── config/         # Strategy configuration
├── data/           # Market data and exchange clients
├── execution/      # Order and position management
├── features/       # Technical indicators
├── risk/           # Risk management
├── strategies/     # Signals and market regimes
└── utils/          # Utilities
## Technology Stack

- Python
- NumPy
- Pandas
- Requests
- Python Dotenv
- Technical Analysis (ta)
- Delta Exchange API

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/adityasharma0733/btc-trading-bot.git
cd btc-trading-bot

## Backtesting Results

Out-of-sample evaluation:

| Metric | Result |
|---|---:|
| Initial capital | $1,000 |
| Final capital | $580.54 |
| Net return | -41.95% |
| Completed trades | 235 |
| Win rate | 25.11% |
| Profit factor | 0.69 |
| Maximum drawdown | -55.94% |
| Total trading fees | $271.93 |

These results show that the current strategy configuration is unprofitable in this test period.

Funding was disabled during this run. Results are historical simulations and do not predict future performance.

## Execution Safety

- Use TESTNET credentials only.
- Never commit API keys or secrets.
- Some scripts can place, cancel or close exchange orders.
- Review execution code before running it.
- Do not use production funds.

## Development Status

This is an evolving engineering project. Individual tests and demo workflows require validation.

## Future Improvements

- Improve entry and exit conditions.
- Investigate short-side strategy losses.
- Evaluate transaction costs.
- Perform walk-forward validation.
- Improve automated testing.
- Improve execution monitoring.

## Author

**Aditya Sharma**

Backend Developer | Python | Fintech

GitHub: [adityasharma0733](https://github.com/adityasharma0733)
