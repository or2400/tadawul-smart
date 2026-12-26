import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import pytz
import streamlit.components.v1 as components

st.set_page_config(page_title="المساعد الذكي للتداول", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #ffffff; direction: rtl; text-align: right; }
    .status-bar { padding: 14px; border-radius: 10px; font-weight: bold; text-align: center; margin-bottom: 15px; font-size: 18px; }
    .market-open { background-color: #133929; color: #2ecc71; border: 1px solid #2ecc71; }
    .market-wait { background-color: #3d3115; color: #f1c40f; border: 1px solid #f1c40f; }
    .market-closed { background-color: #3b181a; color: #e74c3c; border: 1px solid #e74c3c; }
    .pressure-container { display: flex; width: 100%; height: 28px; border-radius: 8px; overflow: hidden; margin: 10px 0; font-weight: bold; font-size: 14px; }
    .buy-bar { background-color: #00c853; color: #000; display: flex; align-items: center; justify-content: center; }
    .sell-bar { background-color: #ff1744; color: #fff; display: flex; align-items: center; justify-content: center; }
    @keyframes pulseAlert {
        0% { box-shadow: 0 0 8px #ff1744; border-color: #ff1744; }
        50% { box-shadow: 0 0 22px #ffd600; border-color: #ffd600; }
        100% { box-shadow: 0 0 8px #ff1744; border-color: #ff1744; }
    }
    .flashing-entry {
        animation: pulseAlert 1s infinite;
        border: 2px solid #ffd600;
        padding: 10px;
        border-radius: 10px;
        background: rgba(255, 214, 0, 0.12);
        text-align: center;
        font-weight: bold;
        color: #ffd600;
        margin-bottom: 10px;
    }
    .empty-box {
        border: 2px dashed #2c313c;
        border-radius: 15px;
        padding: 50px 20px;
        text-align: center;
        color: #8b949e;
        margin-top: 20px;
    }
</style>
""", unsafe_allow_html=True)

def get_market_status():
    riyadh_tz = pytz.timezone('Asia/Riyadh')
    now = datetime.now(riyadh_tz)
    weekday = now.weekday()
    current_minutes = now.hour * 60 + now.minute
    if weekday in (4, 5):
        return "closed", "حالة السوق :- 🔴 مغلق (عطلة نهاية الأسبوع)"
    if 600 <= current_minutes < 615:
        return "wait", "حالة السوق :- 🟡 مفتوح (فترة مراقبة الافتتاح أول 15 دقيقة)"
    elif 615 <= current_minutes <= 900:
        return "open", "حالة السوق :- 🟢 مفتوح (وقت التداول النشط)"
    else:
        return "closed", "حالة السوق :- 🔴 مغلق (ساعات التداول 10:00 ص - 3:00 م)"

def speak_alert(text):
    js_code = f"<script>var msg = new SpeechSynthesisUtterance('{text}'); msg.lang = 'ar-SA'; window.speechSynthesis.speak(msg);</script>"
    components.html(js_code, height=0)

if 'stocks' not in st.session_state:
    st.session_state.stocks = []

st.title("📈 المساعد الذكي للتداول والتحليل الفني")
status_type, status_msg = get_market_status()
st.markdown(f'<div class="status-bar market-{status_type}">{status_msg}</div>', unsafe_allow_html=True)

with st.form("add_stock_form", clear_on_submit=True):
    col_input, col_btn, col_voice = st.columns([2, 1, 1])
    with col_input:
        new_symbol = st.text_input("أدخل رمز السهم", placeholder="اكتب رقم السهم هنا (مثال: 2222 أو 9405 أو GC=F)...", label_visibility="collapsed")
    with col_btn:
        submitted = st.form_submit_button("➕ إضافة سهم", use_container_width=True)
    with col_voice:
        voice_enabled = st.checkbox("🔊 صوت التنبيه", value=True)

if submitted and new_symbol:
    code = new_symbol.strip().upper().replace(".SR", "")
    if code not in st.session_state.stocks:
        if len(st.session_state.stocks) < 5:
            st.session_state.stocks.append(code)
            st.rerun()
        else:
            st.warning("⚠️ الحد الأقصى 5 شركات! احذف سهماً لإضافة غيره.")
    else:
        st.info("هذا السهم مضاف بالفعل في القائمة.")

st.divider()

if not st.session_state.stocks:
    st.markdown("""
    <div class="empty-box">
        <h3>👋 أهلاً بك في مساعد التداول الذكي</h3>
        <p>القائمة فارغة حالياً.. اكتب رمز أي سهم في المربع أعلاه واضغط على <b>(➕ إضافة سهم)</b> لبدء التحليل الفوري.</p>
        <p style="font-size: 13px;">أمثلة للتجربة: <b>2222</b> (أرامكو) • <b>1120</b> (الراجحي) • <b>9405</b> (صندوق الذهب) • <b>GC=F</b> (الذهب العالمي)</p>
    </div>
    """, unsafe_allow_html=True)
else:
    tabs = st.tabs([f"📊 {s}" for s in st.session_state.stocks])
    for idx, symbol in enumerate(st.session_state.stocks):
        with tabs[idx]:
            ticker_symbol = f"{symbol}.SR" if symbol.isdigit() else symbol
            try:
                ticker = yf.Ticker(ticker_symbol)
                df = ticker.history(period="5d", interval="15m")
                if df.empty or len(df) < 15:
                    st.error(f"لم يتم العثور على بيانات للسهم ({symbol}). تأكد من صحة الرمز.")
                    if st.button(f"🗑️ حذف {symbol}", key=f"del_{symbol}"):
                        st.session_state.stocks.remove(symbol)
                        st.rerun()
                    continue
                df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
                df['EMA21'] = df['Close'].ewm(span=21, adjust=False).mean()
                delta = df['Close'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain / loss
                df['RSI'] = 100 - (100 / (1 + rs))
                last_close = df['Close'].iloc[-1]
                prev_close = df['Close'].iloc[-2]
                change = last_close - prev_close
                pct_change = (change / prev_close) * 100
                buy_pressure = int(min(max(df['RSI'].iloc[-1], 15), 85))
                sell_pressure = 100 - buy_pressure
                df['Buy_Signal'] = (df['EMA9'] > df['EMA21']) & (df['EMA9'].shift(1) <= df['EMA21'].shift(1))
                df['Sell_Signal'] = (df['EMA9'] < df['EMA21']) & (df['EMA9'].shift(1) >= df['EMA21'].shift(1))
                latest_buy = df['Buy_Signal'].iloc[-1] or (df['EMA9'].iloc[-1] > df['EMA21'].iloc[-1] and df['RSI'].iloc[-1] < 45)
                latest_sell = df['Sell_Signal'].iloc[-1] or (df['RSI'].iloc[-1] > 75)
                currency = "ريال" if symbol.isdigit() else "$"
                c1, c2, c3 = st.columns([2, 2, 1])
                with c1:
                    st.subheader(f"الرمز: {symbol}")
                with c2:
                    color = "#00c853" if change >= 0 else "#ff1744"
                    st.markdown(f"<h3 style='color:{color}; margin:0;'>{last_close:.2f} {currency} ({pct_change:+.2f}%)</h3>", unsafe_allow_html=True)
                with c3:
                    if st.button("🗑️ حذف", key=f"remove_{symbol}"):
                        st.session_state.stocks.remove(symbol)
                        st.rerun()
                st.markdown(f'<div class="pressure-container"><div class="buy-bar" style="width: {buy_pressure}%;">شراء {buy_pressure}%</div><div class="sell-bar" style="width: {sell_pressure}%;">بيع {sell_pressure}%</div></div>', unsafe_allow_html=True)
                if latest_buy:
                    st.markdown('<div class="flashing-entry">🚨 إشارة دخول صاعدة مؤكدة - الشمعة تومض بالأحمر والأصفر!</div>', unsafe_allow_html=True)
                    if voice_enabled and status_type != "wait":
                        speak_alert(f"تنبيه فرصة دخول صاعدة على السهم {symbol}")
                elif latest_sell:
                    st.error("⚠️ تحذير خروج / جني أرباح - كسر متوسط أو تشبع شرائي")
                    if voice_enabled and status_type != "wait":
                        speak_alert(f"تحذير خروج على السهم {symbol}")
                df_plot = df.iloc[-45:].copy()
                df_plot['TimeStr'] = df_plot.index.strftime('%m-%d %H:%M')
                fig = go.Figure()
                fig.add_trace(go.Candlestick(x=df_plot['TimeStr'], open=df_plot['Open'], high=df_plot['High'], low=df_plot['Low'], close=df_plot['Close'], name='الشموع', increasing_line_color='#00c853', decreasing_line_color='#ff1744'))
                buys = df_plot[df_plot['Buy_Signal']]
                fig.add_trace(go.Scatter(x=buys['TimeStr'], y=buys['Low'] * 0.998, mode='markers+text', text=["⬆️ دخول"] * len(buys), textposition="bottom center", marker=dict(color='#00c853', size=12, symbol='triangle-up'), name='نقطة دخول'))
                sells = df_plot[df_plot['Sell_Signal']]
                fig.add_trace(go.Scatter(x=sells['TimeStr'], y=sells['High'] * 1.002, mode='markers+text', text=["⬇️ خروج"] * len(sells), textposition="top center", marker=dict(color='#ff1744', size=12, symbol='triangle-down'), name='نقطة خروج'))
                if latest_buy:
                    fig.add_trace(go.Scatter(x=[df_plot['TimeStr'].iloc[-1]], y=[df_plot['Close'].iloc[-1]], mode='markers', marker=dict(size=28, color='rgba(255, 214, 0, 0.45)', line=dict(color='#ff1744', width=3)), name='وميض الدخول'))
                fig.update_layout(template="plotly_dark", dragmode="pan", xaxis=dict(type="category", nticks=6, rangeslider_visible=False), yaxis=dict(fixedrange=False), height=420, margin=dict(l=10, r=10, t=20, b=10), showlegend=False)
                st.plotly_chart(fig, use_container_width=True, config={'scrollZoom': True, 'displayModeBar': True, 'responsive': True})
                support = df['Low'].iloc[-20:].min()
                resistance = df['High'].iloc[-20:].max()
                m1, m2, m3 = st.columns(3)
                m1.metric("الهدف المتوقع (مقاومة)", f"{resistance:.2f}")
                m2.metric("وقف الخسارة (دعم)", f"{support:.2f}")
                m3.metric("مؤشر القوة RSI", f"{df['RSI'].iloc[-1]:.1f}")
            except Exception as e:
                st.error(f"حدث خطأ أثناء جلب بيانات السهم: {e}")
