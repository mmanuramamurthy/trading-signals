"""
F&O data client — dynamically resolves near-month futures and ATM options tokens
from the Angel One instruments master (cached for 24h).
Supports both NFO (NSE F&O) and BFO (BSE F&O, used for SENSEX).
"""
import json
import os
import time
import logging
import requests
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

INSTRUMENTS_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
CACHE_FILE = Path(".instruments_cache.json")
CACHE_TTL  = timedelta(hours=24)

# Strike-price intervals per symbol
STRIKE_INTERVALS = {
    "NIFTY": 50, "BANKNIFTY": 100, "SENSEX": 100,
    "RELIANCE": 25, "TCS": 50, "INFY": 25,
    "HDFCBANK": 25, "ICICIBANK": 25, "WIPRO": 5,
    "BAJFINANCE": 50, "TATAMOTORS": 5,
}

# Exchange segment per symbol (BFO for BSE derivatives, NFO for NSE)
EXCHANGE_SEGMENT = {
    "SENSEX": "BFO",
}


def _exch_seg(name: str) -> str:
    return EXCHANGE_SEGMENT.get(name.upper(), "NFO")


def _opt_exchange(name: str) -> str:
    """Exchange string used in Angel One market-data API calls."""
    return "BFO" if name.upper() == "SENSEX" else "NFO"


def _instruments() -> list:
    if CACHE_FILE.exists():
        age = datetime.now() - datetime.fromtimestamp(CACHE_FILE.stat().st_mtime)
        if age < CACHE_TTL:
            return json.loads(CACHE_FILE.read_text())
    data = requests.get(INSTRUMENTS_URL, timeout=30).json()
    CACHE_FILE.write_text(json.dumps(data))
    return data


def _parse_expiry(s: str) -> datetime:
    for fmt in ("%d%b%Y", "%d%b%y"):
        try:
            return datetime.strptime(s.upper(), fmt)
        except ValueError:
            pass
    return datetime.max


def get_near_month_futures(name: str) -> dict | None:
    """Return the nearest upcoming futures contract for a symbol name."""
    today = datetime.now()
    seg   = _exch_seg(name)
    candidates = [
        x for x in _instruments()
        if x.get("exch_seg") == seg
        and "FUT" in x.get("symbol", "")
        and x.get("name", "").upper() == name.upper()
        and _parse_expiry(x.get("expiry", "")) >= today
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda x: _parse_expiry(x["expiry"]))


def get_atm_options(name: str, spot_price: float, num_strikes: int = 5) -> list:
    """
    Return CE and PE contracts around the ATM strike for the nearest expiry.
    Uses the nearest available strikes from the instruments master (not exact match),
    so it handles BSE BFO paisa-format strikes and sparse strike lists.
    """
    today    = datetime.now()
    seg      = _exch_seg(name)

    all_opts = [
        x for x in _instruments()
        if x.get("exch_seg") == seg
        and x.get("name", "").upper() == name.upper()
        and x.get("instrumenttype") in ("OPTIDX", "OPTSTK", "IO")
        and _parse_expiry(x.get("expiry", "")) >= today
    ]
    if not all_opts:
        return []

    nearest_expiry = min({_parse_expiry(x["expiry"]) for x in all_opts})
    near = [x for x in all_opts if _parse_expiry(x["expiry"]) == nearest_expiry]

    # Normalise strikes: BFO stores them in paisa (×100)
    parsed = []
    for x in near:
        sym = x.get("symbol", "")
        opt_type = "CE" if sym.endswith("CE") else ("PE" if sym.endswith("PE") else "")
        if not opt_type:
            continue
        raw = float(x.get("strike", 0))
        strike = raw / 100 if raw > spot_price * 10 else raw
        parsed.append({
            "token":       x["token"],
            "symbol":      sym,
            "strike":      strike,
            "option_type": opt_type,
            "expiry":      x["expiry"],
            "lot":         int(x.get("lotsize", 1)),
            "exchange":    seg,
        })

    if not parsed:
        return []

    # Find the num_strikes strikes nearest to spot_price (one pool for CE, one for PE)
    all_strikes = sorted({p["strike"] for p in parsed})
    # Pick the closest N strikes above and below ATM
    below = [s for s in all_strikes if s <= spot_price][-num_strikes:]
    above = [s for s in all_strikes if s > spot_price][:num_strikes]
    selected = set(below + above)

    return sorted(
        [p for p in parsed if p["strike"] in selected],
        key=lambda x: (x["strike"], x["option_type"])
    )


def get_futures_ohlcv(api, token: str, name: str, days: int = 60) -> list | None:
    """Fetch daily OHLCV for a futures contract (NFO or BFO)."""
    to_dt = datetime.now()
    fr_dt = to_dt - timedelta(days=days)
    params = {
        "exchange":    _exch_seg(name),
        "symboltoken": token,
        "interval":    "ONE_DAY",
        "fromdate":    fr_dt.strftime("%Y-%m-%d %H:%M"),
        "todate":      to_dt.strftime("%Y-%m-%d %H:%M"),
    }
    try:
        result = api.getCandleData(params)
        if result.get("status"):
            return result["data"]
    except Exception as e:
        logger.error(f"Futures OHLCV error: {e}")
    return None


def get_option_ltp(api, token: str, symbol: str, name: str = "") -> float | None:
    """Get Last Traded Price for an options contract."""
    exch = _opt_exchange(name)
    try:
        time.sleep(0.3)
        result = api.getMarketData("LTP", {exch: [token]})
        if result.get("status"):
            fetched = result.get("data", {}).get("fetched", [])
            if fetched:
                return float(fetched[0].get("ltp", 0))
    except Exception as e:
        logger.error(f"Option LTP error for {symbol}: {e}")
    return None
