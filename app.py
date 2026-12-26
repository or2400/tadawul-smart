import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz
import streamlit.components.v1 as components
from chart_helper import render_tv_chart

st.set_page_config(page_title="المساعد الذكي للتداول", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .stApp { background-color: #0b0e14; color: #ffffff; direction: rtl; text-align: right; }
    .status-bar { padding: 14px; border-radius: 10px; font-weight: bold; text-align: center; margin-bottom: 15px; font-size: 18px; }
    .market-open { background-color: #133929; color: #2ecc71; border: 1px solid #2ecc71; }
    .market-wait { background-color: #3d3115; color: #f1c40f; border: 1px solid #f1c40f; }
    .market-closed { background-color: #3b181a; color: #e74c3c; border: 1px solid #e74c3c; }
    .pressure-container { display: flex; width: 100%; height: 26px; border-radius: 6px; overflow: hidden; margin: 8px 0; font-weight: bold; font-size: 13px; }
    .buy-bar { background-color: #00c853; color: #000; display: flex; align-items: center; justify-content: center; }
    .sell-bar { background-color: #ff1744; color: #fff; display: flex; align-items: center; justify-content: center; }
    @keyframes pulseAlert {
        0% { box-shadow: 0 0 8px #ff1744; border-color: #ff1744; }
        50% { box-shadow: 0 0 22px #ffd600; border-color: #ffd600; }
        100% { box-shadow: 0 0 8px #ff1744; border-color: #ff1744; }
    }
    .flashing-entry { animation: pulseAlert 1s infinite; border: 2px solid #ffd600; padding: 8px; border-radius: 8px; background: rgba(255, 214, 0, 0.12); text-align: center; font-weight: bold; color: #ffd600; margin-bottom: 8px; font-size: 14px; }
    .empty-box { border: 2px dashed #2c313c; border-radius: 15px; padding: 50px 20px; text-align: center; color: #8b949e; margin-top: 20px; }
</style>
""", unsafe_allow_html=True)

def get_market_status():
    now = datetime.now(pytz.timezone('Asia/Riyadh'))
    mins = now.hour * 60 + now.minute
    if now.weekday() in (4, 5):
        return "closed", "حالة السوق :- 🔴 مغلق (عطلة نهاية الأسبوع)"
    if 600 <= mins < 615:
        return "wait", "حالة السوق :- 🟡 مفتوح (فترة مراقبة الافتتاح أول 15 دقيقة)"
    elif 615 <= mins <= 900:
        return "open", "حالة السوق :- 🟢 مفتوح (وقت التداول النشط)"
    return "closed", "حالة السوق :- 🔴 مغلق (ساعات التداول 10:00 ص - 3:00 م)"

def speak_alert(text):
    components.html(f"<script>var m=new SpeechSynthesisUtterance('{text}');m.lang='ar-SA';window.speechSynthesis.speak(m);</script>", height=0)

if 'stocks' not in st.session_state:
    st.session_state.stocks = []

st.title("📈 المساعد الذكي للتداول والتحليل الفني")
status_type, status_msg = get_market_status()
st.markdown(f'<div class="status-bar market-{status_type}">{status_msg}</div>', unsafe_allow_html=True)

with st.form("add_stock_form", clear_on_submit=True):
    c_in, c_btn, c_v = st.columns([2, 1, 1])
    new_symbol = c_in.text_input("رمز", placeholder="أدخل رمز الشركة", label_visibility="collapsed")
    submitted = c_btn.form_submit_button("➕ إضافة شركة", use_container_width=True)
    voice_enabled = c_v.checkbox("🔊 صوت التنبيه", value=True)

if submitted and new_symbol:
    code = new_symbol.strip().upper().replace(".SR", "")
    if code not in st.session_state.stocks:
        if len(st.session_state.stocks) < 5:
            st.session_state.stocks.append(code)
            st.rerun()
        else:
            st.warning("⚠️ الحد الأقصى 5 شركات! أغلق نافذة لإضافة غيرها.")
    else:
        st.info("هذه الشركة مفتوحة بالفعل بالأسفل.")

st.divider()

if not st.session_state.stocks:
    st.markdown('<div class="empty-box"><h3>👋 أهلاً بك في مساعد التداول الذكي</h3><p>لا توجد نوافذ مفتوحة حالياً.. اكتب رمز الشركة في المربع أعلاه واضغط على <b>(➕ إضافة شركة)</b> لفتح نافذتها فوراً.</p></div>', unsafe_allow_html=True)
else:
    cols = st.columns(2) if len(st.session_state.stocks) > 1 else [st.container()]
    for idx, symbol in enumerate(st.session_state.stocks):
        with (cols[idx % 2] if len(st.session_state.stocks) > 1 else cols[0]):
            with st.container(border=True):
                try:
                    df = yf.Ticker(f"{symbol}.SR" if symbol.isdigit() else symbol).history(period="5d", interval="15m")
                    if df.empty or len(df) < 15:
                        h1, h2 = st.columns([4, 1])
                        h1.error(f"رمز غير صحيح: {symbol}")
                        if h2.button("✖", key=f"err_{symbol}"):
                            st.session_state.stocks.remove(symbol)
                            st.rerun()
                        continue
                    df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
                    df['EMA21'] = df['Close'].ewm(span=21, adjust=False).mean()
                    delta = df['Close'].diff()
                    gain = delta.where(delta > 0, 0).rolling(14).mean()
                    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
                    df['RSI'] = 100 - (100 / (1 + (gain / loss)))
                    last_c, prev_c = df['Close'].iloc[-1], df['Close'].iloc[-2]
                    pct = ((last_c - prev_c) / prev_c) * 100
                    buy_p = int(min(max(df['RSI'].iloc[-1], 15), 85))
                    df['Buy_Signal'] = (df['EMA9'] > df['EMA21']) & (df['EMA9'].shift(1) <= df['EMA21'].shift(1))
                    df['Sell_Signal'] = (df['EMA9'] < df['EMA21']) & (df['EMA9'].shift(1) >= df['EMA21'].shift(1))
                    latest_buy = df['Buy_Signal'].iloc[-1] or (df['EMA9'].iloc[-1] > df['EMA21'].iloc[-1] and df['RSI'].iloc[-1] < 45)
                    latest_sell = df['Sell_Signal'].iloc[-1] or (df['RSI'].iloc[-1] > 75)
                    curr = "ريال" if symbol.isdigit() else "$"
                    w1, w2, w3 = st.columns([2, 2, 1])
                    w1.markdown(f"<h4 style='margin:0;'>📌 {symbol}</h4>", unsafe_allow_html=True)
                    w2.markdown(f"<h4 style='color:{'#00c853' if last_c>=prev_c else '#ff1744'};margin:0;'>{last_c:.2f} {curr} ({pct:+.2f}%)</h4>", unsafe_allow_html=True)
                    if w3.button("✖", key=f"cls_{symbol}", use_container_width=True):
                        st.session_state.stocks.remove(symbol)
                        st.rerun()
                    st.markdown(f'<div class="pressure-container"><div class="buy-bar" style="width:{buy_p}%;">شراء {buy_p}%</div><div class="sell-bar" style="width:{100-buy_p}%;">بيع {100-buy_p}%</div></div>', unsafe_allow_html=True)
                    if latest_buy:
                        st.markdown('<div class="flashing-entry">🚨 إشارة دخول صاعدة مؤكدة - وميض تنبيه!</div>', unsafe_allow_html=True)
                        if voice_enabled and status_type != "wait": speak_alert(f"تنبيه دخول صاعد على {symbol}")
                    elif latest_sell:
                        st.error("⚠️ تحذير خروج / جني أرباح")
                        if voice_enabled and status_type != "wait": speak_alert(f"تحذير خروج على {symbol}")
                    render_tv_chart(df, latest_buy, symbol)
                    m1, m2, m3 = st.columns(3)
                    m1.metric("الهدف", f"{df['High'].iloc[-20:].max():.2f}")
                    m2.metric("وقف الخسارة", f"{df['Low'].iloc[-20:].min():.2f}")
                    m3.metric("RSI", f"{df['RSI'].iloc[-1]:.1f}")
                except Exception as e:
                    st.error(f"خطأ: {e}")
