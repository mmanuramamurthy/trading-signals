import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Literal

SignalType = Literal["BUY", "SELL", "NEUTRAL"]


@dataclass
class Signal:
    name: str
    value: float
    signal: SignalType
    description: str


# ── pure-pandas implementations (no external TA lib needed in signals/volume) ─

def _ema(series: pd.Series, n: int) -> pd.Series:
    return series.ewm(span=n, adjust=False).mean()


def _rsi(series: pd.Series, n: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(com=n - 1, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(com=n - 1, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def _bbands(series: pd.Series, n: int = 20, std: float = 2.0):
    mid   = series.rolling(n).mean()
    sigma = series.rolling(n).std()
    return mid + std * sigma, mid, mid - std * sigma  # upper, mid, lower


def _macd(series: pd.Series):
    fast = _ema(series, 12)
    slow = _ema(series, 26)
    macd = fast - slow
    signal = _ema(macd, 9)
    return macd, signal, macd - signal


def _supertrend(df: pd.DataFrame, length: int = 10, mult: float = 3.0) -> pd.Series:
    hl2 = (df["high"] + df["low"]) / 2
    atr = (df["high"] - df["low"]).rolling(length).mean()
    upper = hl2 + mult * atr
    lower = hl2 - mult * atr

    direction = pd.Series(1, index=df.index)
    final_upper = upper.copy()
    final_lower = lower.copy()

    for i in range(1, len(df)):
        # upper band
        if upper.iloc[i] < final_upper.iloc[i - 1] or df["close"].iloc[i - 1] > final_upper.iloc[i - 1]:
            final_upper.iloc[i] = upper.iloc[i]
        else:
            final_upper.iloc[i] = final_upper.iloc[i - 1]
        # lower band
        if lower.iloc[i] > final_lower.iloc[i - 1] or df["close"].iloc[i - 1] < final_lower.iloc[i - 1]:
            final_lower.iloc[i] = lower.iloc[i]
        else:
            final_lower.iloc[i] = final_lower.iloc[i - 1]
        # direction
        if direction.iloc[i - 1] == -1 and df["close"].iloc[i] > final_upper.iloc[i]:
            direction.iloc[i] = 1
        elif direction.iloc[i - 1] == 1 and df["close"].iloc[i] < final_lower.iloc[i]:
            direction.iloc[i] = -1
        else:
            direction.iloc[i] = direction.iloc[i - 1]

    return direction


# ── signal functions ──────────────────────────────────────────────────────────

def compute_rsi(df: pd.DataFrame, period: int = 14) -> Signal:
    rsi = _rsi(df["close"], period)
    val = float(rsi.iloc[-1])

    if val < 30:   return Signal("RSI", val, "BUY",     f"Oversold (RSI={val:.1f})")
    if val > 70:   return Signal("RSI", val, "SELL",    f"Overbought (RSI={val:.1f})")
    if val < 45:   return Signal("RSI", val, "BUY",     f"Leaning oversold (RSI={val:.1f})")
    if val > 55:   return Signal("RSI", val, "SELL",    f"Leaning overbought (RSI={val:.1f})")
    return          Signal("RSI", val, "NEUTRAL", f"Mid-zone (RSI={val:.1f})")


def compute_macd(df: pd.DataFrame) -> Signal:
    macd, sig_line, hist = _macd(df["close"])
    curr_h = hist.iloc[-1]
    prev_h = hist.iloc[-2]
    val    = float(macd.iloc[-1])

    if curr_h > 0 and prev_h <= 0:  return Signal("MACD", val, "BUY",     f"Bullish crossover (MACD={val:.2f})")
    if curr_h < 0 and prev_h >= 0:  return Signal("MACD", val, "SELL",    f"Bearish crossover (MACD={val:.2f})")
    if curr_h > 0:                   return Signal("MACD", val, "BUY",     f"MACD above signal ({val:.2f})")
    if curr_h < 0:                   return Signal("MACD", val, "SELL",    f"MACD below signal ({val:.2f})")
    return                            Signal("MACD", val, "NEUTRAL", f"At zero ({val:.2f})")


def compute_bollinger(df: pd.DataFrame) -> Signal:
    upper, mid, lower = _bbands(df["close"])
    u = float(upper.iloc[-1])
    l = float(lower.iloc[-1])
    close = float(df["close"].iloc[-1])
    band  = u - l

    if band == 0:
        return Signal("Bollinger", 0.5, "NEUTRAL", "No bandwidth")

    pos = (close - l) / band

    if close <= l * 1.005:  return Signal("Bollinger", pos, "BUY",     f"At lower band (pos={pos:.1%})")
    if close >= u * 0.995:  return Signal("Bollinger", pos, "SELL",    f"At upper band (pos={pos:.1%})")
    if pos < 0.35:           return Signal("Bollinger", pos, "BUY",     f"Near lower band (pos={pos:.1%})")
    if pos > 0.65:           return Signal("Bollinger", pos, "SELL",    f"Near upper band (pos={pos:.1%})")
    return                    Signal("Bollinger", pos, "NEUTRAL", f"Mid-band (pos={pos:.1%})")


def compute_ema(df: pd.DataFrame) -> Signal:
    e9  = float(_ema(df["close"], 9).iloc[-1])
    e21 = float(_ema(df["close"], 21).iloc[-1])
    e50 = float(_ema(df["close"], 50).iloc[-1])
    close = float(df["close"].iloc[-1])
    ratio = close / e21

    if close > e9 > e21 > e50:    return Signal("EMA", ratio, "BUY",     "Full bullish stack (9>21>50)")
    if close < e9 < e21 < e50:    return Signal("EMA", ratio, "SELL",    "Full bearish stack (9<21<50)")
    if close > e9 and close > e21: return Signal("EMA", ratio, "BUY",     "Price above EMA9 & EMA21")
    if close < e9 and close < e21: return Signal("EMA", ratio, "SELL",    "Price below EMA9 & EMA21")
    return                          Signal("EMA", ratio, "NEUTRAL", "Mixed EMA alignment")


def compute_supertrend(df: pd.DataFrame) -> Signal:
    if len(df) < 15:
        return Signal("Supertrend", 0, "NEUTRAL", "Insufficient data")
    direction = _supertrend(df)
    curr = int(direction.iloc[-1])
    prev = int(direction.iloc[-2])

    if curr == 1 and prev == -1:  return Signal("Supertrend", curr, "BUY",     "Just turned bullish (fresh)")
    if curr == -1 and prev == 1:  return Signal("Supertrend", curr, "SELL",    "Just turned bearish (fresh)")
    if curr == 1:                  return Signal("Supertrend", curr, "BUY",     "Bullish trend")
    return                          Signal("Supertrend", curr, "SELL",    "Bearish trend")


def compute_all_technical_signals(df: pd.DataFrame) -> list[Signal]:
    if len(df) < 50:
        return []
    return [
        compute_rsi(df),
        compute_macd(df),
        compute_bollinger(df),
        compute_ema(df),
        compute_supertrend(df),
    ]
