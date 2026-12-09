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
        if up_day:
            return VolumeSignal("Volume Spike", ratio, "BUY",
                f"Volume is {ratio:.1f}× the 20-day average on an up day — institutions are buying heavily. Strong move with conviction.")
        return VolumeSignal("Volume Spike", ratio, "SELL",
            f"Volume is {ratio:.1f}× average on a down day — heavy selling / distribution. Professionals may be exiting.")
    if ratio > 1.5:
        if up_day:
            return VolumeSignal("Volume Spike", ratio, "BUY",
                f"Volume is {ratio:.1f}× average on an up day — above-normal buying interest. Move is supported.")
        return VolumeSignal("Volume Spike", ratio, "SELL",
            f"Volume is {ratio:.1f}× average on a down day — above-normal selling pressure. Be cautious.")
    if ratio < 0.5:
        return VolumeSignal("Volume Spike", ratio, "NEUTRAL",
            f"Volume is very low ({ratio:.1f}× average) — few participants. Don't trust this move; wait for volume confirmation.")
    if up_day:
        return VolumeSignal("Volume Spike", ratio, "BUY",
            f"Normal volume ({ratio:.1f}× average) on an up day — routine buying, nothing exceptional.")
    return VolumeSignal("Volume Spike", ratio, "SELL",
        f"Normal volume ({ratio:.1f}× average) on a down day — routine selling, nothing alarming.")


def compute_vwap(df: pd.DataFrame) -> VolumeSignal:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    vwap = (typical * df["volume"]).cumsum() / df["volume"].cumsum()

    curr = df["close"].iloc[-1]
    curr_vwap = vwap.iloc[-1]
    pct = (curr - curr_vwap) / curr_vwap * 100

    if pct > 2.0:
        return VolumeSignal("VWAP", curr_vwap, "SELL",
            f"Price is {pct:.1f}% above VWAP (₹{curr_vwap:.1f}) — stretched too far. Likely to pull back to VWAP. Avoid chasing.")
    if pct < -2.0:
        return VolumeSignal("VWAP", curr_vwap, "BUY",
            f"Price is {abs(pct):.1f}% below VWAP (₹{curr_vwap:.1f}) — trading at a discount. VWAP is resistance above.")
    if pct > 0:
        return VolumeSignal("VWAP", curr_vwap, "BUY",
            f"Price is {pct:.1f}% above VWAP (₹{curr_vwap:.1f}) — bulls in control intraday. VWAP is nearby support.")
    return VolumeSignal("VWAP", curr_vwap, "SELL",
        f"Price is {abs(pct):.1f}% below VWAP (₹{curr_vwap:.1f}) — bears in control intraday. VWAP is nearby resistance.")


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
        return VolumeSignal("OBV", curr_obv, "BUY",
            "Price is falling but volume is rising — smart money is quietly buying the dip (hidden accumulation). Bullish divergence.")
    if price_trend > 0 and obv_trend < 0:
        return VolumeSignal("OBV", curr_obv, "SELL",
            "Price is rising but volume is falling — rally is losing participation (distribution at highs). Bearish divergence. Be careful.")
    if obv_trend > 0:
        return VolumeSignal("OBV", curr_obv, "BUY",
            "Volume is flowing into the stock (OBV rising) — confirms the uptrend is genuine. Buyers are in control.")
    return VolumeSignal("OBV", curr_obv, "SELL",
        "Volume is flowing out of the stock (OBV falling) — confirms the downtrend. Sellers are in control.")


def compute_all_volume_signals(df: pd.DataFrame) -> list[VolumeSignal]:
    if len(df) < 25:
        return []
    return [
        compute_volume_spike(df),
        compute_vwap(df),
        compute_obv(df),
    ]
