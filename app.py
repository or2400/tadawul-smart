import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator

# إعدادات الصفحة
st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #ffffff; direction: rtl; text-align: right; }
    .signal-buy { background-color: #1b4332; color: #40c057; padding: 12px; border-radius: 6px; text-align: center; font-weight: bold; font-size: 18px; margin-bottom: 10px; }
    .signal-sell { background-color: #4a151b; color: #fa5252; padding: 12px; border-radius: 6px; text-align: center; font-weight: bold; font-size: 18px; margin-bottom: 10px; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: right;'>المساعد الذكي للتداول والتحليل الفني</h2>", unsafe_allow_html=True)

# قاموس تصنيف الأسواق الشامل (مطابق للصورة)
MARKETS = {
    "الكل": {
        "PEPE - عملة بيبي": "PEPE24478-USD",
        "Bitcoin - بيتكوين": "BTC-USD",
        "Ethereum - إيثيريوم": "ETH-USD",
        "Gold - الذهب": "GC=F",
        "Silver - الفضة": "SI=F",
        "Crude Oil - النفط الخام": "CL=F",
        "EUR/USD - يورو / دولار": "EURUSD=X",
        "USD/SAR - دولار / ريال": "SAR=X",
        "TASI - مؤشر تاسي السعودي": "^TASI.SR",
        "S&P 500 - مؤشر إس آند بي": "^GSPC",
        "NASDAQ - مؤشر ناسداك": "^IXIC",
        "أرامكو السعودية (2222)": "2222.SR",
        "مصرف الراجحي (1120)": "1120.SR",
        "Apple - آبل": "AAPL",
        "NVIDIA - إنفيديا": "NVDA",
        "SPY - صندوق S&P 500": "SPY",
        "QQQ - صندوق ناسداك": "QQQ"
    },
    "العملات المشفرة": {
        "PEPE - عملة بيبي": "PEPE24478-USD",
        "Bitcoin - بيتكوين": "BTC-USD",
        "Ethereum - إيثيريوم": "ETH-USD",
        "Solana - سولانا": "SOL-USD",
        "XRP - ريبل": "XRP-USD",
        "Dogecoin - دوجكوين": "DOGE-USD"
    },
    "الأسهم": {
        "أرامكو السعودية (2222)": "2222.SR",
        "مصرف الراجحي (1120)": "1120.SR",
        "STC - الاتصالات السعودية": "7010.SR",
        "Apple - آبل": "AAPL",
        "NVIDIA - إنفيديا": "NVDA",
        "Tesla - تسلا": "TSLA",
        "Microsoft - مايكروسوفت": "MSFT"
    },
    "السلع": {
        "Gold - الذهب": "GC=F",
        "Silver - الفضة": "SI=F",
        "Crude Oil - النفط الخام": "CL=F",
        "Natural Gas - الغاز الطبيعي": "NG=F",
        "Copper - النحاس": "HG=F"
    },
    "الفوركس": {
        "EUR/USD - يورو / دولار": "EURUSD=X",
        "GBP/USD - باوند / دولار": "GBPUSD=X",
        "USD/JPY - دولار / ين": "USDJPY=X",
        "USD/SAR - دولار / ريال": "SAR=X",
        "XAU/USD - الذهب مقابل الدولار": "GC=F"
    },
    "المؤشرات": {
        "TASI - مؤشر تاسي السعودي": "^TASI.SR",
        "S&P 500 - مؤشر إس آند بي": "^GSPC",
        "NASDAQ - مؤشر ناسداك": "^IXIC",
        "Dow Jones - داو جونز": "^DJI"
    },
    "صندوق الاستثمار المتداول": {
        "SPY - صندوق SPDR S&P 500": "SPY",
        "QQQ - صندوق Invesco QQQ": "QQQ",
        "GLD - صندوق الذهب": "GLD",
        "IWM - صندوق راسل 2000": "IWM"
    }
}

# شريط التحكم العلوي (اكتشف الأسواق + اختيار الأصل + البحث اليدوي)
col1, col2, col3, col4, col5 = st.columns([1.5, 2, 1.5, 1, 1])

with col1:
    selected_category = st.selectbox("اكتشف الأسواق", list(MARKETS.keys()))

with col2:
    assets_dict = MARKETS[selected_category]
    selected_asset_name = st.selectbox("اختر الأصل", list(assets_dict.keys()))
    symbol = assets_dict[selected_asset_name]

with col3:
    custom_symbol = st.text_input("أو ابحث برمز مخصص", placeholder="مثال: BTC-USD أو 2222.SR")
    if custom_symbol.strip():
        # تصحيح تلقائي للرموز إذا كتبها المستخدم بشرطة مائلة أو حروف صغيرة
        clean_sym = custom_symbol.strip().upper().replace("/", "-")
        if clean_sym == "PEPE-USD":
            clean_sym = "PEPE24478-USD"
        symbol = clean_sym

with col4:
    timeframe = st.selectbox("الإطار الزمني", ["15m", "1h", "1d"], index=1)

with col5:
    period = st.selectbox("المدة", ["5d", "1mo", "3mo", "1y"], index=1)

# جلب البيانات
@st.cache_data(ttl=60)
def get_data(ticker, p, tf):
    df = yf.download(ticker, period=p, interval=tf, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

df = get_data(symbol, period, timeframe)

if not df.empty and len(df) > 25:
    # حساب المؤشرات الفنية
    df['RSI'] = RSIIndicator(close=df['Close'], window=14).rsi()
    macd = MACD(close=df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    df['EMA_20'] = EMAIndicator(close=df['Close'], window=20).ema_indicator()
    df['EMA_50'] = EMAIndicator(close=df['Close'], window=50).ema_indicator()

    # منطق الذكاء الاصطناعي لتحديد نقاط الدخول والخروج (اللون الأصفر)
    df['Signal'] = 0
    for i in range(1, len(df)):
        if (df['EMA_20'].iloc[i] > df['EMA_50'].iloc[i] and df['RSI'].iloc[i] < 68 and df['MACD'].iloc[i] > df['MACD_Signal'].iloc[i]) and \
           (df['EMA_20'].iloc[i-1] <= df['EMA_50'].iloc[i-1] or df['RSI'].iloc[i-1] < 38):
            df.loc[df.index[i], 'Signal'] = 1
        elif (df['EMA_20'].iloc[i] < df['EMA_50'].iloc[i] and df['RSI'].iloc[i] > 32 and df['MACD'].iloc[i] < df['MACD_Signal'].iloc[i]) and \
             (df['EMA_20'].iloc[i-1] >= df['EMA_50'].iloc[i-1] or df['RSI'].iloc[i-1] > 68):
            df.loc[df.index[i], 'Signal'] = -1

    last_row = df.iloc[-1]
    current_price = float(last_row['Close'])
    current_rsi = float(last_row['RSI'])
    price_fmt = ".8f" if current_price < 0.01 else (".4f" if current_price < 1 else ".2f")

    # تقييم الاتجاه العام
    bullish_points = 0
    if current_price > last_row['EMA_20']: bullish_points += 1
    if last_row['EMA_20'] > last_row['EMA_50']: bullish_points += 1
    if last_row['MACD'] > last_row['MACD_Signal']: bullish_points += 1
    if 40 < current_rsi < 70: bullish_points += 1

    if bullish_points >= 3:
        st.markdown(f"<div class='signal-buy'>شراء (اتجاه صاعد) {bullish_points*25}% | السعر: {current_price:{price_fmt}}</div>", unsafe_allow_html=True)
        stop_loss = current_price * 0.98
        tp1 = current_price * 1.02
        tp2 = current_price * 1.04
    else:
        st.markdown(f"<div class='signal-sell'>بيع / انتظار (اتجاه هابط) {(4-bullish_points)*25}% | السعر: {current_price:{price_fmt}}</div>", unsafe_allow_html=True)
        stop_loss = current_price * 1.02
        tp1 = current_price * 0.98
        tp2 = current_price * 0.96

    # فصل الشموع العادية (أخضر/أحمر) عن شموع الدخول والخروج (أصفر)
    normal_df = df[df['Signal'] == 0]
    signal_df = df[df['Signal'] != 0]

    fig = go.Figure()

    # الشموع الخضراء والحمراء
    fig.add_trace(go.Candlestick(
        x=normal_df.index, open=normal_df['Open'], high=normal_df['High'],
        low=normal_df['Low'], close=normal_df['Close'],
        increasing_line_color='#00c853', decreasing_line_color='#ff1744',
        name='حركة السعر'
    ))

    # الشموع الصفراء (نقاط الدخول والخروج)
    fig.add_trace(go.Candlestick(
        x=signal_df.index, open=signal_df['Open'], high=signal_df['High'],
        low=signal_df['Low'], close=signal_df['Close'],
        increasing_line_color='#ffd600', decreasing_line_color='#ffd600',
        increasing_fillcolor='#ffd600', decreasing_fillcolor='#ffd600',
        name='نقطة دخول / خروج (أصفر)'
    ))

    # علامات الدخول والخروج
    buy_signals = df[df['Signal'] == 1]
    sell_signals = df[df['Signal'] == -1]

    fig.add_trace(go.Scatter(
        x=buy_signals.index, y=buy_signals['Low'] * 0.996,
        mode='markers+text', marker=dict(symbol='triangle-up', size=11, color='#ffd600'),
        text=['دخول'] * len(buy_signals), textposition='bottom center',
        textfont=dict(color='#ffd600', size=11), name='إشارة دخول'
    ))

    fig.add_trace(go.Scatter(
        x=sell_signals.index, y=sell_signals['High'] * 1.004,
        mode='markers+text', marker=dict(symbol='triangle-down', size=11, color='#ffd600'),
        text=['خروج'] * len(sell_signals), textposition='top center',
        textfont=dict(color='#ffd600', size=11), name='إشارة خروج'
    ))

    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='#0e1117',
        plot_bgcolor='#0e1117',
        height=520,
        xaxis_rangeslider_visible=False,
        dragmode='zoom',
        yaxis=dict(side='right', showgrid=True, gridcolor='#1f242d', tickformat=price_fmt),
        xaxis=dict(showgrid=True, gridcolor='#1f242d', title="المدة الزمنية"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )

    st.plotly_chart(fig, use_container_width=True, config={'scrollZoom': True, 'displayModeBar': True})

    # شريط المؤشرات والأهداف
    st.markdown("---")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("الهدف 1 🎯", f"{tp1:{price_fmt}}")
    m2.metric("الهدف 2 🎯", f"{tp2:{price_fmt}}")
    m3.metric("وقف الخسارة 🛑", f"{stop_loss:{price_fmt}}")
    m4.metric("مؤشر RSI 📊", f"{current_rsi:.2f}")

    # حاسبة حماية رأس المال
    st.markdown("<h4 style='color: #ffd600;'>حاسبة حماية رأس المال (مخاطرة 2% كحد أقصى)</h4>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        capital = st.number_input("رأس المال الكلي ($)", min_value=10.0, value=10000.0, step=100.0)
    with c2:
        risk_percent = st.number_input("نسبة المخاطرة (%)", min_value=0.5, max_value=10.0, value=2.0, step=0.5)
    with c3:
        risk_amount = capital * (risk_percent / 100)
        price_diff = abs(current_price - stop_loss)
        safe_quantity = risk_amount / price_diff if price_diff > 0 else 0
        st.info(f"**الكمية الآمنة:** {safe_quantity:,.2f} وحدة\n\n**مبلغ المخاطرة:** ${risk_amount:,.2f}")
else:
    st.warning("لم تتوفر بيانات كافية لهذا الإطار الزمني. جرّب تغيير الإطار الزمني إلى 1h أو 1d.")
