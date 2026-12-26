import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz
import streamlit.components.v1 as components
from chart_helper import render_tv_chart

st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    header[data-testid="stHeader"] { display: none; }
    .stApp { background-color: #0b0e14; color: #e8eaed; direction: rtl; text-align: right; }
    .block-container { padding-top: 0.6rem !important; padding-bottom: 0.6rem !important; max-width: 98% !important; }
    
    /* الهيدر المدمج بدون فراغات */
    .top-header { display: flex; justify-content: space-between; align-items: center; padding: 2px 4px 6px 4px; border-bottom: 1px solid #1c222d; margin-bottom: 6px; }
    .app-title { font-size: clamp(14px, 1.8vw, 17px); font-weight: 700; color: #f1f3f4; margin: 0; }
    .market-text { font-size: clamp(12px, 1.4vw, 14px); font-weight: 700; }
    .st-open { color: #00c853; }
    .st-wait { color: #ffd600; }
    .st-closed { color: #ff1744; }

    /* تصغير وضبط ارتفاع مستطيل البحث وزر الصوت (28px) */
    div[data-testid="stForm"] { border: none !important; padding: 0 !important; margin: 0 !important; }
    div[data-testid="stTextInput"] input {
        background-color: #1c222d !important;
        color: #ffffff !important;
        border: 1px solid #3a4252 !important;
        border-radius: 0 6px 6px 0 !important;
        height: 28px !important;
        min-height: 28px !important;
        padding: 0 10px !important;
        font-size: 12px !important;
    }
    div[data-testid="stFormSubmitButton"] button {
        background-color: #262e3d !important;
        color: #ffffff !important;
        border: 1px solid #3a4252 !important;
        border-right: none !important;
        border-radius: 6px 0 0 6px !important;
        height: 28px !important;
        min-height: 28px !important;
        padding: 0 12px !important;
        font-size: 12px !important;
        font-weight: 600 !important;
    }
    div[data-testid="stFormSubmitButton"] button:hover { background-color: #323c4f !important; }

    /* تنسيق زر التنبيه الصوتي في أقصى اليسار بنفس الارتفاع 28px */
    .voice-wrap { display: flex; justify-content: flex-end; align-items: center; height: 28px; }
    div[data-testid="stCheckbox"] {
        background-color: #1c222d;
        border: 1px solid #3a4252;
        border-radius: 6px;
        height: 28px;
        padding: 0 10px;
        display: flex;
        align-items: center;
    }
    div[data-testid="stCheckbox"] label { font-size: 12px !important; color: #e8eaed !important; margin: 0 !important; }

    /* مؤشر البيع والشراء والأزرار الداخلية */
    .pressure-wrap { margin: 4px 0 6px 0; }
    .pressure-labels { display: flex; justify-content: space-between; font-size: 11px; font-weight: 600; margin-bottom: 2px; }
    .pressure-bar { display: flex; width: 100%; height: 5px; border-radius: 3px; overflow: hidden; background: #1e222d; }
    .buy-fill { background-color: #00c853; }
    .sell-fill { background-color: #ff1744; }
    @keyframes pulseAlert { 0%, 100% { border-color: #ff1744; } 50% { border-color: #ffd600; } }
    .alert-slim { animation: pulseAlert 1s infinite; border: 1px solid #ffd600; padding: 3px 8px; border-radius: 5px; background: rgba(255, 214, 0, 0.08); text-align: center; font-weight: 600; color: #ffd600; margin-bottom: 5px; font-size: 11px; }
    .footer-strip { display: flex; justify-content: space-around; background: #12161f; border: 1px solid #222733; border-radius: 5px; padding: 4px 8px; margin-top: 5px; font-size: 11px; color: #9aa0a6; }
    .footer-strip b { color: #ffffff; }
    .empty-box { border: 1px dashed #2c313c; border-radius: 10px; padding: 35px 15px; text-align: center; color: #8b949e; margin-top: 12px; font-size: 14px; }
    div[data-testid="stButton"] button { padding: 0 6px !important; height: 26px !important; min-height: 26px !important; font-size: 12px !important; border-radius: 5px !important; background-color: #1c222d; border: 1px solid #2d3545; color: #e8eaed; }
</style>
""", unsafe_allow_html=True)

def get_market_status():
    now = datetime.now(pytz.timezone('Asia/Riyadh'))
    mins = now.hour * 60 + now.minute
    if now.weekday() in (4, 5): return "st-closed", "مغلق"
    if 600 <= mins < 615: return "st-wait", "مفتوح (مراقبة)"
    elif 615 <= mins <= 900: return "st-open", "مفتوح"
    return "st-closed", "مغلق"

def speak_alert(text):
    components.html(f"<script>var m=new SpeechSynthesisUtterance('{text}');m.lang='ar-SA';window.speechSynthesis.speak(m);</script>", height=0)

if 'stocks' not in st.session_state: st.session_state.stocks = []
if 'expanded_stock' not in st.session_state: st.session_state.expanded_stock = None

# السطر الأول: العنوان يميناً وكلمة مغلق/مفتوح يساراً
st_class, st_word = get_market_status()
st.markdown(f'<div class="top-header"><div class="app-title">المساعد الذكي للتداول والتحليل الفني</div><div class="market-text {st_class}">{st_word}</div></div>', unsafe_allow_html=True)

# السطر الثاني: مربع البحث المصغر (180px) مع Search يميناً وزر الصوت أقصى اليسار
col_search, col_spacer, col_voice = st.columns([2.2, 4.8, 1.3])
with col_search:
    with st.form("add_stock_form", clear_on_submit=True):
        s_in, s_btn = st.columns([1.8, 1], gap="small")
        new_symbol = s_in.text_input("رمز", placeholder="رمز التداول", max_chars=15, label_visibility="collapsed")
        submitted = s_btn.form_submit_button("Search", use_container_width=True)
with col_voice:
    st.markdown('<div class="voice-wrap">', unsafe_allow_html=True)
    voice_enabled = st.checkbox("تنبيه صوتي", value=True)
    st.markdown('</div>', unsafe_allow_html=True)

if submitted and new_symbol:
    code = new_symbol.strip().upper().replace(".SR", "")
    if code not in st.session_state.stocks:
        if len(st.session_state.stocks) < 5:
            st.session_state.stocks.append(code)
            st.rerun()
        else:
            st.warning("الحد الأقصى 5 نوافذ تداول.")

if not st.session_state.stocks:
    st.markdown('<div class="empty-box">يرجى إضافة رمز التداول</div>', unsafe_allow_html=True)
else:
    display_list = [st.session_state.expanded_stock] if st.session_state.expanded_stock in st.session_state.stocks else st.session_state.stocks
    is_full = st.session_state.expanded_stock in st.session_state.stocks
    cols = [st.container()] if is_full or len(display_list) == 1 else st.columns(2)
    
    for idx, symbol in enumerate(display_list):
        with (cols[0] if is_full or len(display_list) == 1 else cols[idx % 2]):
            with st.container(border=True):
                try:
                    df = yf.Ticker(f"{symbol}.SR" if symbol.isdigit() else symbol).history(period="5d", interval="15m")
                    if df.empty or len(df) < 15:
                        e1, e2 = st.columns([5, 1])
                        e1.error(f"رمز غير صحيح: {symbol}")
                        if e2.button("✕", key=f"err_{symbol}", use_container_width=True):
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
                    
                    w_sym, w_prc, w_exp, w_cls = st.columns([1.8, 3.2, 0.6, 0.6], gap="small")
                    w_sym.markdown(f"<div style='font-size:14px;font-weight:700;padding-top:2px;'>{symbol}</div>", unsafe_allow_html=True)
                    p_color = "#00c853" if last_c >= prev_c else "#ff1744"
                    w_prc.markdown(f"<div style='font-size:13px;font-weight:700;color:{p_color};text-align:center;padding-top:2px;'>{last_c:.2f} {curr} ({pct:+.2f}%)</div>", unsafe_allow_html=True)
                    
                    exp_icon = "🗗" if is_full else "⛶"
                    if w_exp.button(exp_icon, key=f"exp_{symbol}", use_container_width=True):
                        st.session_state.expanded_stock = None if is_full else symbol
                        st.rerun()
                    if w_cls.button("✕", key=f"cls_{symbol}", use_container_width=True):
                        if st.session_state.expanded_stock == symbol: st.session_state.expanded_stock = None
                        st.session_state.stocks.remove(symbol)
                        st.rerun()
                        
                    st.markdown(f'<div class="pressure-wrap"><div class="pressure-labels"><span style="color:#00c853;">شراء {buy_p}%</span><span style="color:#ff1744;">بيع {100-buy_p}%</span></div><div class="pressure-bar"><div class="buy-fill" style="width:{buy_p}%;"></div><div class="sell-fill" style="width:{100-buy_p}%;"></div></div></div>', unsafe_allow_html=True)
                    if latest_buy:
