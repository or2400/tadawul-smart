import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz
import json
import base64
import os
import streamlit.components.v1 as components

st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""<style>
header[data-testid="stHeader"] { display: none; }
.stApp { background-color: #0b0e14; color: #e8eaed; direction: rtl; text-align: right; }
.block-container { padding-top: 0.6rem !important; padding-bottom: 0.2rem !important; padding-left: 0.8rem !important; padding-right: 0.8rem !important; max-width: 100% !important; }
.top-header { display: flex; justify-content: space-between; align-items: center; padding: 2px 4px 6px 4px; border-bottom: 1px solid #1c222d; margin-bottom: 6px; }
.app-title { font-size: clamp(14px, 1.8vw, 17px); font-weight: 700; color: #f1f3f4; margin: 0; }
.market-text { font-size: clamp(12px, 1.4vw, 14px); font-weight: 700; }
.st-open { color: #00c853; } .st-wait { color: #ffd600; } .st-closed { color: #ff1744; }
div[data-testid="stForm"] { border: none !important; padding: 0 !important; margin: 0 !important; }
div[data-testid="InputInstructions"] { display: none !important; }
div[data-testid="stTextInput"] input { background-color: #1c222d !important; color: #fff !important; border: 1px solid #3a4252 !important; border-radius: 0 6px 6px 0 !important; height: 28px !important; min-height: 28px !important; padding: 0 10px !important; font-size: 12px !important; }
div[data-testid="stFormSubmitButton"] button { background-color: #262e3d !important; color: #fff !important; border: 1px solid #3a4252 !important; border-right: none !important; border-radius: 6px 0 0 6px !important; height: 28px !important; min-height: 28px !important; padding: 0 12px !important; font-size: 12px !important; font-weight: 600 !important; }
.pressure-wrap { margin: 4px 0 6px 0; }
.pressure-labels { display: flex; justify-content: space-between; font-size: 11px; font-weight: 600; margin-bottom: 2px; }
.pressure-bar { display: flex; width: 100%; height: 5px; border-radius: 3px; overflow: hidden; background: #1e222d; }
.buy-fill { background-color: #00c853; } .sell-fill { background-color: #ff1744; }
@keyframes pulseAlert { 0%, 100% { border-color: #ff1744; } 50% { border-color: #ffd600; } }
.alert-slim { animation: pulseAlert 1s infinite; border: 1px solid #ffd600; padding: 3px 8px; border-radius: 5px; background: rgba(255, 214, 0, 0.08); text-align: center; font-weight: 600; color: #ffd600; margin-bottom: 5px; font-size: 11px; }
div[data-testid="stButton"] button { padding: 0 8px !important; height: 28px !important; min-height: 28px !important; font-size: 11px !important; border-radius: 6px !important; background-color: #1c222d; border: 1px solid #3a4252; color: #e8eaed; white-space: nowrap !important; }
@keyframes tickerMove { 0% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }
.hero-wrap { position: relative; width: 100%; height: calc(100vh - 90px); min-height: 360px; border-radius: 10px; overflow: hidden; border: 1px solid #2a3140; margin-top: 4px; background-size: 100% 100%; background-repeat: no-repeat; background-position: center; display: flex; flex-direction: column; justify-content: space-between; padding: 18px; }
.glass-top-left { align-self: flex-end; width: clamp(180px, 24%, 270px); height: 32%; background: rgba(15, 19, 26, 0.55); backdrop-filter: blur(8px); border: 1px solid rgba(255, 214, 0, 0.25); border-radius: 10px; padding: 10px; color: #8b949e; font-size: 11px; display: flex; align-items: center; justify-content: center; }
.glass-center { align-self: center; width: clamp(280px, 60%, 640px); background: rgba(11, 14, 20, 0.72); backdrop-filter: blur(10px); border: 1px solid rgba(255, 214, 0, 0.45); border-radius: 12px; padding: 18px 24px; text-align: center; box-shadow: 0 8px 32px rgba(0,0,0,0.6); }
.glass-center h3 { margin: 0 0 6px 0; font-size: clamp(15px, 2vw, 20px); color: #ffd600; font-weight: 700; }
.glass-center p { margin: 0; font-size: clamp(12px, 1.4vw, 14px); color: #e8eaed; }
.glass-ticker { width: 100%; background: rgba(11, 14, 20, 0.85); backdrop-filter: blur(8px); border: 1px solid rgba(255, 255, 255, 0.15); border-radius: 8px; padding: 7px 12px; overflow: hidden; white-space: nowrap; }
.ticker-track { display: inline-block; animation: tickerMove 28s linear infinite; font-size: 12px; font-weight: 600; }
</style>""", unsafe_allow_html=True)

def get_market_status():
    now = datetime.now(pytz.timezone('Asia/Riyadh'))
    mins = now.hour * 60 + now.minute
    if now.weekday() in (4, 5): return "st-closed", "مغلق"
    if 600 <= mins < 615: return "st-wait", "مفتوح (مراقبة)"
    elif 615 <= mins <= 900: return "st-open", "مفتوح"
    return "st-closed", "مغلق"

def speak_alert(text):
    js = f"""<script>window.speechSynthesis.cancel();var m=new SpeechSynthesisUtterance('{text}');var v=window.speechSynthesis.getVoices().find(x=>x.lang.includes('ar'));if(v){{m.voice=v;m.lang=v.lang;}}else{{m.lang='ar-SA';}}window.speechSynthesis.speak(m);</script>"""
    components.html(js, height=0)

@st.cache_data(ttl=600)
def get_ticker_tape():
    items = [("أرامكو", "2222.SR"), ("الراجحي", "1120.SR"), ("سابك", "2010.SR"), ("صندوق الذهب", "9405.SR"), ("الذهب العالمي", "GC=F")]
    parts = []
    for name, sym in items:
        try:
            h = yf.Ticker(sym).history(period="2d")
            if len(h) >= 2:
                c, p = h['Close'].iloc[-1], h['Close'].iloc[-2]
                pct = ((c - p) / p) * 100
                clr = "#00c853" if pct >= 0 else "#ff1744"
                parts.append(f"<span style='margin:0 18px;color:#e8eaed;'>{name}: <b style='color:{clr};'>{c:.2f} ({pct:+.2f}%)</b></span>")
        except: pass
    return "".join(parts) if parts else "جاري تحميل أسعار السوق المباشرة..."

def get_bg_base64():
    for fn in ["IMG_0370.jpeg", "bg.png", "bg.jpg"]:
        if os.path.exists(fn):
            with open(fn, "rb") as f:
                return f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode()}"
    return ""

@st.cache_data(ttl=3600)
def get_company_name(ticker_str):
    try:
        info = yf.Ticker(ticker_str).info
        return info.get('shortName') or info.get('longName') or ""
    except: return ""

def render_chart(df, latest_buy, cid, res, sup, rsi_v, is_exp=False):
    candles, ema9_data, ema21_data, markers = [], [], [], []
    for idx, row in df.iloc[-(110 if is_exp else 60):].iterrows():
        ts = int(idx.timestamp())
        candles.append({"time": ts, "open": round(float(row['Open']), 3), "high": round(float(row['High']), 3), "low": round(float(row['Low']), 3), "close": round(float(row['Close']), 3)})
        ema9_data.append({"time": ts, "value": round(float(row['EMA9']), 3)})
        ema21_data.append({"time": ts, "value": round(float(row['EMA21']), 3)})
        if row['Buy_Signal']: markers.append({"time": ts, "position": "belowBar", "color": "#00c853", "shape": "arrowUp", "text": "دخول"})
        elif row['Sell_Signal']: markers.append({"time": ts, "position": "aboveBar", "color": "#ff1744", "shape": "arrowDown", "text": "خروج"})
    if latest_buy and candles: markers.append({"time": candles[-1]["time"], "position": "belowBar", "color": "#ffd600", "shape": "circle", "text": "دخول"})
    h = 450 if is_exp else 275
    cdn = "https://cdn." + "jsdelivr.net/npm/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"
    html = f"""<div id="c_{cid}" style="width:100%;height:{h}px;border-radius:6px;overflow:hidden;"></div>
    <div style="display:flex;justify-content:space-around;background:#12161f;border:1px solid #222733;border-radius:5px;padding:4px 8px;margin-top:5px;font-size:11px;color:#9aa0a6;font-family:sans-serif;direction:rtl;">
    <span>الهدف: <b style="color:#fff;">{res:.2f}</b></span><span>|</span><span>وقف الخسارة: <b style="color:#fff;">{sup:.2f}</b></span><span>|</span><span>RSI: <b style="color:#fff;">{rsi_v:.1f}</b></span></div>
    <script src="{cdn}"></script>
    <script>function initChart(){{if(typeof LightweightCharts==='undefined'){{setTimeout(initChart,200);return;}}const el=document.getElementById('c_{cid}');const chart=LightweightCharts.createChart(el,{{layout:{{background:{{type:'solid',color:'#0f131a'}},textColor:'#8b949e',fontSize:11}},grid:{{vertLines:{{color:'#181d27'}},horzLines:{{color:'#181d27'}}}},timeScale:{{borderColor:'#252b36',timeVisible:true,secondsVisible:false}},rightPriceScale:{{borderColor:'#252b36'}},handleScroll:{{mouseWheel:true,pressedMouseMove:true,horzTouchDrag:true,vertTouchDrag:true}},handleScale:{{axisPressedMouseMove:true,mouseWheel:true,pinch:true}}}});const s=chart.addCandlestickSeries({{upColor:'#00c853',downColor:'#ff1744',borderDownColor:'#ff1744',borderUpColor:'#00c853',wickDownColor:'#ff1744',wickUpColor:'#00c853'}});s.setData({json.dumps(candles)});s.setMarkers({json.dumps(markers)});const l9=chart.addLineSeries({{color:'#00e5ff',lineWidth:1.5,priceLineVisible:false}});l9.setData({json.dumps(ema9_data)});const l21=chart.addLineSeries({{color:'#ff9100',lineWidth:1.5,priceLineVisible:false}});l21.setData({json.dumps(ema21_data)});chart.timeScale().fitContent();new ResizeObserver(e=>{{if(e.length)chart.applyOptions({{height:e[0].contentRect.height,width:e[0].contentRect.width}});}}).observe(el);}}initChart();</script>"""
    components.html(html, height=h + 36)
if 'stocks' not in st.session_state: st.session_state.stocks = []
if 'expanded_stock' not in st.session_state: st.session_state.expanded_stock = None
if 'voice_on' not in st.session_state: st.session_state.voice_on = True

st_class, st_word = get_market_status()
st.markdown(f'<div class="top-header"><div class="app-title">المساعد الذكي للتداول والتحليل الفني</div><div class="market-text {st_class}">{st_word}</div></div>', unsafe_allow_html=True)

col_search, col_spacer, col_ref, col_voice = st.columns([2.6, 4.4, 0.9, 1.4], gap="small")
with col_search:
    with st.form("add_stock_form", clear_on_submit=True):
        s_in, s_btn = st.columns([1.8, 1], gap="small")
        new_symbol = s_in.text_input("رمز", placeholder="رمز التداول", max_chars=15, label_visibility="collapsed")
        submitted = s_btn.form_submit_button("Search", use_container_width=True)
with col_ref:
    if st.button("تحديث", use_container_width=True):
        st.rerun()
with col_voice:
    v_label = "تنبيه صوتي: مفعل" if st.session_state.voice_on else "تنبيه صوتي: صامت"
    if st.button(v_label, use_container_width=True):
        st.session_state.voice_on = not st.session_state.voice_on
        if st.session_state.voice_on: speak_alert("تم تفعيل التنبيه الصوتي")
        st.rerun()

if submitted and new_symbol:
    code = new_symbol.strip().upper().replace(".SR", "")
    if code not in st.session_state.stocks and len(st.session_state.stocks) < 5:
        st.session_state.stocks.append(code)
        st.rerun()

if not st.session_state.stocks:
    bg_uri = get_bg_base64()
    bg_style = f"background-image: linear-gradient(rgba(11,14,20,0.22), rgba(11,14,20,0.42)), url('{bg_uri}');" if bg_uri else "background-color: #12161f;"
    ticker_html = get_ticker_tape()
    st.markdown(f"""
    <div class="hero-wrap" style="{bg_style}">
        <div class="glass-top-left">مساحة مخصصة لشرح الفكرة</div>
        <div class="glass-center">
            <h3>مرحباً، يسعدنا انضمامك إلى عالم التداول الذكي</h3>
            <p>يرجى إضافة رمز التداول في مربع البحث أعلاه لبدء التحليل اللحظي</p>
        </div>
        <div class="glass-ticker"><div class="ticker-track">{ticker_html}</div></div>
    </div>
    """, unsafe_allow_html=True)
else:
    display_list = [st.session_state.expanded_stock] if st.session_state.expanded_stock in st.session_state.stocks else st.session_state.stocks
    is_full = st.session_state.expanded_stock in st.session_state.stocks
    cols = [st.container()] if is_full else st.columns(2)
    for idx, symbol in enumerate(display_list):
        with (cols[0] if is_full else cols[idx % 2]):
            with st.container(border=True):
                try:
                    t_str = f"{symbol}.SR" if symbol.isdigit() else symbol
                    df = yf.Ticker(t_str).history(period="5d", interval="15m")
                    if df.empty or len(df) < 15:
                        e1, e2 = st.columns([5, 1])
                        e1.error(f"رمز غير صحيح: {symbol}")
                        if e2.button("✕", key=f"err_{symbol}", use_container_width=True):
                            st.session_state.stocks.remove(symbol)
                            st.rerun()
                        continue
                    c_name = get_company_name(t_str)
                    title_txt = f"{symbol} • {c_name[:18]}" if c_name else symbol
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
                    w_sym, w_prc, w_exp, w_cls = st.columns([2.4, 2.8, 0.55, 0.55], gap="small")
                    w_sym.markdown(f"<div style='font-size:13px;font-weight:700;padding-top:3px;white-space:nowrap;overflow:hidden;'>{title_txt}</div>", unsafe_allow_html=True)
                    p_color = "#00c853" if last_c >= prev_c else "#ff1744"
                    w_prc.markdown(f"<div style='font-size:12.5px;font-weight:700;color:{p_color};text-align:center;padding-top:3px;'>{last_c:.2f} {curr} ({pct:+.2f}%)</div>", unsafe_allow_html=True)
                    if w_exp.button("🗗" if is_full else "⛶", key=f"exp_{symbol}", use_container_width=True):
                        st.session_state.expanded_stock = None if is_full else symbol
                        st.rerun()
                    if w_cls.button("✕", key=f"cls_{symbol}", use_container_width=True):
                        if st.session_state.expanded_stock == symbol: st.session_state.expanded_stock = None
                        st.session_state.stocks.remove(symbol)
                        st.rerun()
                    st.markdown(f'<div class="pressure-wrap"><div class="pressure-labels"><span style="color:#00c853;">شراء {buy_p}%</span><span style="color:#ff1744;">بيع {100-buy_p}%</span></div><div class="pressure-bar"><div class="buy-fill" style="width:{buy_p}%;"></div><div class="sell-fill" style="width:{100-buy_p}%;"></div></div></div>', unsafe_allow_html=True)
                    if latest_buy:
                        st.markdown('<div class="alert-slim">إشارة دخول صاعدة مؤكدة</div>', unsafe_allow_html=True)
                        if st.session_state.voice_on and st_class != "st-wait": speak_alert(f"تنبيه دخول صاعد على {symbol}")
                    elif latest_sell:
                        st.markdown('<div class="alert-slim" style="border-color:#ff1744;color:#ff6b6b;">تحذير خروج / جني أرباح</div>', unsafe_allow_html=True)
                        if st.session_state.voice_on and st_class != "st-wait": speak_alert(f"تحذير خروج على {symbol}")
                    render_chart(df, latest_buy, symbol, df['High'].iloc[-20:].max(), df['Low'].iloc[-20:].min(), df['RSI'].iloc[-1], is_exp=is_full)
                except Exception as e:
                    st.write("خطأ:", e)


