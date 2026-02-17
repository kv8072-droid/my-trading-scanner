import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

# ================= PAGE CONFIG =================
st.set_page_config(layout="wide", page_title="Trend Sniper Pro Dashboard 📈")

# Professional TradingView UI Styling
st.markdown("""
<style>
    .stMetric { background-color: #ffffff; border: 1px solid #e0e3eb; padding: 15px; border-radius: 8px; }
    div[data-testid="stSidebar"] { background-color: #f8f9fb; border-right: 1px solid #e0e3eb; }
    .main { background-color: #ffffff; }
    .block-container { padding-top: 0.5rem; padding-left: 1rem; padding-right: 1rem; }
</style>
""", unsafe_allow_html=True)

# ================= NIFTY 50 LIST =================
NIFTY_50 = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS", 
    "BAJAJ-AUTO.NS", "BAJAJFINSV.NS", "BAJFINANCE.NS", "BHARTIARTL.NS", "BPCL.NS", 
    "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS", "DRREDDY.NS", 
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS", 
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "INDUSINDBK.NS", 
    "INFY.NS", "ITC.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LTIM.NS", "LT.NS", 
    "M&M.NS", "MARUTI.NS", "NESTLEIND.NS", "NTPC.NS", "ONGC.NS", "POWERGRID.NS", 
    "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS", "SUNPHARMA.NS", "TATACONSUM.NS", 
    "TATAMOTORS.NS", "TATASTEEL.NS", "TCS.NS", "TECHM.NS", "TITAN.NS", 
    "ULTRACEMCO.NS", "UPL.NS", "WIPRO.NS", "^NSEI", "^NSEBANK"
]

# ================= SIDEBAR SCANNER =================
st.sidebar.header("🔍 Smart Scanner")
symbol_select = st.sidebar.selectbox("Select Nifty 50 Stock", sorted(NIFTY_50))
custom_symbol = st.sidebar.text_input("Or Type custom (e.g. ZOMATO.NS)", "")
symbol = custom_symbol.upper() if custom_symbol else symbol_select

timeframe = st.sidebar.selectbox("Timeframe", ["1d", "1wk", "1mo"], index=0)
history = st.sidebar.selectbox("History", ["1y", "2y", "5y", "max"], index=1)

# ================= INDICATOR LOGIC =================
def get_indicators(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [str(col).capitalize() for col in df.columns]

    df['EMA20'] = df['Close'].ewm(span=20).mean()
    df['EMA50'] = df['Close'].ewm(span=50).mean()
    
    delta = df['Close'].diff()
    gain = delta.clip(lower=0); loss = -delta.clip(upper=0)
    rs = gain.rolling(14).mean() / loss.rolling(14).mean()
    df['RSI'] = 100 - (100 / (1 + rs))
    
    df['H-L'] = abs(df['High'] - df['Low'])
    df['H-PC'] = abs(df['High'] - df['Close'].shift(1))
    df['L-PC'] = abs(df['Low'] - df['Close'].shift(1))
    df['TR'] = df[['H-L', 'H-PC', 'L-PC']].max(axis=1)
    df['TR14'] = df['TR'].rolling(window=14).sum()
    df['+DM'] = np.where((df['High']-df['High'].shift(1)) > (df['Low'].shift(1)-df['Low']), df['High']-df['High'].shift(1), 0)
    df['-DM'] = np.where((df['Low'].shift(1)-df['Low']) > (df['High']-df['High'].shift(1)), df['Low'].shift(1)-df['Low'], 0)
    df['+DI'] = 100 * (df['+DM'].rolling(14).sum() / df['TR14'])
    df['-DI'] = 100 * (df['-DM'].rolling(14).sum() / df['TR14'])
    df['ADX'] = 100 * (abs(df['+DI'] - df['-DI']) / (df['+DI'] + df['-DI'])).rolling(14).mean()
    
    return df

def analyze_trend(row):
    try:
        adx, close, e20, e50, rsi = float(row['ADX']), float(row['Close']), float(row['EMA20']), float(row['EMA50']), float(row['RSI'])
        if adx < 25: return "SIDEWAYS 💤", "#787b86", "NO TRADE"
        if close > e20 > e50 and rsi > 50: return "STRONG UPTREND 🚀", "#26a69a", "BUY ZONE"
        if close < e20 < e50 and rsi < 50: return "STRONG DOWNTREND 🩸", "#ef5350", "SELL ZONE"
        return "NEUTRAL", "gray", "WAIT"
    except: return "LOADING...", "gray", "WAIT"

# ================= EXECUTION =================
try:
    data = yf.download(symbol, period=history, interval=timeframe, auto_adjust=True, progress=False)
    
    if data.empty:
        st.error("Data not found! Please check the symbol.")
    else:
        df = get_indicators(data)
        last = df.iloc[-1]
        trend, t_color, signal = analyze_trend(last)

        # Header Stats
        st.title(f"📊 {symbol}")
        c1, c2, c3 = st.columns(3)
        c1.metric("LTP", f"₹{float(last['Close']):.2f}")
        c2.markdown(f"**Trend:** <span style='color:{t_color}; font-size:24px; font-weight:bold;'>{trend}</span>", unsafe_allow_html=True)
        c3.metric("Action Signal", signal)

        # 🟢 THE MEGA CHART (80% Price Space)
        # Using 4 rows: Price (80%), Vol (5%), RSI (7.5%), ADX (7.5%)
        fig = make_subplots(rows=4, cols=1, shared_xaxes=True, 
                            vertical_spacing=0.01, 
                            row_heights=[0.8, 0.04, 0.08, 0.08]) 

        tv_green, tv_red = '#26a69a', '#ef5350'

        # Row 1: Main Candlestick Chart
        fig.add_trace(go.Candlestick(
            x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
            increasing_line_color=tv_green, decreasing_line_color=tv_red,
            increasing_fillcolor=tv_green, decreasing_fillcolor=tv_red,
            name="Price"
        ), row=1, col=1)
        
        # Moving Averages
        fig.add_trace(go.Scatter(x=df.index, y=df['EMA20'], line=dict(color='#2196f3', width=1.5), name="EMA 20"), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['EMA50'], line=dict(color='#ff9800', width=1.5), name="EMA 50"), row=1, col=1)

        # Row 2: Volume (Thin Bar)
        vol_colors = [tv_red if row['Open'] > row['Close'] else tv_green for i, row in df.iterrows()]
        fig.add_trace(go.Bar(x=df.index, y=df['Volume'], marker_color=vol_colors, name="Volume", opacity=0.8), row=2, col=1)

        # Row 3: RSI (Clean Panel)
        fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], line=dict(color='#787b86', width=1.5), name="RSI"), row=3, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color=tv_red, opacity=0.3, row=3, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color=tv_green, opacity=0.3, row=3, col=1)

        # Row 4: ADX Strength (Clean Panel - NO FILL)
        fig.add_trace(go.Scatter(x=df.index, y=df['ADX'], line=dict(color='#ff5252', width=2), name="ADX Strength"), row=4, col=1)
        fig.add_hline(y=25, line_dash="dash", line_color="#131722", opacity=0.3, row=4, col=1)

        # 🟢 LAYOUT SETTINGS (Height 1200px)
        last_date = df.index[-1]
        start_date = df.index[-100] if len(df) > 100 else df.index[0]

        fig.update_layout(
            height=1200, # Increased Height
            template="plotly_white",
            xaxis_rangeslider_visible=False,
            hovermode="x unified", # Cursor Data Box
            xaxis=dict(
                range=[start_date, last_date], # Default Zoom
                spikemode="across", spikesnap="cursor", showspikes=True, 
                spikedash="dash", spikethickness=1, spikecolor="#787b86"
            ),
            yaxis=dict(
                spikemode="across", showspikes=True, 
                spikedash="dash", spikethickness=1, spikecolor="#787b86"
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )

        # Professional Grid Style
        grid_config = dict(showgrid=True, gridwidth=1, gridcolor='#f0f3fa')
        fig.update_xaxes(**grid_config)
        fig.update_yaxes(**grid_config)
        
        # Hide volume axis labels
        fig.update_yaxes(showticklabels=False, row=2, col=1)

        st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error(f"Something went wrong: {str(e)}")
