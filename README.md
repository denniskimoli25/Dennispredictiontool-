# Deriv Prediction Tool

A small Python starter that reads Deriv candle data, reports moving-average
crossover signals, and can optionally place Rise/Fall contracts. It is an
educational example, not a reliable market predictor or financial advice.
Signals and backtest results do not guarantee future outcomes.

## Requirements

- Python 3.11+
- A Deriv application ID
- A Deriv API token only if you want to authorize an account

Create an application ID and token in your Deriv account. Keep the token
private: do not commit it, share it, or put it in source code.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `DERIV_APP_ID` in `.env`. For signal-only mode, leave `DERIV_API_TOKEN`
blank. Then run:

```bash
python -m deriv_prediction_tool
```

The default symbol is `R_100`; set `DERIV_SYMBOL` to an instrument available
to your Deriv account. The strategy emits a signal only when the fast moving
average crosses the slow moving average, and ignores the still-forming candle.

## Demo trading

First use a demo API token and confirm it is a virtual account:

```dotenv
DERIV_API_TOKEN=your_demo_token
DERIV_ACCOUNT_MODE=demo
ENABLE_TRADING=true
```

Demo trading is still disabled unless `ENABLE_TRADING=true`. Check the
instrument, contract duration, stake, and daily limits before enabling it.
State and daily risk totals are saved to `data/daily_state.json`.

## Live trading

Live trading is **off by default**. The program refuses to start live trading
unless all of these are explicitly set:

```dotenv
DERIV_API_TOKEN=your_real_account_token
DERIV_ACCOUNT_MODE=real
ENABLE_TRADING=true
ALLOW_REAL_TRADING=I_ACCEPT_THE_RISK
```

The API authorization response is checked against the selected account mode.
Each trade uses a fixed stake capped by `MAX_STAKE`; the process also stops
opening trades when `MAX_DAILY_TRADES` or `MAX_DAILY_LOSS` is reached. These
limits are not a guarantee against losses, outages, slippage, or API errors.
Do not use money you cannot afford to lose.

## Configuration

See `.env.example` for all supported settings. `FAST_WINDOW` must be smaller
than `SLOW_WINDOW`. The current strategy is a basic SMA crossover, not a
trained or validated predictive model. Validate it on historical data and a
demo account before considering any real-money use.

## Tests

```bash
python -m unittest discover -s tests -v
```
