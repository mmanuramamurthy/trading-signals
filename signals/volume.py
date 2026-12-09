import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Literal

SignalType = Literal["BUY", "SELL", "NEUTRAL"]


@dataclass
class VolumeSignal:
    name: str
    value: float
    signal: SignalType
    description: str


def compute_volume_spike(df: pd.DataFrame, period: int = 20) -> VolumeSignal:
    avg = df["volume"].iloc[-period - 1:-1].mean()
    curr_vol = df["volume"].iloc[-1]
    ratio = curr_vol / avg if avg > 0 else 1.0
    up_day = df["close"].iloc[-1] > df["close"].iloc[-2]

    if ratio > 2.0:
        sig = "BUY" if up_day else "SELL"
        ctx = "strong buying" if up_day else "distribution/selling"
        return VolumeSignal("Volume", ratio, sig, f"Volume {ratio:.1f}x avg — {ctx}")
    if ratio > 1.5:
        sig = "BUY" if up_day else "SELL"
        ctx = "above-avg accumulation" if up_day else "above-avg selling"
        return VolumeSignal("Volume", ratio, sig, f"Volume {ratio:.1f}x avg — {ctx}")
    if ratio < 0.5:
        return VolumeSignal("Volume", ratio, "NEUTRAL", f"Low volume ({ratio:.1f}x) — weak conviction")
    sig = "BUY" if up_day else "SELL"
    return VolumeSignal("Volume", ratio, sig, f"Normal volume ({ratio:.1f}x avg)")


def compute_vwap(df: pd.DataFrame) -> VolumeSignal:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    vwap = (typical * df["volume"]).cumsum() / df["volume"].cumsum()

    curr = df["close"].iloc[-1]
    curr_vwap = vwap.iloc[-1]
    pct = (curr - curr_vwap) / curr_vwap * 100

    if pct > 2.0:
        return VolumeSignal("VWAP", curr_vwap, "SELL", f"Price {pct:.1f}% above VWAP — overextended")
    if pct < -2.0:
        return VolumeSignal("VWAP", curr_vwap, "BUY", f"Price {abs(pct):.1f}% below VWAP — potential value")
    if pct > 0:
        return VolumeSignal("VWAP", curr_vwap, "BUY", f"Price {pct:.1f}% above VWAP")
    return VolumeSignal("VWAP", curr_vwap, "SELL", f"Price {abs(pct):.1f}% below VWAP")


def compute_obv(df: pd.DataFrame, lookback: int = 10) -> VolumeSignal:
    """OBV divergence: OBV rising while price falling = smart money accumulating."""
    obv_vals = [0]
    for i in range(1, len(df)):
        if df["close"].iloc[i] > df["close"].iloc[i - 1]:
            obv_vals.append(obv_vals[-1] + df["volume"].iloc[i])
        elif df["close"].iloc[i] < df["close"].iloc[i - 1]:
            obv_vals.append(obv_vals[-1] - df["volume"].iloc[i])
        else:
            obv_vals.append(obv_vals[-1])

    obv = pd.Series(obv_vals, index=df.index)

    price_trend = df["close"].iloc[-1] - df["close"].iloc[-lookback - 1]
    obv_trend = obv.iloc[-1] - obv.iloc[-lookback - 1]

    curr_obv = float(obv.iloc[-1])

    if price_trend < 0 and obv_trend > 0:
        return VolumeSignal("OBV", curr_obv, "BUY", "Bullish divergence — smart money accumulating")
    if price_trend > 0 and obv_trend < 0:
        return VolumeSignal("OBV", curr_obv, "SELL", "Bearish divergence — distribution at highs")
    if obv_trend > 0:
        return VolumeSignal("OBV", curr_obv, "BUY", "OBV trending up — volume confirms rally")
    return VolumeSignal("OBV", curr_obv, "SELL", "OBV trending down — volume confirms decline")


def compute_all_volume_signals(df: pd.DataFrame) -> list[VolumeSignal]:
    if len(df) < 25:
        return []
    return [
        compute_volume_spike(df),
        compute_vwap(df),
        compute_obv(df),
    ]
