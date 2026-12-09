import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Angel Signals — NSE/BSE Dashboard",
    page_icon="🔴",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Angel One dark theme ──────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

*, *::before, *::after {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}

/* Page background */
.stApp { background-color: #090c14 !important; }
.stApp > header { background-color: #090c14 !important; }

/* Main container */
.block-container {
    padding-top: 0 !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
    max-width: 1400px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #0d1117 !important;
    border-right: 1px solid #1e2d4a !important;
}
[data-testid="stSidebar"] > div:first-child { background-color: #0d1117 !important; }
[data-testid="stSidebar"] h1 {
    color: #e8eaf6 !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
}
[data-testid="stSidebar"] label { color: #8892a4 !important; font-size: 0.75rem !important; font-weight: 500 !important; text-transform: uppercase !important; letter-spacing: 0.06em !important; }

/* Selectbox */
[data-testid="stSelectbox"] > div > div {
    background-color: #131a2e !important;
    border: 1px solid #263347 !important;
    color: #e8eaf6 !important;
    border-radius: 6px !important;
}

/* Button */
.stButton > button {
    background: linear-gradient(135deg, #1a73e8 0%, #1557b0 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
    letter-spacing: 0.03em !important;
    font-size: 0.875rem !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* Tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background-color: #0d1117 !important;
    border-bottom: 1px solid #1e2d4a !important;
    gap: 0 !important;
    padding: 0 !important;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background-color: transparent !important;
    color: #8892a4 !important;
    border-bottom: 2px solid transparent !important;
    font-weight: 500 !important;
    padding: 10px 18px !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.02em !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    color: #3b82f6 !important;
    border-bottom: 2px solid #3b82f6 !important;
    background-color: transparent !important;
    font-weight: 600 !important;
}
[data-testid="stTabs"] [data-baseweb="tab-panel"] {
    background-color: #090c14 !important;
    padding: 16px 0 !important;
}

/* Metrics */
[data-testid="stMetric"] {
    background-color: #111827 !important;
    border: 1px solid #1e2d4a !important;
    border-radius: 8px !important;
    padding: 12px 16px !important;
}
[data-testid="stMetric"] label {
    color: #8892a4 !important;
    font-size: 0.7rem !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
}
[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #e8eaf6 !important;
    font-size: 1.05rem !important;
    font-weight: 700 !important;
}
[data-testid="stMetricDelta"][data-delta-type="positive"] { color: #22c55e !important; }
[data-testid="stMetricDelta"][data-delta-type="negative"] { color: #ef4444 !important; }

/* Headings */
h1 { color: #e8eaf6 !important; font-weight: 800 !important; letter-spacing: -0.025em !important; font-size: 1.5rem !important; }
h2 { color: #d1d9e6 !important; font-weight: 700 !important; font-size: 1.1rem !important; }
h3 { color: #c5cfde !important; font-weight: 600 !important; font-size: 0.95rem !important; }

/* Text */
p, li, span { color: #cbd5e1 !important; }
.stCaption > div { color: #64748b !important; font-size: 0.72rem !important; }

/* Dividers */
hr { border-color: #1e2d4a !important; margin: 10px 0 !important; }

/* Info / warning / error boxes */
[data-testid="stAlert"] { border-radius: 8px !important; font-size: 0.85rem !important; }
[data-testid="stAlert"][data-baseweb="notification"] { background-color: #0d1117 !important; border-left-color: #3b82f6 !important; color: #94a3b8 !important; }

/* DataFrame */
[data-testid="stDataFrame"] { border: 1px solid #1e2d4a !important; border-radius: 8px !important; overflow: hidden !important; }
[data-testid="stDataFrame"] th { background-color: #111827 !important; color: #8892a4 !important; font-size: 0.72rem !important; text-transform: uppercase !important; letter-spacing: 0.06em !important; border-bottom: 1px solid #1e2d4a !important; }
[data-testid="stDataFrame"] td { color: #cbd5e1 !important; border-color: #1e2d4a !important; font-size: 0.85rem !important; }

/* Spinner */
.stSpinner > div { border-top-color: #3b82f6 !important; }

/* Hide Streamlit brand */
#MainMenu { visibility: hidden !important; }
footer { visibility: hidden !important; }

/* ── Custom components ───────────────────────────────────────────────── */

/* Topbar */
.ao-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #0d1117;
    border-bottom: 1px solid #1e2d4a;
    padding: 10px 20px;
    margin: 0 -1.5rem 1rem;
}
.ao-logo {
    font-size: 1rem;
    font-weight: 800;
    color: #ef4444;
    letter-spacing: -0.01em;
}
.ao-logo span { color: #e8eaf6 !important; font-weight: 300; }
.ao-index-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #131a2e;
    border: 1px solid #1e2d4a;
    border-radius: 20px;
    padding: 4px 12px;
    font-size: 0.72rem;
    font-weight: 600;
    color: #8892a4 !important;
}
.ao-index-pill b { color: #e8eaf6 !important; }
.ao-time {
    font-size: 0.72rem;
    color: #64748b !important;
    font-weight: 500;
    letter-spacing: 0.04em;
}

/* Overall signal banner */
.overall-banner {
    padding: 14px 24px;
    border-radius: 10px;
    text-align: center;
    margin-bottom: 10px;
}

/* Signal card */
.sig-card {
    background: #111827;
    border: 1px solid #1e2d4a;
    border-radius: 8px;
    padding: 12px;
    text-align: center;
    height: 100%;
}
.sig-card-label {
    color: #64748b !important;
    font-size: 0.7rem !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.06em !important;
    margin-bottom: 4px;
}
.sig-card-value {
    font-size: 1rem !important;
    font-weight: 700 !important;
}
.sig-card-desc {
    color: #64748b !important;
    font-size: 0.7rem !important;
    margin-top: 4px !important;
    line-height: 1.3 !important;
}

/* Trade recommendation card */
.trade-card {
    border-radius: 10px;
    padding: 20px;
    margin: 10px 0;
}
.trade-card-header {
    font-size: 1.1rem;
    font-weight: 700;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.trade-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 0;
    border-bottom: 1px solid rgba(255,255,255,0.05);
    font-size: 0.875rem;
}
.trade-row:last-child { border-bottom: none; }
.trade-label { color: #8892a4 !important; font-weight: 500; }
.trade-value { font-weight: 600; color: #e8eaf6 !important; }

/* Watchlist sidebar item */
.wl-logo {
    text-align: center;
    padding: 12px 0 8px;
    border-bottom: 1px solid #1e2d4a;
    margin-bottom: 10px;
}
.wl-logo-text {
    font-size: 1rem;
    font-weight: 800;
    color: #ef4444 !important;
    letter-spacing: -0.01em;
}
.wl-logo-text span { color: #e8eaf6 !important; font-weight: 300; }
.wl-logo-sub { font-size: 0.6rem; color: #64748b !important; letter-spacing: 0.1em; text-transform: uppercase; }
</style>
""", unsafe_allow_html=True)

# ── constants ─────────────────────────────────────────────────────────────────
STOCKS = {
    "SENSEXBEES":  {"token": "538683", "exchange": "BSE", "symbol": "SENSEXBEES"},
    "NIFTYBEES":   {"token": "10576", "exchange": "NSE", "symbol": "NIFTYBEES-EQ"},
    "BANKBEES":    {"token": "13048", "exchange": "NSE", "symbol": "BANKBEES-EQ"},
    "RELIANCE":    {"token": "2885",  "exchange": "NSE", "symbol": "RELIANCE-EQ"},
    "TCS":         {"token": "11536", "exchange": "NSE", "symbol": "TCS-EQ"},
    "INFY":        {"token": "1594",  "exchange": "NSE", "symbol": "INFY-EQ"},
    "HDFC BANK":   {"token": "1333",  "exchange": "NSE", "symbol": "HDFCBANK-EQ"},
    "ICICI BANK":  {"token": "4963",  "exchange": "NSE", "symbol": "ICICIBANK-EQ"},
    "WIPRO":       {"token": "3787",  "exchange": "NSE", "symbol": "WIPRO-EQ"},
    "BAJFINANCE":  {"token": "317",   "exchange": "NSE", "symbol": "BAJFINANCE-EQ"},
    "TATAMOTORS":  {"token": "3456",  "exchange": "NSE", "symbol": "TATAMOTORS-EQ"},
}

INTERVALS = {
    "5 Min":  {"api": "FIVE_MINUTE",    "days": 5},
    "15 Min": {"api": "FIFTEEN_MINUTE", "days": 15},
    "1 Hour": {"api": "ONE_HOUR",       "days": 60},
    "Daily":  {"api": "ONE_DAY",        "days": 365},
    "Weekly": {"api": "ONE_WEEK",       "days": 730},
}

def _secret(key: str, default: str = "") -> str:
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)

DEMO_MODE = _secret("DEMO_MODE", "false").lower() == "true"

# ── data fetching ─────────────────────────────────────────────────────────────
@st.cache_resource
def _get_client():
    from angel_client import AngelOneClient
    c = AngelOneClient()
    return c if c.connect() else None


@st.cache_data(ttl=300)
def load_data(symbol: str, token: str, exchange: str, interval_api: str, days: int) -> pd.DataFrame | None:
    if DEMO_MODE:
        from demo_data import generate_ohlcv
        return generate_ohlcv(symbol, interval_api, days)

    client = _get_client()
    if not client:
        return None

    to_dt = datetime.now()
    from_dt = to_dt - timedelta(days=days)
    raw = client.get_historical_data(token, exchange, interval_api, from_dt, to_dt)
    if not raw:
        return None

    df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df.set_index("timestamp", inplace=True)
    df = df.astype(float)
    return df


# ── chart helpers ─────────────────────────────────────────────────────────────
_AO_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="#090c14",
    plot_bgcolor="#090c14",
    font=dict(family="Inter, sans-serif", color="#94a3b8", size=11),
    xaxis=dict(gridcolor="#1e2d4a", zerolinecolor="#1e2d4a", showgrid=True),
    yaxis=dict(gridcolor="#1e2d4a", zerolinecolor="#1e2d4a", showgrid=True),
    margin=dict(l=0, r=0, t=36, b=0),
)


def candle_chart(df: pd.DataFrame, title: str) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        vertical_spacing=0.02, row_heights=[0.75, 0.25])
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["open"], high=df["high"],
        low=df["low"], close=df["close"], name="Price",
        increasing_line_color="#22c55e", increasing_fillcolor="#16a34a",
        decreasing_line_color="#ef4444", decreasing_fillcolor="#b91c1c",
    ), row=1, col=1)
    colors = ["#22c55e" if c >= o else "#ef4444" for c, o in zip(df["close"], df["open"])]
    fig.add_trace(go.Bar(x=df.index, y=df["volume"], name="Volume",
                         marker_color=colors, opacity=0.5), row=2, col=1)
    fig.update_layout(**_AO_LAYOUT, title=dict(text=title, font=dict(color="#e8eaf6", size=13)),
                      xaxis_rangeslider_visible=False, height=440, showlegend=False)
    fig.update_xaxes(gridcolor="#1a2540", row=1, col=1)
    fig.update_xaxes(gridcolor="#1a2540", row=2, col=1)
    fig.update_yaxes(gridcolor="#1a2540")
    return fig


def rsi_chart(df: pd.DataFrame) -> go.Figure:
    from signals.technical import _rsi
    rsi = _rsi(df["close"], 14)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=rsi, line=dict(color="#818cf8", width=1.5), name="RSI",
                             fill="tozeroy", fillcolor="rgba(129,140,248,0.06)"))
    fig.add_hline(y=70, line_dash="dash", line_color="#ef4444", line_width=0.8)
    fig.add_hline(y=30, line_dash="dash", line_color="#22c55e", line_width=0.8)
    fig.add_hline(y=50, line_dash="dot",  line_color="#374151", line_width=0.8)
    fig.update_layout(**_AO_LAYOUT, height=200, showlegend=False,
                      title=dict(text="RSI (14)", font=dict(color="#94a3b8", size=12)))
    fig.update_yaxes(range=[0, 100], gridcolor="#1a2540")
    return fig


def macd_chart(df: pd.DataFrame) -> go.Figure:
    from signals.technical import _macd
    macd, sig_line, hist = _macd(df["close"])
    colors = ["#22c55e" if v >= 0 else "#ef4444" for v in hist]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df.index, y=hist, name="Hist", marker_color=colors, opacity=0.6))
    fig.add_trace(go.Scatter(x=df.index, y=macd,     name="MACD",   line=dict(color="#3b82f6", width=1.5)))
    fig.add_trace(go.Scatter(x=df.index, y=sig_line, name="Signal", line=dict(color="#f59e0b", width=1.5)))
    fig.update_layout(**_AO_LAYOUT, height=200,
                      title=dict(text="MACD (12, 26, 9)", font=dict(color="#94a3b8", size=12)),
                      legend=dict(orientation="h", yanchor="bottom", y=1, xanchor="right", x=1,
                                  font=dict(size=10), bgcolor="rgba(0,0,0,0)"))
    return fig


def bb_chart(df: pd.DataFrame) -> go.Figure:
    from signals.technical import _bbands
    upper, mid, lower = _bbands(df["close"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=upper, name="Upper",
                             line=dict(color="rgba(239,68,68,0.5)", width=1, dash="dot")))
    fig.add_trace(go.Scatter(x=df.index, y=lower, name="Lower",
                             line=dict(color="rgba(34,197,94,0.5)", width=1, dash="dot"),
                             fill="tonexty", fillcolor="rgba(59,130,246,0.04)"))
    fig.add_trace(go.Scatter(x=df.index, y=df["close"], name="Close",
                             line=dict(color="#e8eaf6", width=1.5)))
    fig.update_layout(**_AO_LAYOUT, height=200,
                      title=dict(text="Bollinger Bands (20, 2)", font=dict(color="#94a3b8", size=12)),
                      legend=dict(orientation="h", yanchor="bottom", y=1, xanchor="right", x=1,
                                  font=dict(size=10), bgcolor="rgba(0,0,0,0)"))
    return fig


# ── signal badge helpers ──────────────────────────────────────────────────────
def signal_color(s: str) -> str:
    if "STRONG BUY" in s:  return "#16a34a"
    if "BUY" in s:         return "#22c55e"
    if "STRONG SELL" in s: return "#b91c1c"
    if "SELL" in s:        return "#ef4444"
    return "#64748b"


def signal_bg(s: str) -> str:
    if "BUY" in s:  return "#052e16"
    if "SELL" in s: return "#2d0a0a"
    return "#111827"


def signal_border(s: str) -> str:
    if "BUY" in s:  return "#166534"
    if "SELL" in s: return "#7f1d1d"
    return "#1e2d4a"


def signal_icon(s: str) -> str:
    icons = {"STRONG BUY": "▲▲", "BUY": "▲", "NEUTRAL": "—", "SELL": "▼", "STRONG SELL": "▼▼"}
    return icons.get(s, "—")


# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="wl-logo">
      <div class="wl-logo-text">Angel<span>One</span></div>
      <div class="wl-logo-sub">Signal Dashboard</div>
    </div>
    """, unsafe_allow_html=True)

    if DEMO_MODE:
        st.info("Demo Mode — simulated data. Set `DEMO_MODE=false` in `.env` for live data.")
    elif not os.getenv("ANGEL_API_KEY"):
        st.warning("No credentials. Copy `.env.example` → `.env` or set `DEMO_MODE=true`.")

    sel_stock = st.selectbox("Watchlist", list(STOCKS.keys()))
    sel_interval = st.selectbox("Timeframe", list(INTERVALS.keys()), index=3)

    st.divider()
    if st.button("⟳  Refresh Now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown(f"""
    <div style="margin-top:8px;">
      <div style="font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;">Last updated</div>
      <div style="font-size:0.8rem;color:#94a3b8;font-weight:600;margin-top:2px;">
        {datetime.now().strftime('%d %b %Y  %H:%M:%S')}
      </div>
    </div>
    <div style="margin-top:12px;font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;">
      Auto-refresh · 5 min
    </div>
    """, unsafe_allow_html=True)

stock = STOCKS[sel_stock]
interval = INTERVALS[sel_interval]

# ── load data ─────────────────────────────────────────────────────────────────
with st.spinner(f"Loading {sel_stock}…"):
    df = load_data(sel_stock, stock["token"], stock["exchange"], interval["api"], interval["days"])

if df is None or df.empty:
    st.error("Could not load data. Check your `.env` file or enable `DEMO_MODE=true`.")
    st.stop()

# ── topbar ────────────────────────────────────────────────────────────────────
curr = df["close"].iloc[-1]
prev = df["close"].iloc[-2]
chg = curr - prev
chg_pct = chg / prev * 100
chg_color = "#22c55e" if chg >= 0 else "#ef4444"
chg_arrow = "▲" if chg >= 0 else "▼"

st.markdown(f"""
<div class="ao-topbar">
  <div style="display:flex;align-items:center;gap:16px;">
    <div class="ao-logo">Angel<span>One</span></div>
    <div style="color:#1e2d4a;font-size:1.2rem;">|</div>
    <div style="font-size:0.95rem;font-weight:700;color:#e8eaf6;">{sel_stock}</div>
    <div style="font-size:1.3rem;font-weight:800;color:{chg_color};">₹{curr:,.2f}</div>
    <div style="font-size:0.8rem;font-weight:600;color:{chg_color};">
      {chg_arrow} {abs(chg):.2f} ({abs(chg_pct):.2f}%)
    </div>
  </div>
  <div style="display:flex;align-items:center;gap:10px;">
    <div class="ao-index-pill">NSE <b>NIFTY 50</b></div>
    <div class="ao-index-pill">BSE <b>SENSEX</b></div>
    <div class="ao-time">{datetime.now().strftime('%d %b %Y  ·  %H:%M:%S IST')}</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── header metrics ────────────────────────────────────────────────────────────
vol = df["volume"].iloc[-1]
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("LTP", f"₹{curr:,.2f}", f"{chg:+.2f} ({chg_pct:+.2f}%)")
c2.metric("Day High", f"₹{df['high'].iloc[-1]:,.2f}")
c3.metric("Day Low",  f"₹{df['low'].iloc[-1]:,.2f}")
c4.metric("Open",     f"₹{df['open'].iloc[-1]:,.2f}")
c5.metric("Volume",   f"{vol/1e6:.2f}M" if vol >= 1e6 else f"{vol/1e3:.1f}K")

st.divider()

# ── compute signals ───────────────────────────────────────────────────────────
from signals.technical import compute_all_technical_signals
from signals.price_action import detect_all_patterns
from signals.volume import compute_all_volume_signals
from signal_engine import aggregate_signals

tech    = compute_all_technical_signals(df)
patterns = detect_all_patterns(df)
volume  = compute_all_volume_signals(df)
all_sigs = tech + volume + patterns
agg = aggregate_signals(all_sigs)

# ── pop-up alert when signal changes ─────────────────────────────────────────
if "last_signal" not in st.session_state:
    st.session_state["last_signal"] = {}

sig_key = f"{sel_stock}_{sel_interval}"
prev_sig = st.session_state["last_signal"].get(sig_key)

if prev_sig and prev_sig != agg.overall and agg.overall != "NEUTRAL":
    if "BUY" in agg.overall:
        st.toast(f"🟢 {sel_stock}: Signal changed to {agg.overall}!", icon="📈")
    else:
        st.toast(f"🔴 {sel_stock}: Signal changed to {agg.overall}!", icon="📉")

st.session_state["last_signal"][sig_key] = agg.overall

# ── overall signal banner ─────────────────────────────────────────────────────
st.markdown(f"""
<div style="background:{signal_bg(agg.overall)};border:1.5px solid {signal_border(agg.overall)};
     border-radius:10px;padding:14px 24px;display:flex;align-items:center;
     justify-content:space-between;margin-bottom:10px;">
  <div style="display:flex;align-items:center;gap:14px;">
    <div style="width:10px;height:10px;border-radius:50%;background:{signal_color(agg.overall)};
         box-shadow:0 0 8px {signal_color(agg.overall)};"></div>
    <div style="color:{signal_color(agg.overall)};font-size:1.4rem;font-weight:800;
         letter-spacing:-0.02em;">{agg.overall}</div>
    <div style="color:#94a3b8;font-size:0.85rem;">{agg.summary}</div>
  </div>
  <div style="text-align:right;">
    <div style="font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;">Confidence</div>
    <div style="font-size:1.2rem;font-weight:800;color:{signal_color(agg.overall)};">{agg.confidence:.0f}%</div>
  </div>
</div>
""", unsafe_allow_html=True)

st.divider()

# ── tabs ──────────────────────────────────────────────────────────────────────
tab_chart, tab_tech, tab_signals, tab_fno = st.tabs(
    ["📊 Chart & Overview", "📈 Indicators", "🔍 All Signals", "🎯 F&O Signals"]
)

# ── Tab 1: Chart ──────────────────────────────────────────────────────────────
with tab_chart:
    st.plotly_chart(candle_chart(df, f"{sel_stock} — {sel_interval}"), use_container_width=True)

    # Tooltips explaining what each indicator IS
    _INDICATOR_TIPS = {
        "RSI":        "Relative Strength Index (0–100). Below 30 = oversold (cheap), above 70 = overbought (expensive).",
        "MACD":       "Moving Average Convergence Divergence. Measures momentum by comparing two moving averages. Crossovers signal trend changes.",
        "Bollinger":  "Bollinger Bands. Upper/lower bands are 2 standard deviations from the 20-day average. Price near edges = potential reversal.",
        "EMA":        "Exponential Moving Averages (9, 21, 50-day). When price is above all three, the stock is in a healthy uptrend.",
        "Supertrend": "Supertrend indicator. Green = uptrend (hold/buy), Red = downtrend (sell/avoid). Very reliable for trend-following.",
    }

    if tech:
        st.markdown('<div style="font-size:0.7rem;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;margin:12px 0 8px;">Technical Indicators</div>', unsafe_allow_html=True)
        cols = st.columns(len(tech))
        for i, s in enumerate(tech):
            with cols[i]:
                tip = _INDICATOR_TIPS.get(s.name, "")
                val_display = f"{s.value:.1f}" if s.name == "RSI" else (
                    "Green ✓" if s.name == "Supertrend" and s.value == 1 else (
                    "Red ✗" if s.name == "Supertrend" else f"{s.value:.2f}"))
                st.markdown(f"""
                <div class="sig-card" style="border-left:3px solid {signal_color(s.signal)};">
                  <div class="sig-card-label">{s.name} · <span style="color:{signal_color(s.signal)}">{val_display}</span></div>
                  <div class="sig-card-value" style="color:{signal_color(s.signal)};margin:4px 0;">
                    {signal_icon(s.signal)}&nbsp;{s.signal}
                  </div>
                  <div class="sig-card-desc">{s.description}</div>
                </div>
                """, unsafe_allow_html=True)
                if tip:
                    st.caption(f"ℹ️ {tip}")

    if patterns:
        st.markdown('<div style="font-size:0.7rem;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;margin:16px 0 8px;">Chart Patterns</div>', unsafe_allow_html=True)
        for p in patterns:
            dot_color = signal_color(p.signal)
            strength_bar = "█" * p.strength + "░" * (3 - p.strength)
            st.markdown(f"""
            <div style="background:#111827;border:1px solid {signal_border(p.signal)};border-radius:8px;
                 padding:10px 14px;margin:4px 0;display:flex;align-items:center;gap:14px;">
              <div style="width:8px;height:8px;border-radius:50%;background:{dot_color};
                   box-shadow:0 0 6px {dot_color};flex-shrink:0;"></div>
              <div style="flex:1;">
                <div style="color:#e8eaf6;font-size:0.85rem;font-weight:600;">{p.name}</div>
                <div style="color:#64748b;font-size:0.72rem;margin-top:2px;">{p.description}</div>
              </div>
              <div style="color:{dot_color};font-size:0.75rem;font-weight:700;letter-spacing:0.04em;">{strength_bar}</div>
              <div style="font-size:0.75rem;font-weight:700;color:{dot_color};">{p.signal}</div>
            </div>
            """, unsafe_allow_html=True)

    _VOLUME_TIPS = {
        "Volume Spike": "Compares today's volume to the 20-day average. High volume on an up day = strong buying. High volume on a down day = heavy selling.",
        "VWAP":         "Volume Weighted Average Price — the average price weighted by volume. Traders use it as a fair-value benchmark intraday.",
        "OBV":          "On-Balance Volume. Adds volume on up-days, subtracts on down-days. Rising OBV = buyers in control. Falling = sellers.",
    }

    if volume:
        st.markdown('<div style="font-size:0.7rem;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;margin:16px 0 8px;">Volume Analysis</div>', unsafe_allow_html=True)
        v_cols = st.columns(len(volume))
        for i, vs in enumerate(volume):
            with v_cols[i]:
                tip = _VOLUME_TIPS.get(vs.name, "")
                st.markdown(f"""
                <div class="sig-card" style="border-left:3px solid {signal_color(vs.signal)};">
                  <div class="sig-card-label">{vs.name}</div>
                  <div class="sig-card-value" style="color:{signal_color(vs.signal)};margin:4px 0;">
                    {signal_icon(vs.signal)}&nbsp;{vs.signal}
                  </div>
                  <div class="sig-card-desc">{vs.description}</div>
                </div>
                """, unsafe_allow_html=True)
                if tip:
                    st.caption(f"ℹ️ {tip}")

# ── Tab 2: Indicators ─────────────────────────────────────────────────────────
with tab_tech:
    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(rsi_chart(df), use_container_width=True)
        st.plotly_chart(bb_chart(df), use_container_width=True)
    with col_b:
        st.plotly_chart(macd_chart(df), use_container_width=True)

        # EMA overlay chart
        from signals.technical import _ema
        e9  = _ema(df["close"], 9)
        e21 = _ema(df["close"], 21)
        e50 = _ema(df["close"], 50)
        fig_ema = go.Figure()
        fig_ema.add_trace(go.Scatter(x=df.index, y=df["close"], name="Close",
                                     line=dict(color="#e8eaf6", width=1.5)))
        fig_ema.add_trace(go.Scatter(x=df.index, y=e9,  name="EMA 9",  line=dict(color="#f59e0b", width=1.2)))
        fig_ema.add_trace(go.Scatter(x=df.index, y=e21, name="EMA 21", line=dict(color="#3b82f6", width=1.2)))
        fig_ema.add_trace(go.Scatter(x=df.index, y=e50, name="EMA 50", line=dict(color="#8b5cf6", width=1.2)))
        fig_ema.update_layout(**_AO_LAYOUT, height=200,
                              title=dict(text="EMA 9 / 21 / 50", font=dict(color="#94a3b8", size=12)),
                              legend=dict(orientation="h", yanchor="bottom", y=1, xanchor="right", x=1,
                                         font=dict(size=10), bgcolor="rgba(0,0,0,0)"))
        st.plotly_chart(fig_ema, use_container_width=True)

# ── Tab 3: All Signals table ──────────────────────────────────────────────────
with tab_signals:
    rows = []

    for s in tech:
        rows.append({"Category": "Technical", "Name": s.name, "Signal": s.signal, "Details": s.description})
    for p in patterns:
        rows.append({"Category": "Price Action", "Name": p.name, "Signal": p.signal,
                     "Details": p.description, "Strength": "⭐" * p.strength})
    for v in volume:
        rows.append({"Category": "Volume", "Name": v.name, "Signal": v.signal, "Details": v.description})

    if rows:
        sig_df = pd.DataFrame(rows).fillna("")

        def _color_signal(val):
            if val == "BUY":   return "background-color:#0a2e14;color:#00c853;font-weight:bold"
            if val == "SELL":  return "background-color:#2e0a0a;color:#ff4444;font-weight:bold"
            return "color:#888"

        st.dataframe(
            sig_df.style.map(_color_signal, subset=["Signal"]),
            use_container_width=True, hide_index=True, height=450,
        )

        # Donut chart
        bc, sc, nc = agg.buy_count, agg.sell_count, agg.neutral_count
        fig_pie = go.Figure(go.Pie(
            labels=["BUY", "SELL", "NEUTRAL"],
            values=[bc, sc, nc],
            marker_colors=["#22c55e", "#ef4444", "#374151"],
            hole=0.55,
            textinfo="label+percent",
            textfont=dict(size=11, color="#e8eaf6"),
        ))
        fig_pie.update_layout(**_AO_LAYOUT, height=280,
                              title=dict(text="Signal Distribution", font=dict(color="#94a3b8", size=12)),
                              showlegend=False)

        col_pie, col_gauge = st.columns([1, 1])
        with col_pie:
            st.plotly_chart(fig_pie, use_container_width=True)
        with col_gauge:
            # Gauge for overall score (-1 → +1 mapped to 0 → 100)
            gauge_val = (agg.score + 1) / 2 * 100
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=gauge_val,
                number={"suffix": "", "font": {"color": signal_color(agg.overall)}},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar":  {"color": signal_color(agg.overall)},
                    "steps": [
                        {"range": [0,  35], "color": "#2d0a0a"},
                        {"range": [35, 65], "color": "#111827"},
                        {"range": [65, 100], "color": "#052e16"},
                    ],
                    "threshold": {"line": {"color": "white", "width": 2}, "value": 50},
                },
                title={"text": f"Signal Meter<br>{agg.overall}",
                       "font": {"color": signal_color(agg.overall)}},
            ))
            fig_gauge.update_layout(**_AO_LAYOUT, height=280)
            st.plotly_chart(fig_gauge, use_container_width=True)

    st.caption("⚠️ These signals are for informational purposes only. Always do your own research before trading.")

# ── Tab 4: F&O Signals ────────────────────────────────────────────────────────
with tab_fno:
    from fno_client import get_near_month_futures, get_atm_options, get_futures_ohlcv, get_option_ltp
    from signals.fno import generate_futures_trade, generate_options_trade, compute_basis_signal

    FNO_NAMES = ["SENSEX", "NIFTY", "BANKNIFTY", "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK"]

    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:16px;">
      <div style="font-size:1rem;font-weight:700;color:#e8eaf6;">F&amp;O Trade Recommendations</div>
      <div style="background:#1e2d4a;color:#3b82f6;font-size:0.65rem;font-weight:700;padding:2px 8px;border-radius:4px;letter-spacing:0.06em;">LIVE</div>
    </div>
    """, unsafe_allow_html=True)
    fno_col1, fno_col2 = st.columns([1, 3])
    with fno_col1:
        fno_name = st.selectbox("Instrument", FNO_NAMES, key="fno_name")

    if DEMO_MODE:
        st.info("F&O signals use live Angel One data only. Set `DEMO_MODE=false` to enable.")
    else:
        with st.spinner(f"Loading {fno_name} F&O data…"):
            # --- Futures ---
            fut_info = get_near_month_futures(fno_name)

            if not fut_info:
                st.error(f"No active futures contract found for {fno_name}.")
            else:
                client = _get_client()
                fut_data = get_futures_ohlcv(client.smart_api, fut_info["token"], fno_name, days=60) if client else None

                if fut_data and len(fut_data) >= 50:
                    fut_df = pd.DataFrame(fut_data, columns=["timestamp","open","high","low","close","volume"])
                    fut_df["timestamp"] = pd.to_datetime(fut_df["timestamp"])
                    fut_df.set_index("timestamp", inplace=True)
                    fut_df = fut_df.astype(float)

                    fut_tech  = compute_all_technical_signals(fut_df)
                    fut_vol   = compute_all_volume_signals(fut_df)
                    fut_pats  = detect_all_patterns(fut_df)
                    fut_all   = fut_tech + fut_vol + fut_pats
                    fut_agg   = aggregate_signals(fut_all)

                    futures_price = float(fut_df["close"].iloc[-1])
                    lot_size      = int(fut_info.get("lotsize", 1))

                    # Basis signal: use futures price itself as spot proxy
                    # (true spot isn't directly available via SmartAPI for indices)
                    etf_multipliers = {"SENSEXBEES": 100, "NIFTYBEES": 100, "BANKBEES": 100}
                    etf_spot = float(df["close"].iloc[-1]) * etf_multipliers.get(sel_stock, 1)
                    # For SENSEX, use the futures price range to sanity-check the ETF proxy
                    spot_approx = futures_price if abs(etf_spot - futures_price) / futures_price > 0.05 else etf_spot
                    basis_info  = compute_basis_signal(futures_price, spot_approx)

                    # ── Futures recommendation card ──────────────────────────
                    fut_trade = generate_futures_trade(
                        name           = fno_name,
                        futures_symbol = fut_info["symbol"],
                        futures_price  = futures_price,
                        lot_size       = lot_size,
                        overall_signal = fut_agg.overall,
                        signal_score   = fut_agg.score,
                        signal_summary = fut_agg.summary,
                    )

                    st.markdown("### 📦 Futures Contract")
                    fc1, fc2 = st.columns(2)
                    with fc1:
                        st.metric("Contract",  fut_info["symbol"])
                        st.metric("Expiry",    fut_info["expiry"])
                        st.metric("Lot Size",  f"{lot_size} units")
                    with fc2:
                        st.metric("Futures LTP", f"₹{futures_price:,.1f}")
                        st.metric("Signal",      f"{signal_icon(fut_agg.overall)} {fut_agg.overall}")
                        st.metric("Basis",       f"{basis_info['basis_pct']:+.2f}%",
                                  help=basis_info["desc"])

                    if fut_trade:
                        ac = "#22c55e" if fut_trade.action == "BUY" else "#ef4444"
                        ab = "#052e16" if fut_trade.action == "BUY" else "#2d0a0a"
                        ab2 = "#166534" if fut_trade.action == "BUY" else "#7f1d1d"
                        sl_pct = abs(fut_trade.stop_loss - fut_trade.entry)/fut_trade.entry*100
                        tgt_pct = abs(fut_trade.target - fut_trade.entry)/fut_trade.entry*100
                        st.markdown(f"""
<div style="background:{ab};border:1px solid {ab2};border-radius:10px;padding:20px;margin:10px 0;">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;">
    <div style="display:flex;align-items:center;gap:10px;">
      <div style="background:{ac};color:#000;font-size:0.7rem;font-weight:800;padding:3px 10px;
           border-radius:4px;letter-spacing:0.06em;">{fut_trade.action}</div>
      <div style="color:#e8eaf6;font-size:0.95rem;font-weight:700;">{fut_trade.symbol}</div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;">Confidence</div>
      <div style="font-size:0.9rem;font-weight:700;color:{ac};">{fut_trade.confidence}</div>
    </div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:14px;">
    <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:12px;">
      <div style="font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;">Entry Price</div>
      <div style="font-size:1.2rem;font-weight:800;color:{ac};">₹{fut_trade.entry:,.1f}</div>
    </div>
    <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:12px;">
      <div style="font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;">Stop Loss</div>
      <div style="font-size:1.2rem;font-weight:800;color:#ef4444;">₹{fut_trade.stop_loss:,.1f}</div>
      <div style="font-size:0.7rem;color:#94a3b8;">−{sl_pct:.1f}% from entry</div>
    </div>
    <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:12px;">
      <div style="font-size:0.65rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;">Target</div>
      <div style="font-size:1.2rem;font-weight:800;color:#22c55e;">₹{fut_trade.target:,.1f}</div>
      <div style="font-size:0.7rem;color:#94a3b8;">+{tgt_pct:.1f}% from entry</div>
    </div>
  </div>
  <div style="display:flex;gap:24px;font-size:0.82rem;">
    <div><span style="color:#64748b;">R:R &nbsp;</span><span style="color:#e8eaf6;font-weight:600;">{fut_trade.risk_reward}</span></div>
    <div><span style="color:#64748b;">Lot &nbsp;</span><span style="color:#e8eaf6;font-weight:600;">{fut_trade.lot_size} units</span></div>
    <div><span style="color:#64748b;">Margin ≈ &nbsp;</span><span style="color:#e8eaf6;font-weight:600;">₹{fut_trade.margin_approx:,.0f}</span></div>
  </div>
  <div style="margin-top:10px;font-size:0.75rem;color:#64748b;border-top:1px solid rgba(255,255,255,0.05);padding-top:10px;">
    {fut_trade.reason}
  </div>
</div>
                        """, unsafe_allow_html=True)

                        # Pop-up toast for F&O signal
                        fno_key = f"fno_{fno_name}"
                        prev_fno = st.session_state["last_signal"].get(fno_key)
                        if prev_fno != fut_agg.overall and fut_agg.overall != "NEUTRAL":
                            emoji = "📈" if "BUY" in fut_agg.overall else "📉"
                            st.toast(f"{emoji} {fno_name} Futures: {fut_trade.action} at ₹{fut_trade.entry:,.0f} | SL: ₹{fut_trade.stop_loss:,.0f} | Tgt: ₹{fut_trade.target:,.0f}", icon=emoji)
                        st.session_state["last_signal"][fno_key] = fut_agg.overall

                    else:
                        st.info("No actionable futures trade right now — signals are mixed (NEUTRAL). Wait for a clearer setup.")

                    # ── Futures chart ──────────────────────────────────────
                    st.markdown("### 📊 Futures Price Chart")
                    st.plotly_chart(candle_chart(fut_df, f"{fno_name} Futures — Daily"), use_container_width=True)

                    st.divider()

                    # ── Options recommendation ─────────────────────────────
                    st.markdown("### 🎲 Options Trade Recommendation")

                    with st.spinner("Fetching ATM options premiums…"):
                        near_opts = get_atm_options(fno_name, futures_price, num_strikes=2)
                        opt_ltps  = {}
                        for o in near_opts:
                            ltp = get_option_ltp(client.smart_api, o["token"], o["symbol"], fno_name)
                            if ltp:
                                opt_ltps[o["token"]] = ltp

                    opt_trades = generate_options_trade(
                        overall_signal = fut_agg.overall,
                        signal_score   = fut_agg.score,
                        signal_summary = fut_agg.summary,
                        spot_price     = futures_price,
                        name           = fno_name,
                        near_options   = near_opts,
                        option_ltps    = opt_ltps,
                    )

                    if opt_trades:
                        for idx, ot in enumerate(opt_trades):
                            label = "ATM — Aggressive" if idx == 0 else "OTM — Conservative"
                            oc = "#22c55e" if ot.option_type == "CE" else "#f59e0b"
                            ob = "#052e16" if ot.option_type == "CE" else "#1c1004"
                            ob2 = "#166534" if ot.option_type == "CE" else "#78350f"
                            st.markdown(f"""
<div style="background:{ob};border:1px solid {ob2};border-radius:10px;padding:18px;margin:8px 0;">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;">
    <div style="display:flex;align-items:center;gap:10px;">
      <div style="background:{oc};color:#000;font-size:0.68rem;font-weight:800;padding:3px 10px;
           border-radius:4px;letter-spacing:0.06em;">BUY {ot.option_type}</div>
      <div style="color:#e8eaf6;font-size:0.9rem;font-weight:700;">{ot.symbol}</div>
    </div>
    <div style="font-size:0.72rem;color:#64748b;">{label}</div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-bottom:12px;">
    <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:10px;">
      <div style="font-size:0.62rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;">Buy Premium</div>
      <div style="font-size:1.1rem;font-weight:800;color:{oc};">₹{ot.entry:.1f}</div>
    </div>
    <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:10px;">
      <div style="font-size:0.62rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;">Stop Loss</div>
      <div style="font-size:1.1rem;font-weight:800;color:#ef4444;">₹{ot.stop_loss:.1f}</div>
      <div style="font-size:0.68rem;color:#94a3b8;">exit if premium drops</div>
    </div>
    <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:10px;">
      <div style="font-size:0.62rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;">Target</div>
      <div style="font-size:1.1rem;font-weight:800;color:#22c55e;">₹{ot.target:.1f}</div>
      <div style="font-size:0.68rem;color:#94a3b8;">book profit here</div>
    </div>
  </div>
  <div style="display:flex;gap:24px;font-size:0.8rem;">
    <div><span style="color:#64748b;">Lot &nbsp;</span><span style="color:#e8eaf6;font-weight:600;">{ot.lot_size} units</span></div>
    <div><span style="color:#64748b;">Max Loss &nbsp;</span><span style="color:#ef4444;font-weight:600;">₹{ot.max_loss:,.0f}</span></div>
  </div>
  <div style="margin-top:10px;font-size:0.72rem;color:#64748b;border-top:1px solid rgba(255,255,255,0.05);padding-top:10px;">
    {ot.reason}
  </div>
</div>
                            """, unsafe_allow_html=True)
                    elif fut_agg.overall == "NEUTRAL":
                        st.info("No options trade recommended — wait for a directional signal.")
                    else:
                        st.warning("Options LTP data unavailable right now. Market may be closed.")

                else:
                    st.warning(f"Not enough futures data for {fno_name} (need 50+ candles). Try again during market hours.")

    st.divider()
    st.caption("⚠️ F&O trading involves significant risk. These signals are algorithmic and NOT financial advice. Use proper position sizing and always set stop losses.")

# ── auto-refresh every 5 minutes ─────────────────────────────────────────────
import time as _time
if "last_refresh" not in st.session_state:
    st.session_state["last_refresh"] = _time.time()

if _time.time() - st.session_state["last_refresh"] > 300:
    st.session_state["last_refresh"] = _time.time()
    st.cache_data.clear()
    st.rerun()
