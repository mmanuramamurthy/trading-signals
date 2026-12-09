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

    if val < 30:
        return Signal("RSI", val, "BUY",
            f"RSI is {val:.0f} — stock is oversold (beaten down). Buyers often step in here. Good potential entry.")
    if val > 70:
        return Signal("RSI", val, "SELL",
            f"RSI is {val:.0f} — stock is overbought (overheated). Sellers may push it lower soon. Consider waiting for a dip.")
    if val < 45:
        return Signal("RSI", val, "BUY",
            f"RSI is {val:.0f} — leaning towards oversold. Selling pressure is fading. Cautiously bullish.")
    if val > 55:
        return Signal("RSI", val, "SELL",
            f"RSI is {val:.0f} — leaning towards overbought. Buying pressure may be tiring. Watch for reversal.")
    return Signal("RSI", val, "NEUTRAL",
        f"RSI is {val:.0f} — in the neutral zone (30–70). No clear edge either way. Wait for a stronger reading.")


def compute_macd(df: pd.DataFrame) -> Signal:
    macd, sig_line, hist = _macd(df["close"])
    curr_h = float(hist.iloc[-1])
    prev_h = float(hist.iloc[-2])
    val    = float(macd.iloc[-1])

    if curr_h > 0 and prev_h <= 0:
        return Signal("MACD", val, "BUY",
            f"MACD just crossed above its signal line — fresh bullish crossover. Momentum is turning up. Strong buy signal.")
    if curr_h < 0 and prev_h >= 0:
        return Signal("MACD", val, "SELL",
            f"MACD just crossed below its signal line — fresh bearish crossover. Momentum is turning down. Consider exiting longs.")
    if curr_h > 0:
        return Signal("MACD", val, "BUY",
            f"MACD is above its signal line — upward momentum is in play. Trend is bullish.")
    if curr_h < 0:
        return Signal("MACD", val, "SELL",
            f"MACD is below its signal line — downward momentum is in play. Trend is bearish.")
    return Signal("MACD", val, "NEUTRAL",
        f"MACD is flat near zero — no clear momentum. Market is indecisive. Wait for a crossover.")


def compute_bollinger(df: pd.DataFrame) -> Signal:
    upper, mid, lower = _bbands(df["close"])
    u = float(upper.iloc[-1])
    l = float(lower.iloc[-1])
    close = float(df["close"].iloc[-1])
    band  = u - l

    if band == 0:
        return Signal("Bollinger", 0.5, "NEUTRAL", "Bands are flat — very low volatility. Wait for a breakout.")

    pos = (close - l) / band

    if close <= l * 1.005:
        return Signal("Bollinger", pos, "BUY",
            f"Price is touching the lower band (₹{l:.1f}) — historically a support zone. Bounce likely. Good risk/reward to buy.")
    if close >= u * 0.995:
        return Signal("Bollinger", pos, "SELL",
            f"Price is touching the upper band (₹{u:.1f}) — historically a resistance zone. May pull back from here.")
    if pos < 0.35:
        return Signal("Bollinger", pos, "BUY",
            f"Price is in the lower half of the band — closer to support (₹{l:.1f}) than resistance. Bullish lean.")
    if pos > 0.65:
        return Signal("Bollinger", pos, "SELL",
            f"Price is in the upper half of the band — closer to resistance (₹{u:.1f}) than support. Bearish lean.")
    return Signal("Bollinger", pos, "NEUTRAL",
        f"Price is mid-band between ₹{l:.1f} and ₹{u:.1f} — no strong edge. Wait for price to approach a band.")


def compute_ema(df: pd.DataFrame) -> Signal:
    e9  = float(_ema(df["close"], 9).iloc[-1])
    e21 = float(_ema(df["close"], 21).iloc[-1])
    e50 = float(_ema(df["close"], 50).iloc[-1])
    close = float(df["close"].iloc[-1])
    ratio = close / e21

    if close > e9 > e21 > e50:
        return Signal("EMA", ratio, "BUY",
            f"Price is above all 3 moving averages (9, 21, 50-day) — textbook uptrend. Buy dips to EMA9 (₹{e9:.1f}).")
    if close < e9 < e21 < e50:
        return Signal("EMA", ratio, "SELL",
            f"Price is below all 3 moving averages (9, 21, 50-day) — textbook downtrend. Sell rallies to EMA9 (₹{e9:.1f}).")
    if close > e9 and close > e21:
        return Signal("EMA", ratio, "BUY",
            f"Price is above short-term averages (EMA9 ₹{e9:.1f}, EMA21 ₹{e21:.1f}) — short-term trend is up.")
    if close < e9 and close < e21:
        return Signal("EMA", ratio, "SELL",
            f"Price is below short-term averages (EMA9 ₹{e9:.1f}, EMA21 ₹{e21:.1f}) — short-term trend is down.")
    return Signal("EMA", ratio, "NEUTRAL",
        f"Moving averages are mixed — no clear trend direction. EMA9: ₹{e9:.1f}, EMA21: ₹{e21:.1f}, EMA50: ₹{e50:.1f}.")


def compute_supertrend(df: pd.DataFrame) -> Signal:
    if len(df) < 15:
        return Signal("Supertrend", 0, "NEUTRAL", "Not enough data to calculate yet.")
    direction = _supertrend(df)
    curr = int(direction.iloc[-1])
    prev = int(direction.iloc[-2])

    if curr == 1 and prev == -1:
        return Signal("Supertrend", curr, "BUY",
            "Supertrend just flipped GREEN — trend changed from bearish to bullish. This is a fresh buy signal. High confidence.")
    if curr == -1 and prev == 1:
        return Signal("Supertrend", curr, "SELL",
            "Supertrend just flipped RED — trend changed from bullish to bearish. This is a fresh sell signal. High confidence.")
    if curr == 1:
        return Signal("Supertrend", curr, "BUY",
            "Supertrend is GREEN — the stock is in an uptrend. Hold longs. Add on dips as long as it stays green.")
    return Signal("Supertrend", curr, "SELL",
        "Supertrend is RED — the stock is in a downtrend. Avoid buying. Wait for it to flip green before entering.")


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
