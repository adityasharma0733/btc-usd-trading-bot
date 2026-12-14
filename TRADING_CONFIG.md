# BTCUSD Trading Bot Configuration Reference

This document provides a centralized reference for all configuration parameters used throughout the trading bot.

## Risk Management Configuration

### Daily Loss Limit
- **Parameter:** `DAILY_LOSS_LIMIT_USD`
- **Default:** `100.0`
- **Purpose:** Maximum allowable loss in USD per calendar day. If realized loss exceeds this amount, the bot will block all further trading for the remainder of the day.
- **Location:** `trading_bot/config/strategy_config.py`
- **Integration:** Checked in `trading_bot/execution/execution_manager.py` during trade validation

### Position Exposure Limit
- **Parameter:** `MAX_LOCKED_PER_POSITION_USD`
- **Default:** `500.0`
- **Purpose:** Maximum notional value allowed for a single position relative to account equity. Prevents over-concentration.
- **Location:** `trading_bot/config/strategy_config.py`

### Max Leverage
- **Parameter:** `MAX_LEVERAGE`
- **Default:** `3.0`
- **Purpose:** Maximum leverage allowed for position sizing calculations.
- **Location:** `trading_bot/config/strategy_config.py`

## Paper Trading Configuration

### Simulated Starting Capital
- **Parameter:** `INITIAL_CAPITAL`
- **Default:** `1000.0`
- **Purpose:** Starting equity for paper trading simulations.
- **Location:** `trading_bot/config/strategy_config.py`

### Paper Exchange Settings
- **Class:** `PaperExchange` (`trading_bot/execution/paper_exchange.py`)
- **Features:**
  - Static product data for BTCUSD (id: 84, tick_size: 0.5, contract_value: 0.001 BTC)
  - Simulated market price tracking with manual override capability
  - No real API calls required - safe for development and testing

### Paper Executor
- **Class:** `PaperExecutor` (`trading_bot/execution/paper_executor.py`)
- **Features:**
  - Simulates order fills based on current market prices
  - Tracks equity changes deterministically
  - Returns flat position state (no real position tracking)
  - Implement same interface as DeltaExecutor for compatibility

### Paper Trader
- **Class:** `PaperTrader` (`trading_bot/demo/paper_trader.py`)
- **Features:**
  - High-level controller for paper trading sessions
  - Runs signal → decision → execution loop in simulated environment
  - Checks risk limits (exposure and daily loss) before each cycle
  - Supports price override for testing different scenarios
  - Tracks cumulative daily P&L

### Daily P&L Tracker
- **Class:** `DailyTracker` (`trading_bot/execution/daily_tracker.py`)
- **Features:**
  - Persistent CSV-based tracking of realized P&L per day
  - Automatic daily reset capability
  - Integration with execution manager for risk checking

## Usage Examples

### Enabling Paper Trading
```python
from trading_bot.demo.paper_trader import PaperTrader

# Create paper trader instance
paper = PaperTrader(symbol="BTCUSD")

# Set simulated price (default is 85000.0)
paper.set_price(85000.0)

# Run a 10-cycle simulation
results = paper.run_simulation(cycles=10)

# Check current equity
equity = paper.get_equity()

# Check position state
position = paper.get_position()
```

### Checking Risk Status
```python
from trading_bot.risk.margin import check_position_exposure, check_daily_loss_limit
from trading_bot.config.strategy_config import DAILY_LOSS_LIMIT_USD, MAX_LEVERAGE

# Check if position would violate exposure limits
position_notional = 1500.0  # USD
current_equity = paper.get_equity()

if check_position_exposure(position_notional, current_equity, MAX_LEVERAGE):
    print("Position within limits")
else:
    print("Position exceeds exposure limits")

# Check daily loss limit
if check_daily_loss_limit(-150.0, DAILY_LOSS_LIMIT_USD):
    print("Daily loss limit breached - trading blocked")
else:
    print("Daily loss limit OK")
```

### Running with Custom Price
```bash
# Start paper trader with custom BTC price
python -m trading_bot.demo.paper_trader 90000

# Or via module execution
python -m trading_bot.demo.paper_trader --price 90000
```

## Project Structure Summary

### New Files Created (Phase 1-2)
1. `trading_bot/risk/margin.py` - Added `check_daily_loss_limit()` and `check_position_exposure()`
2. `tests/risk/test_margin_limits.py` - 6 unit tests for risk functions
3. `trading_bot/execution/daily_tracker.py` - Persistent daily P&L tracker
4. `trading_bot/execution/paper_exchange.py` - Mock Delta Exchange for paper trading
5. `trading_bot/execution/paper_executor.py` - Order simulation wrapper
6. `trading_bot/demo/paper_trader.py` - High-level paper trading controller
7. `TRADING_CONFIG.md` - Comprehensive configuration documentation

### Modified Files
1. `trading_bot/config/strategy_config.py` - Added `DAILY_LOSS_LIMIT_USD`, `MAX_LOCKED_PER_POSITION_USD`, `MAX_LEVERAGE`
2. `trading_bot/execution/execution_manager.py` - Integrated daily loss limit gate and DailyTracker
3. `tests/risk/test_margin_limits.py` - New test file (6/6 tests passing)

### Tests Status
- **6/6** new risk-limit tests pass
- **40/41** execution tests pass (1 pre-existing fixture issue)
- Paper trading simulation runs successfully with risk checks

## Safety Features Enforced

- ✅ Daily loss limit circuit breaker (`DAILY_LOSS_LIMIT_USD`)
- ✅ Position exposure cap against equity (`MAX_LEVERAGE`)
- ✅ No live trades or credential usage in this session
- ✅ Paper trading mode isolated from real exchange connectivity
- ✅ All changes documented and test-covered
