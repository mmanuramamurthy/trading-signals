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
    page_title="NSE/BSE Signal Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .block-container { padding-top: 1rem; }
    .overall-banner { padding: 14px 24px; border-radius: 10px; text-align: center; margin-bottom: 8px; }
    .stMetric { background: #1e1e2e; border-radius: 8px; padding: 8px; }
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

DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"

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
def candle_chart(df: pd.DataFrame, title: str) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        vertical_spacing=0.03, row_heights=[0.75, 0.25])
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["open"], high=df["high"],
        low=df["low"], close=df["close"], name="Price",
        increasing_line_color="#00c853", decreasing_line_color="#ff1744",
    ), row=1, col=1)
    colors = ["#00c853" if c >= o else "#ff1744" for c, o in zip(df["close"], df["open"])]
    fig.add_trace(go.Bar(x=df.index, y=df["volume"], name="Volume",
                         marker_color=colors, opacity=0.7), row=2, col=1)
    fig.update_layout(title=title, template="plotly_dark",
                      xaxis_rangeslider_visible=False, height=480,
                      showlegend=False, margin=dict(l=0, r=0, t=36, b=0))
    return fig


def rsi_chart(df: pd.DataFrame) -> go.Figure:
    from signals.technical import _rsi
    rsi = _rsi(df["close"], 14)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=rsi, line=dict(color="#7c4dff"), name="RSI"))
    fig.add_hline(y=70, line_dash="dash", line_color="red")
    fig.add_hline(y=30, line_dash="dash", line_color="green")
    fig.add_hline(y=50, line_dash="dot", line_color="gray")
    fig.update_layout(template="plotly_dark", height=220, title="RSI (14)",
                      yaxis=dict(range=[0, 100]), margin=dict(l=0, r=0, t=30, b=0), showlegend=False)
    return fig


def macd_chart(df: pd.DataFrame) -> go.Figure:
    from signals.technical import _macd
    macd, sig_line, hist = _macd(df["close"])
    colors = ["#00c853" if v >= 0 else "#ff1744" for v in hist]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=macd,     name="MACD",   line=dict(color="#2196f3")))
    fig.add_trace(go.Scatter(x=df.index, y=sig_line, name="Signal", line=dict(color="#ff9800")))
    fig.add_trace(go.Bar(x=df.index, y=hist, name="Hist", marker_color=colors))
    fig.update_layout(template="plotly_dark", height=220, title="MACD (12, 26, 9)",
                      margin=dict(l=0, r=0, t=30, b=0))
    return fig


def bb_chart(df: pd.DataFrame) -> go.Figure:
    from signals.technical import _bbands
    upper, mid, lower = _bbands(df["close"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=df["close"], name="Close",
                             line=dict(color="white", width=1)))
    fig.add_trace(go.Scatter(x=df.index, y=upper, name="Upper",
                             line=dict(color="rgba(255,100,100,0.6)", dash="dot")))
    fig.add_trace(go.Scatter(x=df.index, y=lower, name="Lower",
                             line=dict(color="rgba(100,255,100,0.6)", dash="dot"),
                             fill="tonexty", fillcolor="rgba(100,100,255,0.05)"))
    fig.update_layout(template="plotly_dark", height=220, title="Bollinger Bands (20, 2)",
                      margin=dict(l=0, r=0, t=30, b=0))
    return fig


# ── signal badge helpers ──────────────────────────────────────────────────────
def signal_color(s: str) -> str:
    return "#00c853" if "BUY" in s else ("#ff1744" if "SELL" in s else "#888")


def signal_bg(s: str) -> str:
    return "#0a2e14" if "BUY" in s else ("#2e0a0a" if "SELL" in s else "#1a1a1a")


def signal_icon(s: str) -> str:
    icons = {"STRONG BUY": "🟢🟢", "BUY": "🟢", "NEUTRAL": "⚪", "SELL": "🔴", "STRONG SELL": "🔴🔴"}
    return icons.get(s, "⚪")


# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📈 Signal Dashboard")

    if DEMO_MODE:
        st.info("📊 **Demo Mode** — using simulated data\n\nSet `DEMO_MODE=false` and add Angel One credentials in `.env` for live data.")
    elif not os.getenv("ANGEL_API_KEY"):
        st.warning("⚠️ No credentials found.\nCopy `.env.example` → `.env` and fill in your Angel One API details, or set `DEMO_MODE=true`.")

    st.divider()
    sel_stock = st.selectbox("Stock / Index", list(STOCKS.keys()))
    sel_interval = st.selectbox("Timeframe", list(INTERVALS.keys()), index=3)

    st.divider()
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption(f"Auto-refresh every 5 min · {datetime.now().strftime('%H:%M:%S')}")

stock = STOCKS[sel_stock]
interval = INTERVALS[sel_interval]

# ── load data ─────────────────────────────────────────────────────────────────
with st.spinner(f"Loading {sel_stock}…"):
    df = load_data(sel_stock, stock["token"], stock["exchange"], interval["api"], interval["days"])

if df is None or df.empty:
    st.error("Could not load data. Check your `.env` file or enable `DEMO_MODE=true`.")
    st.stop()

# ── header metrics ────────────────────────────────────────────────────────────
st.title(f"{sel_stock}  ·  {sel_interval}")

curr = df["close"].iloc[-1]
prev = df["close"].iloc[-2]
chg = curr - prev
chg_pct = chg / prev * 100

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Price", f"₹{curr:,.2f}", f"{chg:+.2f} ({chg_pct:+.2f}%)")
c2.metric("High", f"₹{df['high'].iloc[-1]:,.2f}")
c3.metric("Low",  f"₹{df['low'].iloc[-1]:,.2f}")
c4.metric("Open", f"₹{df['open'].iloc[-1]:,.2f}")
vol = df["volume"].iloc[-1]
c5.metric("Volume", f"{vol/1e6:.2f}M" if vol >= 1e6 else f"{vol/1e3:.1f}K")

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
<div class="overall-banner" style="background:{signal_bg(agg.overall)};
     border:2px solid {signal_color(agg.overall)};">
  <h1 style="color:{signal_color(agg.overall)};margin:0;font-size:2rem;">
    {signal_icon(agg.overall)} {agg.overall}
  </h1>
  <p style="color:#888;margin:4px 0 0;">
    {agg.summary} &nbsp;|&nbsp; Confidence: <b>{agg.confidence:.0f}%</b>
  </p>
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

    if tech:
        st.subheader("Technical Signals")
        cols = st.columns(len(tech))
        for i, s in enumerate(tech):
            with cols[i]:
                st.markdown(f"""
                <div style="background:{signal_bg(s.signal)};border-radius:8px;padding:10px;text-align:center;">
                  <div style="color:{signal_color(s.signal)};font-weight:bold;font-size:1.1rem;">
                    {signal_icon(s.signal)} {s.signal}
                  </div>
                  <div style="color:#ccc;font-size:.85rem;margin-top:4px;">{s.name}</div>
                  <div style="color:#888;font-size:.75rem;margin-top:2px;">{s.description[:45]}</div>
                </div>
                """, unsafe_allow_html=True)

    if patterns:
        st.subheader("Active Chart Patterns")
        for p in patterns:
            stars = "⭐" * p.strength
            icon = "🟢" if p.signal == "BUY" else ("🔴" if p.signal == "SELL" else "⚪")
            st.info(f"{icon} **{p.name}** {stars} — {p.description}")

    if volume:
        st.subheader("Volume Signals")
        v_cols = st.columns(len(volume))
        for i, vs in enumerate(volume):
            with v_cols[i]:
                st.markdown(f"""
                <div style="background:{signal_bg(vs.signal)};border-radius:8px;padding:10px;text-align:center;">
                  <div style="color:{signal_color(vs.signal)};font-weight:bold;">{signal_icon(vs.signal)} {vs.signal}</div>
                  <div style="color:#ccc;font-size:.85rem;">{vs.name}</div>
                  <div style="color:#888;font-size:.75rem;">{vs.description[:50]}</div>
                </div>
                """, unsafe_allow_html=True)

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
                                     line=dict(color="white", width=1)))
        fig_ema.add_trace(go.Scatter(x=df.index, y=e9,  name="EMA9",  line=dict(color="#ff9800")))
        fig_ema.add_trace(go.Scatter(x=df.index, y=e21, name="EMA21", line=dict(color="#2196f3")))
        fig_ema.add_trace(go.Scatter(x=df.index, y=e50, name="EMA50", line=dict(color="#9c27b0")))
        fig_ema.update_layout(template="plotly_dark", height=220, title="EMA 9 / 21 / 50",
                              margin=dict(l=0, r=0, t=30, b=0))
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
            marker_colors=["#00c853", "#ff1744", "#555"],
            hole=0.5,
            textinfo="label+percent",
        ))
        fig_pie.update_layout(template="plotly_dark", height=300,
                              title="Signal Distribution", showlegend=False,
                              margin=dict(l=0, r=0, t=36, b=0))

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
                        {"range": [0,  35], "color": "#2e0a0a"},
                        {"range": [35, 65], "color": "#1a1a1a"},
                        {"range": [65, 100], "color": "#0a2e14"},
                    ],
                    "threshold": {"line": {"color": "white", "width": 2}, "value": 50},
                },
                title={"text": f"Signal Meter<br>{agg.overall}",
                       "font": {"color": signal_color(agg.overall)}},
            ))
            fig_gauge.update_layout(template="plotly_dark", height=300,
                                    margin=dict(l=0, r=0, t=0, b=0))
            st.plotly_chart(fig_gauge, use_container_width=True)

    st.caption("⚠️ These signals are for informational purposes only. Always do your own research before trading.")

# ── Tab 4: F&O Signals ────────────────────────────────────────────────────────
with tab_fno:
    from fno_client import get_near_month_futures, get_atm_options, get_futures_ohlcv, get_option_ltp
    from signals.fno import generate_futures_trade, generate_options_trade, compute_basis_signal

    FNO_NAMES = ["SENSEX", "NIFTY", "BANKNIFTY", "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK"]

    st.subheader("🎯 F&O Trade Recommendations")
    fno_col1, fno_col2 = st.columns([1, 3])
    with fno_col1:
        fno_name = st.selectbox("F&O Instrument", FNO_NAMES, key="fno_name")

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
                        action_color = "#00c853" if fut_trade.action == "BUY" else "#ff1744"
                        action_bg    = "#0a2e14" if fut_trade.action == "BUY" else "#2e0a0a"
                        st.markdown(f"""
<div style="background:{action_bg};border:2px solid {action_color};border-radius:12px;
     padding:20px;margin:12px 0;">
  <h2 style="color:{action_color};margin:0 0 12px;">
    {'📈' if fut_trade.action=='BUY' else '📉'} {fut_trade.action} {fut_trade.symbol}
  </h2>
  <table style="width:100%;color:#ccc;font-size:1rem;">
    <tr><td style="padding:4px 0;"><b>Entry</b></td><td style="color:{action_color};font-size:1.2rem;font-weight:bold;">
        ₹{fut_trade.entry:,.1f}</td></tr>
    <tr><td style="padding:4px 0;"><b>Stop Loss</b></td><td style="color:#ff1744;">
        ₹{fut_trade.stop_loss:,.1f} &nbsp;
        <span style="color:#888;font-size:.85rem;">
        ({abs(fut_trade.stop_loss - fut_trade.entry)/fut_trade.entry*100:.1f}% {'below' if fut_trade.action=='BUY' else 'above'})</span></td></tr>
    <tr><td style="padding:4px 0;"><b>Target</b></td><td style="color:#00c853;">
        ₹{fut_trade.target:,.1f} &nbsp;
        <span style="color:#888;font-size:.85rem;">
        ({abs(fut_trade.target - fut_trade.entry)/fut_trade.entry*100:.1f}% {'above' if fut_trade.action=='BUY' else 'below'})</span></td></tr>
    <tr><td style="padding:4px 0;"><b>Risk : Reward</b></td><td>{fut_trade.risk_reward}</td></tr>
    <tr><td style="padding:4px 0;"><b>Approx Margin</b></td><td>₹{fut_trade.margin_approx:,.0f}</td></tr>
    <tr><td style="padding:4px 0;"><b>Confidence</b></td><td>{fut_trade.confidence}</td></tr>
    <tr><td style="padding:4px 0;"><b>Based on</b></td><td style="color:#888;font-size:.85rem;">{fut_trade.reason}</td></tr>
  </table>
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
                            label = "🎯 Aggressive (ATM)" if idx == 0 else "🛡️ Conservative (OTM)"
                            opt_color = "#00c853" if ot.option_type == "CE" else "#ff9800"
                            opt_bg    = "#0a2e14" if ot.option_type == "CE" else "#1e1200"
                            st.markdown(f"""
<div style="background:{opt_bg};border:2px solid {opt_color};border-radius:12px;
     padding:16px;margin:8px 0;">
  <h3 style="color:{opt_color};margin:0 0 10px;">{label} — BUY {ot.symbol}</h3>
  <table style="width:100%;color:#ccc;font-size:.95rem;">
    <tr><td style="padding:3px 0;width:140px;"><b>Buy Premium</b></td>
        <td style="color:{opt_color};font-size:1.1rem;font-weight:bold;">₹{ot.entry:.1f}</td></tr>
    <tr><td style="padding:3px 0;"><b>Stop Loss</b></td>
        <td style="color:#ff1744;">₹{ot.stop_loss:.1f} &nbsp;<span style="color:#888;font-size:.8rem;">(exit if premium drops here)</span></td></tr>
    <tr><td style="padding:3px 0;"><b>Target</b></td>
        <td style="color:#00c853;">₹{ot.target:.1f} &nbsp;<span style="color:#888;font-size:.8rem;">(book profit here)</span></td></tr>
    <tr><td style="padding:3px 0;"><b>Lot Size</b></td><td>{ot.lot_size} units</td></tr>
    <tr><td style="padding:3px 0;"><b>Max Loss</b></td>
        <td style="color:#ff4444;">₹{ot.max_loss:,.0f} &nbsp;<span style="color:#888;font-size:.8rem;">(if option expires worthless)</span></td></tr>
    <tr><td style="padding:3px 0;"><b>Based on</b></td>
        <td style="color:#888;font-size:.85rem;">{ot.reason}</td></tr>
  </table>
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
