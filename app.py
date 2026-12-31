import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
from ta.volatility import BollingerBands

# إعدادات الصفحة لتطابق التصميم الداكن في الصورة
st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #ffffff; direction: rtl; text-align: right; }
    .metric-card { background-color: #161b22; padding: 15px; border-radius: 8px; border: 1px solid #30363d; }
    .signal-buy { background-color: #1b4332; color: #40c057; padding: 10px; border-radius: 5px; text-align: center; font-weight: bold; }
    .signal-sell { background-color: #4a151b; color: #fa5252; padding: 10px; border-radius: 5px; text-align: center; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# العنوان الرئيسي
st.markdown("<h2 style='text-align: right;'>المساعد الذكي للتداول والتحليل الفني</h2>", unsafe_allow_html=True)

# شريط التحكم العلوي
col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
with col1:
    symbol = st.text_input("رمز العملة أو السهم (مثال: PEPE-USD, BTC-USD, 2222.SR)", value="PEPE-USD")
with col2:
    timeframe = st.selectbox("الإطار الزمني", ["15m", "1h", "4h", "1d"], index=1)
with col3:
    period = st.selectbox("المدة", ["5d", "1mo", "3mo", "1y"], index=1)
with col4:
    st.write("")
    refresh = st.button("تحديث البيانات 🔄")

# جلب البيانات وتحليلها
@st.cache_data(ttl=60)
def get_data(ticker, p, tf):
    df = yf.download(ticker, period=p, interval=tf, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

df = get_data(symbol, period, timeframe)

if not df.empty and len(df) > 30:
    # حساب المؤشرات الفنية للتحليل الدقيق
    df['RSI'] = RSIIndicator(close=df['Close'], window=14).rsi()
    macd = MACD(close=df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    df['EMA_20'] = EMAIndicator(close=df['Close'], window=20).ema_indicator()
    df['EMA_50'] = EMAIndicator(close=df['Close'], window=50).ema_indicator()
    bb = BollingerBands(close=df['Close'], window=20, window_dev=2)
    df['BB_High'] = bb.bollinger_hband()
    df['BB_Low'] = bb.bollinger_lband()

    # منطق الذكاء الاصطناعي لتحديد إشارات الدخول والخروج
    df['Signal'] = 0  # 1 للشراء، -1 للبيع
    for i in range(1, len(df)):
        # شروط الدخول (صاعد): تقاطع متوسطات أو ارتداد من تشبع بيعي مع زخم إيجابي
        if (df['EMA_20'].iloc[i] > df['EMA_50'].iloc[i] and df['RSI'].iloc[i] < 65 and df['MACD'].iloc[i] > df['MACD_Signal'].iloc[i]) and \
           (df['EMA_20'].iloc[i-1] <= df['EMA_50'].iloc[i-1] or df['RSI'].iloc[i-1] < 35):
            df.loc[df.index[i], 'Signal'] = 1
        # شروط الخروج (هابط): تقاطع سلبي أو تشبع شرائي
        elif (df['EMA_20'].iloc[i] < df['EMA_50'].iloc[i] and df['RSI'].iloc[i] > 35 and df['MACD'].iloc[i] < df['MACD_Signal'].iloc[i]) and \
             (df['EMA_20'].iloc[i-1] >= df['EMA_50'].iloc[i-1] or df['RSI'].iloc[i-1] > 70):
            df.loc[df.index[i], 'Signal'] = -1

    # تحليل الشمعة الحالية
    last_row = df.iloc[-1]
    current_price = float(last_row['Close'])
    current_rsi = float(last_row['RSI'])
    
    # تحديد الاتجاه العام ونسبة الثقة
    bullish_points = 0
    if current_price > last_row['EMA_20']: bullish_points += 1
    if last_row['EMA_20'] > last_row['EMA_50']: bullish_points += 1
    if last_row['MACD'] > last_row['MACD_Signal']: bullish_points += 1
    if 40 < current_rsi < 70: bullish_points += 1

    if bullish_points >= 3:
        trend = "شراء (اتجاه صاعد) 🟢"
        confidence = f"{bullish_points * 25}%"
        st.markdown(f"<div class='signal-buy'>{trend} - قوة الإشارة: {confidence} | السعر الحالي: {current_price:.8f}</div>", unsafe_allow_html=True)
        stop_loss = current_price * 0.98
        tp1 = current_price * 1.02
        tp2 = current_price * 1.04
    else:
        trend = "بيع / انتظار (اتجاه هابط) 🔴"
        confidence = f"{(4 - bullish_points) * 25}%"
        st.markdown(f"<div class='signal-sell'>{trend} - قوة الإشارة: {confidence} | السعر الحالي: {current_price:.8f}</div>", unsafe_allow_html=True)
        stop_loss = current_price * 1.02
        tp1 = current_price * 0.98
        tp2 = current_price * 0.96

    # فصل الشموع العادية عن شموع الدخول والخروج (اللون الأصفر)
    normal_df = df[df['Signal'] == 0]
    signal_df = df[df['Signal'] != 0]

    # بناء الرسم البياني التفاعلي (يدعم التكبير والتصغير بالإصبعين والماوس)
    fig = go.Figure()

    # 1. الشموع العادية (أخضر وأحمر)
    fig.add_trace(go.Candlestick(
        x=normal_df.index,
        open=normal_df['Open'], high=normal_df['High'],
        low=normal_df['Low'], close=normal_df['Close'],
        increasing_line_color='#00c853', decreasing_line_color='#ff1744',
        name='حركة السعر'
    ))

    # 2. شموع نقاط الدخول والخروج (اللون الأصفر المميز)
    fig.add_trace(go.Candlestick(
        x=signal_df.index,
        open=signal_df['Open'], high=signal_df['High'],
        low=signal_df['Low'], close=signal_df['Close'],
        increasing_line_color='#ffd600', decreasing_line_color='#ffd600',
        increasing_fillcolor='#ffd600', decreasing_fillcolor='#ffd600',
        name='نقطة دخول / خروج (أصفر)'
    ))

    # إضافة علامات نصية واضحة فوق وتحت الشموع الصفراء
    buy_signals = df[df['Signal'] == 1]
    sell_signals = df[df['Signal'] == -1]

    fig.add_trace(go.Scatter(
        x=buy_signals.index, y=buy_signals['Low'] * 0.995,
        mode='markers+text', marker=dict(symbol='triangle-up', size=12, color='#ffd600'),
        text=['دخول'] * len(buy_signals), textposition='bottom center',
        textfont=dict(color='#ffd600', size=11), name='إشارة دخول'
    ))

    fig.add_trace(go.Scatter(
        x=sell_signals.index, y=sell_signals['High'] * 1.005,
        mode='markers+text', marker=dict(symbol='triangle-down', size=12, color='#ffd600'),
        text=['خروج'] * len(sell_signals), textposition='top center',
        textfont=dict(color='#ffd600', size=11), name='إشارة خروج'
    ))

    # إعدادات المحاور لتطابق الصورة (الأسعار على اليمين والوقت بالأسفل)
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='#0e1117',
        plot_bgcolor='#0e1117',
        height=550,
        xaxis_rangeslider_visible=False,
        dragmode='zoom', # تفعيل السحب والتكبير باللمس والماوس
        yaxis=dict(
            side='right', # وضع الأسعار على اليمين
            showgrid=True, gridcolor='#1f242d',
            tickformat='.8f' if current_price < 1 else '.2f'
        ),
        xaxis=dict(
            showgrid=True, gridcolor='#1f242d',
            title="المدة الزمنية"
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )

    # تفعيل التكبير بالإصبعين (Pinch to Zoom) على الجوال والآيباد
    config = {'scrollZoom': True, 'displayModeBar': True}
    st.plotly_chart(fig, use_container_width=True, config=config)

    # شريط المؤشرات والأهداف أسفل الرسم البياني (مطابق للصورة)
    st.markdown("---")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("الهدف 1 🎯", f"{tp1:.8f}" if current_price < 1 else f"{tp1:.2f}")
    m2.metric("الهدف 2 🎯", f"{tp2:.8f}" if current_price < 1 else f"{tp2:.2f}")
    m3.metric("وقف الخسارة 🛑", f"{stop_loss:.8f}" if current_price < 1 else f"{stop_loss:.2f}")
    m4.metric("مؤشر RSI 📊", f"{current_rsi:.2f}")

    # حاسبة حماية رأس المال (مخاطرة 2% كحد أقصى)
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
    st.error("تعذر جلب البيانات. تأكد من كتابة الرمز بشكل صحيح (مثل: BTC-USD أو PEPE-USD أو 2222.SR).")
