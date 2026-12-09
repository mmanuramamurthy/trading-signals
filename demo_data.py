"""Generate realistic OHLCV demo data for testing without an API key."""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta


def generate_ohlcv(symbol: str, interval: str, days: int) -> pd.DataFrame:
    np.random.seed(hash(symbol) % (2**31))

    base_prices = {
        "SENSEXBEES": 975, "NIFTY 50": 24500, "BANKNIFTY": 52000, "RELIANCE": 2800,
        "TCS": 4100, "INFY": 1850, "HDFC BANK": 1700, "ICICI BANK": 1200,
        "WIPRO": 580, "BAJFINANCE": 7200, "TATAMOTORS": 850,
    }
    price = base_prices.get(symbol, 1000)
    vol_base = 1_000_000

    candles_per_day = {
        "ONE_MINUTE": 375, "FIVE_MINUTE": 75, "FIFTEEN_MINUTE": 25,
        "THIRTY_MINUTE": 13, "ONE_HOUR": 7, "ONE_DAY": 1,
        "ONE_WEEK": 1, "ONE_MONTH": 1,
    }
    n_candles = days * candles_per_day.get(interval, 1)
    n_candles = min(n_candles, 500)  # cap for readability

    # Random walk with slight upward drift
    pct_changes = np.random.normal(0.0003, 0.012, n_candles)
    closes = [price]
    for pc in pct_changes:
        closes.append(closes[-1] * (1 + pc))

    closes = np.array(closes[1:])
    highs = closes * (1 + abs(np.random.normal(0.003, 0.004, n_candles)))
    lows = closes * (1 - abs(np.random.normal(0.003, 0.004, n_candles)))
    opens = np.roll(closes, 1)
    opens[0] = closes[0] * 0.998

    # Volumes spike on big moves
    vol_mult = 1 + abs(pct_changes) * 20
    volumes = (vol_base * vol_mult * np.random.uniform(0.5, 1.5, n_candles)).astype(int)

    end = datetime.now()
    if interval == "ONE_DAY":
        timestamps = [end - timedelta(days=n_candles - i) for i in range(n_candles)]
    elif interval == "ONE_WEEK":
        timestamps = [end - timedelta(weeks=n_candles - i) for i in range(n_candles)]
    else:
        minutes_per = {"FIVE_MINUTE": 5, "FIFTEEN_MINUTE": 15, "THIRTY_MINUTE": 30,
                       "ONE_HOUR": 60, "ONE_MINUTE": 1}.get(interval, 15)
        timestamps = [end - timedelta(minutes=(n_candles - i) * minutes_per)
                      for i in range(n_candles)]

    df = pd.DataFrame({
        "timestamp": timestamps,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes,
    })
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df.set_index("timestamp", inplace=True)
    return df
