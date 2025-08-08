import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objs as go
from datetime import date, timedelta, datetime
from streamlit_autorefresh import st_autorefresh

# 🔁 Auto-refresh every 60 seconds
st_autorefresh(interval=60 * 1000, key="auto_refresh")

# ⚙️ Page Config
st.set_page_config(page_title="📈 Real-Time Stock Dashboard", layout="wide")

# 🏷️ Title
st.title("📊 Real-Time Stock Market Dashboard")

# ⏰ Last updated time
st.caption(f"⏰ Last updated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")

# 🧾 Sidebar Inputs
st.sidebar.header("Stock Selection")
symbols = st.sidebar.multiselect(
    "Choose stock symbols",
    ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'AMZN', 'META', 'NFLX', 'NVDA'],
    default=['META']
)

start_date = st.sidebar.date_input("Start Date", date.today() - timedelta(days=60))
end_date = st.sidebar.date_input("End Date", date.today())

st.sidebar.markdown("📊 Data provided by [Yahoo Finance](https://finance.yahoo.com)")

# -------------------------------------------------
# Data Loader with Timezone Fix
# -------------------------------------------------
@st.cache_data
def load_data(symbol, start, end):
    date_diff = (end - start).days
    
    if date_diff > 2:
        # Daily data
        data = yf.download(symbol, start=start, end=end + timedelta(days=1), interval="1d")
    else:
        # Intraday data for short ranges
        data = yf.download(symbol, period="7d", interval="1m")
        
        # Ensure datetime index is naive for comparison
        data.index = pd.to_datetime(data.index)
        if data.index.tz is not None:
            data.index = data.index.tz_convert(None)
        
        start_dt = pd.Timestamp(start).replace(tzinfo=None)
        end_dt = pd.Timestamp(end).replace(tzinfo=None) + timedelta(days=1)
        data = data[(data.index >= start_dt) & (data.index <= end_dt)]
    
    # Normalize index for both daily & intraday
    data.index = pd.to_datetime(data.index)
    if data.index.tz is not None:
        data.index = data.index.tz_convert(None)
    
    return data

# -------------------------------------------------
# Main Loop for Selected Symbols
# -------------------------------------------------
for symbol in symbols:
    st.subheader(f"📌 {symbol} Stock Overview")

    try:
        with st.spinner(f"Loading {symbol} data..."):
            data = load_data(symbol, start_date, end_date)

        if data.empty or data['Close'].dropna().empty:
            st.warning(f"No valid price data for {symbol} in the selected range.")
            continue

        # Extract ticker info safely
        ticker = yf.Ticker(symbol)
        try:
            info = ticker.info
        except Exception:
            info = {}

        last_row = data.iloc[-1]

        # ✅ Safe extraction
        current_price = info.get('currentPrice', float(last_row['Close']))
        day_low = info.get('dayLow', float(data['Low'].min()))
        day_high = info.get('dayHigh', float(data['High'].max()))
        volume = info.get('volume', int(last_row['Volume']))

        # Price change calculation
        price_change = 0
        if len(data) > 1:
            price_change = current_price - float(data['Close'].iloc[-2])

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💰 Current Price", f"${current_price:.2f}", f"{price_change:.2f}", delta_color="inverse")
        col2.metric("📉 Day Low", f"${day_low:.2f}")
        col3.metric("📈 Day High", f"${day_high:.2f}")
        col4.metric("📊 Volume", f"{volume:,}")

        # -------------------------------------------------
        # 📊 Tabs for Price & Moving Averages
        # -------------------------------------------------
        tab1, tab2 = st.tabs(["📈 Price Chart", "📊 Moving Averages"])

        with tab1:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=data.index, y=data['Close'],
                mode='lines', name='Close Price',
                line=dict(color='royalblue', width=2)
            ))
            fig.update_layout(
                title=f"{symbol} Closing Price",
                xaxis_title="Date", yaxis_title="Price (USD)",
                height=400, xaxis=dict(rangeslider=dict(visible=True))
            )
            st.plotly_chart(fig, use_container_width=True)

        with tab2:
            data['20-day MA'] = data['Close'].rolling(window=20, min_periods=1).mean()
            data['50-day MA'] = data['Close'].rolling(window=50, min_periods=1).mean()

            fig_ma = go.Figure()
            fig_ma.add_trace(go.Scatter(x=data.index, y=data['Close'], name="Close Price", line=dict(color='royalblue')))
            fig_ma.add_trace(go.Scatter(x=data.index, y=data['20-day MA'], name="20-day MA", line=dict(color='orange')))
            fig_ma.add_trace(go.Scatter(x=data.index, y=data['50-day MA'], name="50-day MA", line=dict(color='green')))
            fig_ma.update_layout(title=f"{symbol} - Moving Averages", height=400)
            st.plotly_chart(fig_ma, use_container_width=True)

        st.markdown("---")

    except Exception as e:
        st.error(f"❌ Error loading {symbol}: {str(e)}")
