import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import yfinance as yf
import pickle
import json
import os
import warnings
warnings.filterwarnings('ignore')

from datetime import date, timedelta
from tensorflow.keras.models import load_model
from sklearn.preprocessing import MinMaxScaler

# ================================================
# PAGE CONFIGURATION
# ================================================
st.set_page_config(
    page_title="PSX Stock Prediction",
    page_icon="📈",
    layout="wide"
)

# ================================================
# LOAD MODELS
# ================================================
@st.cache_resource
def load_models():
    model  = load_model('models/OGDC_model.keras')
    scaler = pickle.load(
        open('data/OGDC_scaler.pkl', 'rb'))

    with open('data/config.json') as f:
        config = json.load(f)

    with open('data/results.json') as f:
        results = json.load(f)

    rf = pickle.load(open('models/rf_model.pkl', 'rb'))
    gb = pickle.load(open('models/gb_model.pkl', 'rb'))
    lr = pickle.load(open('models/lr_model.pkl', 'rb'))

    with open('data/ensemble_config.json') as f:
        ens_config = json.load(f)

    return (model, scaler, config,
            results, rf, gb, lr, ens_config)

# ================================================
# INDICATOR FUNCTIONS
# ================================================
def calculate_indicators(df):
    df = df.copy()

    df['Daily_Return'] = df['Close'].pct_change()
    df['Price_Range']  = df['High'] - df['Low']
    df['Direction']    = (
        df['Close'] > df['Open']).astype(int)

    df['SMA_10'] = df['Close'].rolling(10).mean()
    df['SMA_20'] = df['Close'].rolling(20).mean()
    df['SMA_50'] = df['Close'].rolling(50).mean()
    df['EMA_12'] = df['Close'].ewm(
        span=12, adjust=False).mean()
    df['EMA_26'] = df['Close'].ewm(
        span=26, adjust=False).mean()

    std_20            = df['Close'].rolling(20).std()
    df['BB_Upper']    = df['SMA_20'] + (std_20 * 2)
    df['BB_Lower']    = df['SMA_20'] - (std_20 * 2)
    df['BB_Width']    = df['BB_Upper'] - df['BB_Lower']
    df['BB_Position'] = ((df['Close'] - df['BB_Lower'])
                          / df['BB_Width'])

    df['MACD']        = df['EMA_12'] - df['EMA_26']
    df['MACD_Signal'] = df['MACD'].ewm(
        span=9, adjust=False).mean()
    df['MACD_Hist']   = df['MACD'] - df['MACD_Signal']

    delta    = df['Close'].diff()
    gains    = delta.where(delta > 0, 0)
    losses   = -delta.where(delta < 0, 0)
    avg_gain = gains.rolling(14).mean()
    avg_loss = losses.rolling(14).mean()
    rs       = avg_gain / avg_loss
    df['RSI_14'] = 100 - (100 / (1 + rs))

    low_min     = df['Low'].rolling(14).min()
    high_max    = df['High'].rolling(14).max()
    df['Stoch_K'] = ((df['Close'] - low_min) /
                      (high_max - low_min)) * 100
    df['Stoch_D'] = df['Stoch_K'].rolling(3).mean()

    hl           = df['High'] - df['Low']
    hpc          = abs(df['High'] -
                       df['Close'].shift(1))
    lpc          = abs(df['Low']  -
                       df['Close'].shift(1))
    tr           = pd.concat([hl, hpc, lpc],
                               axis=1).max(axis=1)
    df['ATR_14'] = tr.rolling(14).mean()

    df['Volume_MA_20'] = df['Volume'].rolling(20).mean()
    df['Volume_Ratio'] = (df['Volume'] /
                           df['Volume_MA_20'])

    obv = [0]
    for i in range(1, len(df)):
        if df['Close'].iloc[i] > df['Close'].iloc[i-1]:
            obv.append(obv[-1] + df['Volume'].iloc[i])
        elif df['Close'].iloc[i] < df['Close'].iloc[i-1]:
            obv.append(obv[-1] - df['Volume'].iloc[i])
        else:
            obv.append(obv[-1])
    df['OBV'] = obv

    df['SMA_Cross'] = np.where(
        df['SMA_10'] > df['SMA_20'], 1, -1)
    df['Price_vs_SMA20'] = ((df['Close'] -
        df['SMA_20']) / df['SMA_20'] * 100)

    return df

# ================================================
# PREDICTION FUNCTION
# ================================================
def get_prediction(ticker, model, scaler,
                    config, results,
                    rf, gb, lr, ens_config):
    end   = date.today().strftime('%Y-%m-%d')
    start = (date.today() -
              timedelta(days=200)).strftime('%Y-%m-%d')

    df = yf.download(ticker, start=start,
                      end=end, progress=False)

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)

    if len(df) < 60:
        return None, None

    df = calculate_indicators(df)
    df = df.dropna()

    features  = config['features']
    features  = [f for f in features
                  if f in df.columns]
    seq_len   = config['seq_len']
    last_data = df[features].values[-seq_len:]

    if len(last_data) < seq_len:
        return None, None

    last_scaled = scaler.transform(last_data)
    X_input     = last_scaled.reshape(
        1, seq_len, len(features))
    X_flat      = last_scaled.reshape(1, -1)

    # Get probabilities from all models
    lstm_prob = float(model.predict(
        X_input, verbose=0)[0][0])
    rf_prob   = float(rf.predict_proba(X_flat)[0][1])
    gb_prob   = float(gb.predict_proba(X_flat)[0][1])
    lr_prob   = float(lr.predict_proba(X_flat)[0][1])

    w = ens_config['weights']
    ensemble_prob = (
        rf_prob   * w['rf']   +
        gb_prob   * w['gb']   +
        lr_prob   * w['lr']   +
        lstm_prob * w['lstm']
    )

    threshold  = ens_config['threshold']
    direction  = "UP" if ensemble_prob >= threshold \
                 else "DOWN"
    confidence = (ensemble_prob if
                   ensemble_prob >= threshold
                   else 1 - ensemble_prob) * 100

    indicators = {
        'price'      : float(df['Close'].iloc[-1]),
        'rsi'        : float(df['RSI_14'].iloc[-1]),
        'macd'       : float(df['MACD'].iloc[-1]),
        'bb_pos'     : float(df['BB_Position'].iloc[-1]),
        'vol_ratio'  : float(df['Volume_Ratio'].iloc[-1]),
        'sma_20'     : float(df['SMA_20'].iloc[-1]),
        'daily_ret'  : float(df['Daily_Return'].iloc[-1])
    }

    prediction = {
        'direction'   : direction,
        'confidence'  : confidence,
        'probability' : ensemble_prob,
        'lstm_prob'   : lstm_prob,
        'rf_prob'     : rf_prob,
        'gb_prob'     : gb_prob
    }

    return df, prediction, indicators

# ================================================
# MAIN APP
# ================================================
def main():
    # Header
    st.title("📈 PSX Stock Prediction System")
    st.markdown("**AI-powered stock direction prediction "
                "for Pakistan Stock Exchange**")
    st.divider()

    # Load models
    try:
        (model, scaler, config, results,
         rf, gb, lr, ens_config) = load_models()
        st.success("Models loaded successfully!")
    except Exception as e:
        st.error(f"Error loading models: {e}")
        st.stop()

    # Sidebar
    st.sidebar.title("⚙️ Settings")

    psx_stocks = {
        "OGDC - Oil & Gas Dev Corp"    : "OGDC.KA",
        "HBL - Habib Bank"             : "HBL.KA",
        "LUCK - Lucky Cement"          : "LUCK.KA",
        "PSO - Pakistan State Oil"     : "PSO.KA",
        "ENGRO - Engro Corporation"    : "ENGRO.KA",
        "UBL - United Bank"            : "UBL.KA",
        "MCB - MCB Bank"               : "MCB.KA",
        "HUBC - Hub Power"             : "HUBC.KA",
    }

    selected = st.sidebar.selectbox(
        "Select Stock",
        list(psx_stocks.keys())
    )

    custom = st.sidebar.text_input(
        "Or enter custom ticker (e.g. TRG.KA)",
        ""
    )

    ticker = custom if custom else psx_stocks[selected]
    name   = ticker.replace('.KA', '')

    days = st.sidebar.slider(
        "Chart history (days)", 30, 365, 180)

    predict_btn = st.sidebar.button(
        "🔮 Get Prediction", type="primary",
        use_container_width=True)

    # Main content
    if predict_btn:
        with st.spinner(f"Analyzing {name}..."):
            try:
                result = get_prediction(
                    ticker, model, scaler,
                    config, results,
                    rf, gb, lr, ens_config)

                if result[0] is None:
                    st.error("Not enough data")
                    return

                df, prediction, indicators = result

                # === PREDICTION RESULT ===
                st.subheader(f"🎯 Prediction for {name}")

                col1, col2, col3, col4 = st.columns(4)

                direction = prediction['direction']
                color     = "green" if direction == "UP" \
                            else "red"
                arrow     = "↑" if direction == "UP" \
                            else "↓"

                col1.metric(
                    "5-Day Direction",
                    f"{arrow} {direction}",
                    f"{prediction['confidence']:.1f}% confident"
                )
                col2.metric(
                    "Current Price",
                    f"PKR {indicators['price']:.2f}",
                    f"{indicators['daily_ret']*100:.2f}% today"
                )
                col3.metric(
                    "RSI (14)",
                    f"{indicators['rsi']:.1f}",
                    "Overbought" if indicators['rsi'] > 70
                    else "Oversold" if indicators['rsi'] < 30
                    else "Neutral"
                )
                col4.metric(
                    "Volume Ratio",
                    f"{indicators['vol_ratio']:.2f}x",
                    "Above normal" if indicators['vol_ratio'] > 1.5
                    else "Normal"
                )

                st.divider()

                # === MODEL AGREEMENT ===
                st.subheader("🤝 Model Agreement")
                mc1, mc2, mc3, mc4 = st.columns(4)

                mc1.metric("LSTM",
                           f"{prediction['lstm_prob']*100:.1f}%",
                           "prob UP")
                mc2.metric("Random Forest",
                           f"{prediction['rf_prob']*100:.1f}%",
                           "prob UP")
                mc3.metric("Gradient Boost",
                           f"{prediction['gb_prob']*100:.1f}%",
                           "prob UP")
                mc4.metric("Ensemble",
                           f"{prediction['probability']*100:.1f}%",
                           "final prob UP")

                st.divider()

                # === PRICE CHART ===
                st.subheader(f"📊 {name} Price Chart")

                df_chart = df.tail(days)

                fig = go.Figure()

                # Candlestick
                fig.add_trace(go.Candlestick(
                    x=df_chart.index,
                    open=df_chart['Open'],
                    high=df_chart['High'],
                    low=df_chart['Low'],
                    close=df_chart['Close'],
                    name='Price'
                ))

                # SMA lines
                fig.add_trace(go.Scatter(
                    x=df_chart.index,
                    y=df_chart['SMA_20'],
                    name='SMA 20',
                    line=dict(color='orange', width=1)
                ))
                fig.add_trace(go.Scatter(
                    x=df_chart.index,
                    y=df_chart['SMA_50'],
                    name='SMA 50',
                    line=dict(color='red', width=1)
                ))

                # Bollinger Bands
                fig.add_trace(go.Scatter(
                    x=df_chart.index,
                    y=df_chart['BB_Upper'],
                    name='BB Upper',
                    line=dict(color='gray',
                               width=1, dash='dash'),
                    opacity=0.5
                ))
                fig.add_trace(go.Scatter(
                    x=df_chart.index,
                    y=df_chart['BB_Lower'],
                    name='BB Lower',
                    line=dict(color='gray',
                               width=1, dash='dash'),
                    fill='tonexty',
                    fillcolor='rgba(128,128,128,0.1)',
                    opacity=0.5
                ))

                fig.update_layout(
                    title=f'{name} Price History',
                    yaxis_title='Price (PKR)',
                    xaxis_title='Date',
                    height=500,
                    xaxis_rangeslider_visible=False
                )
                st.plotly_chart(fig,
                                use_container_width=True)

                # === INDICATORS CHART ===
                st.subheader("📉 Technical Indicators")

                tab1, tab2, tab3 = st.tabs([
                    "RSI", "MACD", "Volume"])

                with tab1:
                    fig_rsi = go.Figure()
                    fig_rsi.add_trace(go.Scatter(
                        x=df_chart.index,
                        y=df_chart['RSI_14'],
                        name='RSI',
                        line=dict(color='purple',
                                   width=1.5)
                    ))
                    fig_rsi.add_hline(y=70,
                        line_dash='dash',
                        line_color='red',
                        annotation_text='Overbought')
                    fig_rsi.add_hline(y=30,
                        line_dash='dash',
                        line_color='green',
                        annotation_text='Oversold')
                    fig_rsi.update_layout(
                        height=300,
                        yaxis_range=[0, 100])
                    st.plotly_chart(
                        fig_rsi,
                        use_container_width=True)

                with tab2:
                    fig_macd = go.Figure()
                    fig_macd.add_trace(go.Scatter(
                        x=df_chart.index,
                        y=df_chart['MACD'],
                        name='MACD',
                        line=dict(color='blue',
                                   width=1.5)
                    ))
                    fig_macd.add_trace(go.Scatter(
                        x=df_chart.index,
                        y=df_chart['MACD_Signal'],
                        name='Signal',
                        line=dict(color='red',
                                   width=1.5)
                    ))
                    colors = ['green'
                               if v >= 0 else 'red'
                               for v in df_chart['MACD_Hist']]
                    fig_macd.add_trace(go.Bar(
                        x=df_chart.index,
                        y=df_chart['MACD_Hist'],
                        name='Histogram',
                        marker_color=colors,
                        opacity=0.6
                    ))
                    fig_macd.update_layout(height=300)
                    st.plotly_chart(
                        fig_macd,
                        use_container_width=True)

                with tab3:
                    fig_vol = go.Figure()
                    fig_vol.add_trace(go.Bar(
                        x=df_chart.index,
                        y=df_chart['Volume'],
                        name='Volume',
                        marker_color='steelblue',
                        opacity=0.6
                    ))
                    fig_vol.add_trace(go.Scatter(
                        x=df_chart.index,
                        y=df_chart['Volume_MA_20'],
                        name='20-day MA',
                        line=dict(color='red',
                                   width=2)
                    ))
                    fig_vol.update_layout(height=300)
                    st.plotly_chart(
                        fig_vol,
                        use_container_width=True)

                # === SIGNAL SUMMARY ===
                st.divider()
                st.subheader("📋 Signal Summary")

                signals = {
                    'RSI Signal'   :
                        'SELL (Overbought)'
                        if indicators['rsi'] > 70
                        else 'BUY (Oversold)'
                        if indicators['rsi'] < 30
                        else 'NEUTRAL',
                    'MACD Signal'  :
                        'BUY' if indicators['macd'] > 0
                        else 'SELL',
                    'BB Signal'    :
                        'SELL (Near Upper Band)'
                        if indicators['bb_pos'] > 0.8
                        else 'BUY (Near Lower Band)'
                        if indicators['bb_pos'] < 0.2
                        else 'NEUTRAL',
                    'Volume Signal':
                        'HIGH ACTIVITY'
                        if indicators['vol_ratio'] > 1.5
                        else 'LOW ACTIVITY',
                    'AI Prediction':
                        f"{arrow} {direction} "
                        f"({prediction['confidence']:.1f}%)"
                }

                for signal, value in signals.items():
                    col_a, col_b = st.columns([1, 2])
                    col_a.write(f"**{signal}**")
                    color_map = {
                        'BUY'    : '🟢',
                        'SELL'   : '🔴',
                        'NEUTRAL': '🟡',
                        'HIGH'   : '🔵',
                        'LOW'    : '⚪',
                        '↑'      : '🟢',
                        '↓'      : '🔴'
                    }
                    icon = '🟡'
                    for key, emoji in color_map.items():
                        if key in value:
                            icon = emoji
                            break
                    col_b.write(f"{icon} {value}")

            except Exception as e:
                st.error(f"Error: {e}")
                st.exception(e)

    else:
        # Welcome screen
        st.info(
            "👈 Select a stock from the sidebar "
            "and click **Get Prediction**"
        )

        st.subheader("ℹ️ About This System")

        col1, col2, col3 = st.columns(3)

        col1.info(
            "**📊 Technical Analysis**\n\n"
            "Uses 17 indicators including RSI, "
            "MACD, Bollinger Bands, SMA, EMA, "
            "Stochastic, ATR, and Volume signals"
        )

        col2.success(
            "**🤖 Ensemble AI Model**\n\n"
            "Combines LSTM Neural Network, "
            "Random Forest, Gradient Boosting, "
            "and Logistic Regression for "
            "better accuracy"
        )

        col3.warning(
            "**⚠️ Disclaimer**\n\n"
            "This tool is for educational purposes. "
            "Stock prediction is inherently uncertain. "
            "Always do your own research before "
            "making investment decisions."
        )

if __name__ == "__main__":
    main()