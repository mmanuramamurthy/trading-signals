import os
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


def _secret(key: str) -> str | None:
    """Read from Streamlit secrets (cloud) with fallback to .env (local)."""
    try:
        import streamlit as st
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key)


class AngelOneClient:
    def __init__(self):
        self.api_key     = _secret("ANGEL_API_KEY")
        self.client_id   = _secret("ANGEL_CLIENT_ID")
        self.password    = _secret("ANGEL_PASSWORD")
        self.totp_secret = _secret("ANGEL_TOTP_SECRET")
        self.smart_api = None

    def connect(self) -> bool:
        try:
            from SmartApi import SmartConnect
            import pyotp

            self.smart_api = SmartConnect(api_key=self.api_key)
            totp = pyotp.TOTP(self.totp_secret).now()
            data = self.smart_api.generateSession(self.client_id, self.password, totp)
            if data.get("status"):
                logger.info("Connected to Angel One")
                return True
            logger.error(f"Login failed: {data.get('message')}")
            return False
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False

    def get_historical_data(self, symbol_token: str, exchange: str,
                            interval: str, from_date: datetime, to_date: datetime):
        """
        interval options: ONE_MINUTE, FIVE_MINUTE, FIFTEEN_MINUTE, THIRTY_MINUTE,
                          ONE_HOUR, ONE_DAY, ONE_WEEK, ONE_MONTH
        Returns list of [timestamp, open, high, low, close, volume]
        """
        params = {
            "exchange": exchange,
            "symboltoken": symbol_token,
            "interval": interval,
            "fromdate": from_date.strftime("%Y-%m-%d %H:%M"),
            "todate": to_date.strftime("%Y-%m-%d %H:%M"),
        }
        try:
            data = self.smart_api.getCandleData(params)
            if data.get("status"):
                return data["data"]
        except Exception as e:
            logger.error(f"Historical data error: {e}")
        return None

    def get_ltp(self, exchange: str, trading_symbol: str, symbol_token: str):
        try:
            data = self.smart_api.ltpData(exchange, trading_symbol, symbol_token)
            if data.get("status"):
                return data["data"]
        except Exception as e:
            logger.error(f"LTP error: {e}")
        return None

    def get_option_chain(self, name: str, expiry_date: str, strike_price: int):
        """Get NFO option chain. expiry_date format: YYYY-MM-DD"""
        try:
            data = self.smart_api.optionChain(name, "NFO", expiry_date, strike_price)
            if data.get("status"):
                return data["data"]
        except Exception as e:
            logger.error(f"Option chain error: {e}")
        return None

    def search_scrip(self, exchange: str, search_text: str):
        try:
            data = self.smart_api.searchScrip(exchange, search_text)
            if data.get("status"):
                return data["data"]
        except Exception as e:
            logger.error(f"Search error: {e}")
        return []
