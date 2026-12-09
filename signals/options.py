from dataclasses import dataclass
from typing import Literal, Optional

SignalType = Literal["BUY", "SELL", "NEUTRAL"]


@dataclass
class OptionsSignal:
    name: str
    value: float
    signal: SignalType
    description: str


def compute_pcr(options_data: list) -> Optional[OptionsSignal]:
    """Put-Call Ratio: >1.3 = excessive puts = bullish contrarian, <0.7 = bearish contrarian."""
    try:
        call_oi = sum(i.get("openInterest", 0) for i in options_data if i.get("optionType") == "CE")
        put_oi = sum(i.get("openInterest", 0) for i in options_data if i.get("optionType") == "PE")

        if call_oi == 0:
            return None

        pcr = put_oi / call_oi

        if pcr > 1.3:
            return OptionsSignal("PCR", pcr, "BUY", f"PCR={pcr:.2f} - Excessive puts, bullish contrarian")
        if pcr < 0.7:
            return OptionsSignal("PCR", pcr, "SELL", f"PCR={pcr:.2f} - Excessive calls, bearish contrarian")
        return OptionsSignal("PCR", pcr, "NEUTRAL", f"PCR={pcr:.2f} - Balanced put/call ratio")
    except Exception:
        return None


def compute_max_pain(options_data: list, spot_price: float) -> Optional[OptionsSignal]:
    """
    Max pain = strike where total intrinsic value for all option buyers is minimized.
    Price tends to gravitate toward max pain at expiry.
    """
    try:
        strikes: dict[float, dict] = {}
        for item in options_data:
            strike = float(item.get("strikePrice", 0))
            oi = item.get("openInterest", 0)
            opt_type = item.get("optionType", "")
            if strike not in strikes:
                strikes[strike] = {"CE": 0, "PE": 0}
            strikes[strike][opt_type] = oi

        if len(strikes) < 3:
            return None

        min_pain = float("inf")
        max_pain_strike = spot_price

        for expiry in sorted(strikes.keys()):
            pain = 0
            for s, ois in strikes.items():
                if expiry > s:
                    pain += ois["CE"] * (expiry - s)
                if expiry < s:
                    pain += ois["PE"] * (s - expiry)
            if pain < min_pain:
                min_pain = pain
                max_pain_strike = expiry

        diff_pct = (spot_price - max_pain_strike) / max_pain_strike * 100

        if abs(diff_pct) < 1:
            return OptionsSignal("Max Pain", max_pain_strike, "NEUTRAL",
                                 f"Max Pain={max_pain_strike:.0f} (spot at max pain)")
        if diff_pct < -1.5:
            return OptionsSignal("Max Pain", max_pain_strike, "BUY",
                                 f"Max Pain={max_pain_strike:.0f} (spot {abs(diff_pct):.1f}% below — gravity up)")
        return OptionsSignal("Max Pain", max_pain_strike, "SELL",
                             f"Max Pain={max_pain_strike:.0f} (spot {diff_pct:.1f}% above — gravity down)")
    except Exception:
        return None


def compute_oi_walls(options_data: list, spot_price: float) -> Optional[OptionsSignal]:
    """
    Highest call OI strike = resistance wall.
    Highest put OI strike = support wall.
    """
    try:
        call_oi: dict[float, int] = {}
        put_oi: dict[float, int] = {}

        for item in options_data:
            strike = float(item.get("strikePrice", 0))
            oi = item.get("openInterest", 0)
            if item.get("optionType") == "CE":
                call_oi[strike] = oi
            elif item.get("optionType") == "PE":
                put_oi[strike] = oi

        if not call_oi or not put_oi:
            return None

        resistance = max(call_oi, key=call_oi.get)
        support = max(put_oi, key=put_oi.get)

        to_resistance = abs(resistance - spot_price)
        to_support = abs(support - spot_price)

        if spot_price < support:
            return OptionsSignal("OI Walls", support, "BUY",
                                 f"Below put wall (support={support:.0f}), call wall={resistance:.0f}")
        if spot_price > resistance:
            return OptionsSignal("OI Walls", resistance, "SELL",
                                 f"Above call wall (resistance={resistance:.0f}), momentum but stretched")
        if to_resistance < to_support:
            return OptionsSignal("OI Walls", resistance, "SELL",
                                 f"Closer to call wall resistance at {resistance:.0f}")
        return OptionsSignal("OI Walls", support, "BUY",
                             f"Closer to put wall support at {support:.0f}")
    except Exception:
        return None


def compute_all_options_signals(options_data: list, spot_price: float) -> list[OptionsSignal]:
    signals = []
    for fn in [compute_pcr, compute_max_pain, compute_oi_walls]:
        try:
            if fn == compute_pcr:
                s = fn(options_data)
            else:
                s = fn(options_data, spot_price)
            if s:
                signals.append(s)
        except Exception:
            pass
    return signals
