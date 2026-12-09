# NSE/BSE Trading Signals Dashboard

A live trading signals dashboard for NSE and BSE markets built with Streamlit and Angel One SmartAPI.

## Features

- **Technical signals** — RSI, MACD, Bollinger Bands, EMA, Supertrend
- **Price action patterns** — Hammer, Engulfing, Doji, Morning/Evening Star, Breakouts
- **Volume analysis** — Volume Spike, VWAP, OBV
- **F&O recommendations** — Futures and Options trade setups for NIFTY, BANKNIFTY, SENSEX and top stocks
- **Plain-English explanations** — Every signal explained in simple, actionable language
- **Angel One dark theme** — Clean trading terminal UI

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/mmanuramamurthy/trading-signals.git
cd trading-signals
```

### 2. Add credentials
```bash
cp .env.example .env
# Edit .env with your Angel One API key, client ID, password and TOTP secret
```

### 3. Run
```bash
bash run.sh
```
App opens at http://localhost:8501

## Demo Mode

To run without Angel One credentials (simulated data):
```
DEMO_MODE=true
```

## Supported Instruments

**Equities:** SENSEXBEES, NIFTYBEES, BANKBEES, RELIANCE, TCS, INFY, HDFC BANK, ICICI BANK, WIPRO, BAJFINANCE, TATAMOTORS

**F&O:** NIFTY, BANKNIFTY, SENSEX, RELIANCE, TCS, INFY, HDFCBANK, ICICIBANK
