import pandas as pd
from dataclasses import dataclass
from typing import Literal

SignalType = Literal["BUY", "SELL", "NEUTRAL"]


@dataclass
class PatternSignal:
    name: str
    signal: SignalType
    description: str
    strength: int  # 1=weak, 2=moderate, 3=strong


def detect_hammer(df: pd.DataFrame) -> PatternSignal:
    c = df.iloc[-1]
    body = abs(c["close"] - c["open"])
    total = c["high"] - c["low"]
    if total == 0:
        return PatternSignal("Hammer", "NEUTRAL", "No range", 0)

    lower_shadow = min(c["close"], c["open"]) - c["low"]
    upper_shadow = c["high"] - max(c["close"], c["open"])

    if body / total < 0.3 and lower_shadow / total > 0.6 and upper_shadow < body:
        in_downtrend = c["close"] < df["close"].iloc[-6:-1].mean()
        strength = 3 if in_downtrend else 2
        return PatternSignal("Hammer", "BUY", "Bullish hammer — long lower shadow", strength)
    return PatternSignal("Hammer", "NEUTRAL", "No hammer", 0)


def detect_shooting_star(df: pd.DataFrame) -> PatternSignal:
    c = df.iloc[-1]
    body = abs(c["close"] - c["open"])
    total = c["high"] - c["low"]
    if total == 0:
        return PatternSignal("Shooting Star", "NEUTRAL", "No range", 0)

    upper_shadow = c["high"] - max(c["close"], c["open"])
    lower_shadow = min(c["close"], c["open"]) - c["low"]

    if body / total < 0.3 and upper_shadow / total > 0.6 and lower_shadow < body:
        in_uptrend = c["close"] > df["close"].iloc[-6:-1].mean()
        strength = 3 if in_uptrend else 2
        return PatternSignal("Shooting Star", "SELL", "Bearish shooting star — long upper shadow", strength)
    return PatternSignal("Shooting Star", "NEUTRAL", "No shooting star", 0)


def detect_engulfing(df: pd.DataFrame) -> PatternSignal:
    if len(df) < 2:
        return PatternSignal("Engulfing", "NEUTRAL", "Insufficient data", 0)

    curr, prev = df.iloc[-1], df.iloc[-2]
    curr_body = abs(curr["close"] - curr["open"])
    prev_body = abs(prev["close"] - prev["open"])

    # Bullish engulfing
    if (prev["close"] < prev["open"] and curr["close"] > curr["open"]
            and curr["open"] <= prev["close"] and curr["close"] >= prev["open"]
            and curr_body > prev_body):
        return PatternSignal("Engulfing", "BUY", "Bullish engulfing — reversal signal", 3)

    # Bearish engulfing
    if (prev["close"] > prev["open"] and curr["close"] < curr["open"]
            and curr["open"] >= prev["close"] and curr["close"] <= prev["open"]
            and curr_body > prev_body):
        return PatternSignal("Engulfing", "SELL", "Bearish engulfing — reversal signal", 3)

    return PatternSignal("Engulfing", "NEUTRAL", "No engulfing", 0)


def detect_doji(df: pd.DataFrame) -> PatternSignal:
    c = df.iloc[-1]
    body = abs(c["close"] - c["open"])
    total = c["high"] - c["low"]
    if total == 0:
        return PatternSignal("Doji", "NEUTRAL", "No range", 0)

    if body / total < 0.08:
        avg = df["close"].iloc[-6:-1].mean()
        if c["close"] > avg * 1.015:
            return PatternSignal("Doji", "SELL", "Doji at highs — potential reversal", 2)
        if c["close"] < avg * 0.985:
            return PatternSignal("Doji", "BUY", "Doji at lows — potential reversal", 2)
        return PatternSignal("Doji", "NEUTRAL", "Doji — indecision", 1)
    return PatternSignal("Doji", "NEUTRAL", "No doji", 0)


def detect_star_pattern(df: pd.DataFrame) -> PatternSignal:
    if len(df) < 3:
        return PatternSignal("Star Pattern", "NEUTRAL", "Insufficient data", 0)

    c1, c2, c3 = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    c1_body = abs(c1["close"] - c1["open"])
    c2_body = abs(c2["close"] - c2["open"])

    # Morning star: big red → small body → big green
    if (c1["close"] < c1["open"] and c2_body < c1_body * 0.3
            and c3["close"] > c3["open"]
            and c3["close"] > (c1["open"] + c1["close"]) / 2):
        return PatternSignal("Morning Star", "BUY", "Morning star — 3-candle bullish reversal", 3)

    # Evening star: big green → small body → big red
    if (c1["close"] > c1["open"] and c2_body < c1_body * 0.3
            and c3["close"] < c3["open"]
            and c3["close"] < (c1["open"] + c1["close"]) / 2):
        return PatternSignal("Evening Star", "SELL", "Evening star — 3-candle bearish reversal", 3)

    return PatternSignal("Star Pattern", "NEUTRAL", "No star pattern", 0)


def detect_breakout(df: pd.DataFrame, lookback: int = 20) -> PatternSignal:
    if len(df) < lookback + 2:
        return PatternSignal("Breakout", "NEUTRAL", "Insufficient data", 0)

    history = df.iloc[-lookback - 1:-1]
    resistance = history["high"].max()
    support = history["low"].min()
    curr = df.iloc[-1]
    avg_vol = history["volume"].mean()

    high_vol = curr["volume"] > avg_vol * 1.5

    if curr["close"] > resistance:
        strength = 3 if high_vol else 2
        return PatternSignal("Breakout", "BUY",
                             f"Broke resistance {resistance:.0f}" + (" on high volume" if high_vol else ""), strength)
    if curr["close"] < support:
        strength = 3 if high_vol else 2
        return PatternSignal("Breakdown", "SELL",
                             f"Broke support {support:.0f}" + (" on high volume" if high_vol else ""), strength)
    if curr["close"] > resistance * 0.985:
        return PatternSignal("S/R Zone", "NEUTRAL", f"Testing resistance at {resistance:.0f}", 1)
    if curr["close"] < support * 1.015:
        return PatternSignal("S/R Zone", "NEUTRAL", f"Testing support at {support:.0f}", 1)

    return PatternSignal("S/R Zone", "NEUTRAL", f"Support={support:.0f} | Resistance={resistance:.0f}", 0)


def detect_all_patterns(df: pd.DataFrame) -> list[PatternSignal]:
    patterns = [
        detect_hammer(df),
        detect_shooting_star(df),
        detect_engulfing(df),
        detect_doji(df),
        detect_star_pattern(df),
        detect_breakout(df),
    ]
    return [p for p in patterns if p.strength > 0]
