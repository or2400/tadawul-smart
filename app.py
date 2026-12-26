import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz
import json
import streamlit.components.v1 as components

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
    .flashing-entry {
        animation: pulseAlert 1s infinite;
        border: 2px solid #ffd600;
        padding: 8px;
        border-radius: 8px;
        background: rgba(255, 214, 0, 0.12);
        text-align: center;
        font-weight: bold;
        color: #ffd600;
        margin-bottom: 8px;
        font-size: 14px;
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

def render_tv_chart(df, latest_buy, chart_id):
    candles, markers = [], []
    for idx, row in df.iloc[-60:].iterrows():
        ts = int(idx.timestamp())
        candles.append({"time": ts, "open": round(float(row['Open']), 3), "high": round(float(row['High']), 3), "low": round(float(row['Low']), 3), "close": round(float(row['Close']), 3)})
        if row['Buy_Signal']:
            markers.append({"time": ts, "position": "belowBar", "color": "#00c853", "shape": "arrowUp", "text": "دخول"})
        elif row['Sell_Signal']:
            markers.append({"time": ts, "position": "aboveBar", "color": "#ff1744", "shape": "arrowDown", "text": "خروج"})
    if latest_buy and candles:
        markers.append({"time": candles[-1]["time"], "position": "belowBar", "color": "#ffd600", "shape": "circle", "text": "⚡ إشارة"})
    html = f"""
    <div id="c_{chart_id}" style="width:100%;height:310px;border-radius:8px;overflow:hidden;"></div>
    <script src="https://unpkg.com"></script>
    <script>
        const el = document.getElementById('c_{chart_id}');
        const chart = LightweightCharts.createChart(el, {{
            layout: {{ background: {{ type: 'solid', color: '#0f131a' }}, textColor: '#d1d4dc' }},
            grid: {{ vertLines: {{ color: '#1e222d' }}, horzLines: {{ color: '#1e222d' }} }},
            timeScale: {{ borderColor: '#2B2B43', timeVisible: true, secondsVisible: false }},
            handleScroll: {{ mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true }},
            handleScale: {{ axisPressedMouseMove: true, mouseWheel: true, pinch: true }}
        }});
        const series = chart.addCandlestickSeries({{ upColor: '#00c853', downColor: '#ff1744', borderDownColor: '#ff1744', borderUpColor: '#00c853', wickDownColor: '#ff1744', wickUpColor: '#00c853' }});
        series.setData({json.dumps(candles)});
        series.setMarkers({json.dumps(markers)});
        chart.timeScale().fitContent();
        new ResizeObserver(e => {{ if(e.length) chart.applyOptions({{ height: e[0].contentRect.height, width: e[0].contentRect.width }}); }}).observe(el);
    </script>
    """
    components.html(html, height=315)

if 'stocks' not in st.session_state:
    st.session_state.stocks = []

st.title("📈 المساعد الذكي للتداول والتحليل الفني")
status_type, status_msg = get_market_status()
st.markdown(f'<div class="status-bar market-{status_type}">{status_msg}</div>', unsafe_allow_html=True)

with st.form("add_stock_form", clear_on_submit=True):
    col_input, col_btn, col_voice = st.columns([2, 1, 1])
    with col_input:
        new_symbol = st.text_input("أدخل رمز الشركة", placeholder="أدخل رمز الشركة", label_visibility="collapsed")
    with col_btn:
        submitted = st.form_submit_button("➕ إضافة شركة", use_container_width=True)
    with col_voice:
        voice_enabled = st.checkbox("🔊 صوت التنبيه", value=True)

if submitted and new_symbol:
    code = new_symbol.strip().upper().replace(".SR", "")
    if code not in st.session_state.stocks:
        if len(st.session_state.stocks) < 5:
            st.session_state.stocks.append(code)
            st.rerun()
        else:
            st.warning("⚠️ الحد الأقصى 5 شركات! أغلق نافذة لإضافة غيرها.")
    else:
        st.info("هذه الشركة مفتوحة بالفعل في النوافذ بالأسفل.")

st.divider()

if not st.session_state.stocks:
    st.markdown('<div class="empty-box"><h3>👋 أهلاً بك في مساعد التداول الذكي</h3><p>لا توجد نوافذ مفتوحة حالياً.. اكتب رمز الشركة في المربع أعلاه واضغط على <b>(➕ إضافة شركة)</b> لفتح نافذتها فوراً.</p></div>', unsafe_allow_html=True)
else:
    cols = st.columns(2) if len(st.session_state.stocks) > 1 else [st.container()]
    for idx, symbol in enumerate(st.session_state.stocks):
        target_col = cols[idx % 2] if len(st.session_state.stocks) > 1 else cols[0]
        with target_col:
            with st.container(border=True):
                ticker_symbol = f"{symbol}.SR" if symbol.isdigit() else symbol
                try:
                    df = yf.Ticker(ticker_symbol).history(period="5d", interval="15m")
                    if df.empty or len(df) < 15:
                        h1, h2 = st.columns([4, 1])
                        h1.error(f"رمز غير صحيح أو لا توجد بيانات: {symbol}")
                        if h2.button("✖", key=f"del_err_{symbol}"):
                            st.session_state.stocks.remove(symbol)
                            st.rerun()
                        continue
                    df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
                    df['EMA21'] = df['Close'].ewm(span=21, adjust=False).mean()
                    delta = df['Close'].diff()
                    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                    df['RSI'] = 100 - (100 / (1 + (gain / loss)))
                    last_close, prev_close = df['Close'].iloc[-1], df['Close'].iloc[-2]
                    change = last_close - prev_close
                    pct_change = (change / prev_close) * 100
                    buy_pressure = int(min(max(df['RSI'].iloc[-1], 15), 85))
                    sell_pressure = 100 - buy_pressure
                    df['Buy_Signal'] = (df['EMA9'] > df['EMA21']) & (df['EMA9'].shift(1) <= df['EMA21'].shift(1))
                    df['Sell_Signal'] = (df['EMA9'] < df['EMA21']) & (df['EMA9'].shift(1) >= df['EMA21'].shift(1))
                    latest_buy = df['Buy_Signal'].iloc[-1] or (df['EMA9'].iloc[-1] > df['EMA21'].iloc[-1] and df['RSI'].iloc[-1] < 45)
                    latest_sell = df['Sell_Signal'].iloc[-1] or (df['RSI'].iloc[-1] > 75)
                    currency = "ريال" if symbol.isdigit() else "$"
                    w_title, w_price, w_close = st.columns([2, 2, 1])
                    with w_title:
                        st.markdown(f"<h4 style='margin:0;'>📌 {symbol}</h4>", unsafe_allow_html=True)
                    with w_price:
                        color = "#00c853" if change >= 0 else "#ff1744"
                        st.markdown(f"<h4 style='color:{color}; margin:0;'>{last_close:.2f} {currency} ({pct_change:+.2f}%)</h4>", unsafe_allow_html=True)
                    with w_close:
                        if st.button("✖", key=f"close_{symbol}", use_container_width=True):
                            st.session_state.stocks.remove(symbol)
                            st.rerun()
                    st.markdown(f'<div class="pressure-container"><div class="buy-bar" style="width: {buy_pressure}%;">شراء {buy_pressure}%</div><div class="sell-bar" style="width: {sell_pressure}%;">بيع {sell_pressure}%</div></div>', unsafe_allow_html=True)
                    if latest_buy:
                        st.markdown('<div class="flashing-entry">🚨 إشارة دخول صاعدة مؤكدة - وميض تنبيه!</div>', unsafe_allow_html=True)
                        if voice_enabled and status_type != "wait":
                            speak_alert(f"تنبيه فرصة دخول صاعدة على السهم {symbol}")
                    elif latest_sell:
                        st.error("⚠️ تحذير خروج / جني أرباح")
