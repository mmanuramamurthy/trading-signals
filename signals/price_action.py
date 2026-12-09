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
        desc = ("Hammer formed after a downtrend — sellers pushed price down but buyers recovered it strongly. High-probability reversal signal. Look to buy."
                if in_downtrend else
                "Hammer pattern — buyers recovered a sharp intraday dip. Bullish, but more reliable if it appears after a decline.")
        return PatternSignal("Hammer", "BUY", desc, strength)
    return PatternSignal("Hammer", "NEUTRAL", "No hammer pattern on this candle.", 0)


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
        desc = ("Shooting Star after an uptrend — buyers tried to push higher but sellers slammed it back down. Strong reversal warning. Consider exiting longs."
                if in_uptrend else
                "Shooting Star pattern — sellers rejected a rally hard. Bearish signal, more reliable at the top of an uptrend.")
        return PatternSignal("Shooting Star", "SELL", desc, strength)
    return PatternSignal("Shooting Star", "NEUTRAL", "No shooting star pattern on this candle.", 0)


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
        return PatternSignal("Bullish Engulfing", "BUY",
            "A large green candle has completely swallowed the previous red candle — buyers overpowered sellers decisively. One of the strongest reversal signals. Good entry on the next candle.", 3)

    # Bearish engulfing
    if (prev["close"] > prev["open"] and curr["close"] < curr["open"]
            and curr["open"] >= prev["close"] and curr["close"] <= prev["open"]
            and curr_body > prev_body):
        return PatternSignal("Bearish Engulfing", "SELL",
            "A large red candle has completely swallowed the previous green candle — sellers overpowered buyers decisively. Strong reversal warning. Exit longs / consider shorting.", 3)

    return PatternSignal("Engulfing", "NEUTRAL", "No engulfing pattern detected.", 0)


def detect_doji(df: pd.DataFrame) -> PatternSignal:
    c = df.iloc[-1]
    body = abs(c["close"] - c["open"])
    total = c["high"] - c["low"]
    if total == 0:
        return PatternSignal("Doji", "NEUTRAL", "No range", 0)

    if body / total < 0.08:
        avg = df["close"].iloc[-6:-1].mean()
        if c["close"] > avg * 1.015:
            return PatternSignal("Doji", "SELL",
                "Doji at the top of a rally — buyers and sellers are equally matched after a move up. This indecision often precedes a pullback. Consider taking some profit.", 2)
        if c["close"] < avg * 0.985:
            return PatternSignal("Doji", "BUY",
                "Doji at the bottom of a decline — buyers and sellers are equally matched after a move down. Selling may be exhausted. Watch for a bounce on the next candle.", 2)
        return PatternSignal("Doji", "NEUTRAL",
            "Doji candle — open and close are almost equal, showing market indecision. Wait for the next candle to confirm direction before trading.", 1)
    return PatternSignal("Doji", "NEUTRAL", "No doji pattern on this candle.", 0)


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
        return PatternSignal("Morning Star", "BUY",
            "3-candle reversal: big red candle → small indecision candle → big green candle. Sellers ran out of steam and buyers took over. High-reliability bottom reversal. Buy on confirmation.", 3)

    # Evening star: big green → small body → big red
    if (c1["close"] > c1["open"] and c2_body < c1_body * 0.3
            and c3["close"] < c3["open"]
            and c3["close"] < (c1["open"] + c1["close"]) / 2):
        return PatternSignal("Evening Star", "SELL",
            "3-candle reversal: big green candle → small indecision candle → big red candle. Buyers ran out of steam and sellers took over. High-reliability top reversal. Exit longs.", 3)

    return PatternSignal("Star Pattern", "NEUTRAL", "No star pattern detected.", 0)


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
        vol_note = " with high volume — very reliable." if high_vol else " but on average volume — watch for a pullback retest."
        return PatternSignal("Breakout", "BUY",
            f"Price broke above {resistance:.0f} (20-day high){vol_note} Breakouts from consolidation often lead to strong moves. Enter on the breakout or retest.", strength)
    if curr["close"] < support:
        strength = 3 if high_vol else 2
        vol_note = " with high volume — very reliable." if high_vol else " but on average volume — may recover."
        return PatternSignal("Breakdown", "SELL",
            f"Price broke below {support:.0f} (20-day low){vol_note} Breakdowns can accelerate quickly. Avoid holding longs; set tight stop losses.", strength)
    if curr["close"] > resistance * 0.985:
        return PatternSignal("Near Resistance", "NEUTRAL",
            f"Price is approaching the resistance zone at ₹{resistance:.0f}. If it breaks above with strong volume, it's a buy. If it gets rejected, consider selling.", 1)
    if curr["close"] < support * 1.015:
        return PatternSignal("Near Support", "NEUTRAL",
            f"Price is testing the support zone at ₹{support:.0f}. If it holds and bounces, it's a buy. If it breaks below, expect further decline.", 1)

    return PatternSignal("S/R Zone", "NEUTRAL",
        f"Price is in the middle of its range. Support at ₹{support:.0f}, resistance at ₹{resistance:.0f}. No edge until it approaches either level.", 0)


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
