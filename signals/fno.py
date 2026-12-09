"""
F&O-specific signals with concrete trade recommendations:
  Entry price, Stop Loss, Target, Lot size, Approx margin.
"""
from dataclasses import dataclass, field
from typing import Literal

Direction = Literal["BUY", "SELL", "NEUTRAL"]


@dataclass
class FuturesTrade:
    symbol: str               # e.g. NIFTY29DEC26FUT
    action: Direction
    entry: float
    stop_loss: float
    target: float
    lot_size: int
    margin_approx: float      # rough margin in ₹
    risk_reward: str
    reason: str
    confidence: str           # High / Medium / Low


@dataclass
class OptionsTrade:
    symbol: str               # e.g. NIFTY29DEC26 28000 CE
    token: str
    action: Direction         # BUY (we only recommend buying options, not naked selling)
    option_type: str          # CE or PE
    strike: float
    entry: float              # premium to pay
    stop_loss: float          # exit if premium falls below this
    target: float             # exit when premium reaches this
    lot_size: int
    max_loss: float           # entry * lot_size (capped loss for buyers)
    reason: str


def _rr_string(entry: float, sl: float, tgt: float, action: Direction) -> str:
    if action == "BUY":
        risk   = entry - sl
        reward = tgt - entry
    else:
        risk   = sl - entry
        reward = entry - tgt
    if risk <= 0:
        return "N/A"
    return f"1 : {reward / risk:.1f}"


def _confidence(score: float) -> str:
    if abs(score) >= 0.6:
        return "High"
    if abs(score) >= 0.3:
        return "Medium"
    return "Low"


def generate_futures_trade(
    name: str,
    futures_symbol: str,
    futures_price: float,
    lot_size: int,
    overall_signal: str,    # from aggregate_signals
    signal_score: float,
    signal_summary: str,
) -> FuturesTrade | None:
    """
    Given the aggregated technical signal, generate a specific futures trade.
    Uses 1.5% SL and ~2.5% target (1:1.7 R:R) as default.
    """
    if overall_signal == "NEUTRAL":
        return None

    is_long = "BUY" in overall_signal

    if is_long:
        sl  = round(futures_price * 0.985, 1)
        tgt = round(futures_price * 1.025, 1)
        action: Direction = "BUY"
    else:
        sl  = round(futures_price * 1.015, 1)
        tgt = round(futures_price * 0.975, 1)
        action = "SELL"

    # Approximate margin: ~10% of notional (varies by broker/SEBI)
    notional = futures_price * lot_size
    margin   = round(notional * 0.10, 0)

    return FuturesTrade(
        symbol       = futures_symbol,
        action       = action,
        entry        = futures_price,
        stop_loss    = sl,
        target       = tgt,
        lot_size     = lot_size,
        margin_approx= margin,
        risk_reward  = _rr_string(futures_price, sl, tgt, action),
        reason       = signal_summary,
        confidence   = _confidence(signal_score),
    )


def generate_options_trade(
    overall_signal: str,
    signal_score: float,
    signal_summary: str,
    spot_price: float,
    name: str,
    near_options: list,       # from fno_client.get_atm_options()
    option_ltps: dict,        # {token: ltp}
) -> list[OptionsTrade]:
    """
    Recommend buying 1-2 option contracts based on direction:
      Bullish → Buy ATM or slightly OTM CE
      Bearish → Buy ATM or slightly OTM PE
    Returns up to 2 OptionsTrade objects (1 aggressive ATM, 1 conservative OTM).
    """
    if overall_signal == "NEUTRAL" or not near_options:
        return []

    is_bullish = "BUY" in overall_signal
    opt_type   = "CE" if is_bullish else "PE"

    # Sort strikes — for CE pick lowest (ATM first), for PE pick highest (ATM first)
    candidates = [o for o in near_options if o["option_type"] == opt_type]
    if not candidates:
        return []

    if is_bullish:
        candidates.sort(key=lambda x: x["strike"])         # ATM first for CE
    else:
        candidates.sort(key=lambda x: -x["strike"])        # ATM first for PE

    trades = []
    for opt in candidates[:2]:
        ltp = option_ltps.get(opt["token"])
        if not ltp or ltp < 1:
            continue

        sl   = round(ltp * 0.65, 1)    # 35% loss exit
        tgt  = round(ltp * 1.70, 1)    # 70% gain target
        loss = round(ltp * opt["lot"], 2)

        trades.append(OptionsTrade(
            symbol      = f"{name} {opt['strike']:.0f} {opt_type} ({opt['expiry']})",
            token       = opt["token"],
            action      = "BUY",
            option_type = opt_type,
            strike      = opt["strike"],
            entry       = ltp,
            stop_loss   = sl,
            target      = tgt,
            lot_size    = opt["lot"],
            max_loss    = loss,
            reason      = signal_summary,
        ))

    return trades


def compute_basis_signal(futures_price: float, spot_price: float) -> dict:
    """
    Basis = (futures - spot) / spot * 100.
    Positive premium = bulls in control.
    Discount = bears dominating / near expiry.
    """
    if spot_price == 0:
        return {"basis_pct": 0, "signal": "NEUTRAL", "desc": "No spot data"}

    basis_pct = (futures_price - spot_price) / spot_price * 100

    if basis_pct > 0.5:
        signal = "BUY"
        desc   = f"Futures at {basis_pct:.2f}% premium — bulls paying up"
    elif basis_pct < -0.1:
        signal = "SELL"
        desc   = f"Futures at {abs(basis_pct):.2f}% discount — bearish sentiment"
    else:
        signal = "NEUTRAL"
        desc   = f"Near-flat basis ({basis_pct:.2f}%) — neutral"

    return {"basis_pct": basis_pct, "signal": signal, "desc": desc}
