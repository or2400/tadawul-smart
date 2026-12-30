import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import base64
import json
from datetime import datetime
import pytz
from concurrent.futures import ThreadPoolExecutor
import streamlit.components.v1 as components

st.set_page_config(
    page_title="المساعد الذكي للتداول والتحليل الفني",
    layout="wide",
    initial_sidebar_state="collapsed"
)

if 'tickers' not in st.session_state:
    st.session_state.tickers = []
if 'expanded_ticker' not in st.session_state:
    st.session_state.expanded_ticker = None
if 'sound_alert' not in st.session_state:
    st.session_state.sound_alert = True

@st.cache_resource
def get_base64_image(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except Exception:
        return ""

bg_base64 = get_base64_image("IMG_0370.jpeg")

# قاعدة بيانات شاملة: السوق السعودي + الأسواق العالمية والسلع والعملات
MARKET_SYMBOLS = {
    # السوق السعودي (تداول)
    "2222.SR": "2222 - أرامكو السعودية", "1120.SR": "1120 - مصرف الراجحي", "1180.SR": "1180 - البنك الأهلي السعودي",
    "2010.SR": "2010 - سابك", "1150.SR": "1150 - مصرف الإنماء", "1140.SR": "1140 - بنك البلاد",
    "1010.SR": "1010 - بنك الرياض", "1060.SR": "1060 - البنك السعودي الأول", "1050.SR": "1050 - البنك السعودي الفرنسي",
    "1080.SR": "1080 - البنك العربي الوطني", "1020.SR": "1020 - بنك الجزيرة", "1030.SR": "1030 - البنك السعودي للاستثمار",
    "7010.SR": "7010 - إس تي سي (الاتصالات)", "7020.SR": "7020 - موبايلي", "7030.SR": "7030 - زين السعودية",
    "7040.SR": "7040 - عذيب للاتصالات", "2082.SR": "2082 - أكوا باور", "5110.SR": "5110 - كهرباء السعودية",
    "2020.SR": "2020 - سابك للمغذيات", "1211.SR": "1211 - معادن", "2380.SR": "2380 - بترو رابغ",
    "2350.SR": "2350 - كيان السعودية", "2310.SR": "2310 - سبكيم العالمية", "2290.SR": "2290 - ينساب",
    "2060.SR": "2060 - التصنيع الوطنية", "2250.SR": "2250 - المجموعة السعودية", "2330.SR": "2330 - المتقدمة",
    "4001.SR": "4001 - أسواق العثيم", "4002.SR": "4002 - المواساة", "4004.SR": "4004 - دله الصحية",
    "4013.SR": "4013 - سليمان الحبيب", "4190.SR": "4190 - جرير", "4003.SR": "4003 - إكسترا",
    "4161.SR": "4161 - بن داود", "4164.SR": "4164 - النهدي", "4260.SR": "4260 - بدجت السعودية",
    "4261.SR": "4261 - ذيب", "4262.SR": "4262 - لومي", "4030.SR": "4030 - البحري",
    "4200.SR": "4200 - الدريس", "2280.SR": "2280 - المراعي", "2050.SR": "2050 - صافولا",
    "2270.SR": "2270 - سدافكو", "6004.SR": "6004 - كاتريون", "6010.SR": "6010 - نادك",
    "6015.SR": "6015 - أمريكانا", "4300.SR": "4300 - دار الأركان", "4321.SR": "4321 - سينومي سنترز",
    "4322.SR": "4322 - رتال", "4250.SR": "4250 - جبل عمر", "4220.SR": "4220 - إعمار",
    "8010.SR": "8010 - التعاونية", "8210.SR": "8210 - بوبا العربية", "8230.SR": "8230 - تكافل الراجحي",
    "7200.SR": "7200 - أم آي إس", "7202.SR": "7202 - سلوشنز", "7203.SR": "7203 - علم",
    "7204.SR": "7204 - توبي", "1830.SR": "1830 - وقت اللياقة", "1831.SR": "1831 - مهارة",
    "3010.SR": "3010 - أسمنت العربية", "3020.SR": "3020 - أسمنت اليمامة", "3030.SR": "3030 - أسمنت السعودية",
    "3040.SR": "3040 - أسمنت القصيم", "3050.SR": "3050 - أسمنت الجنوب", "1302.SR": "1302 - بوان",
    "1303.SR": "1303 - الصناعات الكهربائية", "1320.SR": "1320 - أنابيب السعودية", "1322.SR": "1322 - أماك",
    "2040.SR": "2040 - الخزف", "2190.SR": "2190 - سيسكو", "2320.SR": "2320 - البابطين",
    "4072.SR": "4072 - إم بي سي", "4210.SR": "4210 - الأبحاث والإعلام", "9405.SR": "9405 - صندوق البلاد للذهب",
    # الأسواق العالمية والسلع والعملات
    "AAPL": "AAPL - أبل (السوق الأمريكي)",
    "NVDA": "NVDA - إنفيديا (السوق الأمريكي)",
    "TSLA": "TSLA - تسلا (السوق الأمريكي)",
    "MSFT": "MSFT - مايكروسوفت (السوق الأمريكي)",
    "AMZN": "AMZN - أمازون (السوق الأمريكي)",
    "META": "META - ميتا (السوق الأمريكي)",
    "GOOGL": "GOOGL - جوجل (السوق الأمريكي)",
    "AMD": "AMD - إي إم دي (السوق الأمريكي)",
    "NFLX": "NFLX - نتفليكس (السوق الأمريكي)",
    "GC=F": "GC=F - الذهب العالمي (أونصة)",
    "SI=F": "SI=F - الفضة العالمية",
    "CL=F": "CL=F - النفط الخام (WTI)",
    "BZ=F": "BZ=F - نفط برنت",
    "BTC-USD": "BTC-USD - بيتكوين",
    "ETH-USD": "ETH-USD - إيثيريوم",
    "^GSPC": "^GSPC - مؤشر S&P 500",
    "^IXIC": "^IXIC - مؤشر ناسداك"
}

def get_market_status():
    riyadh_tz = pytz.timezone('Asia/Riyadh')
    now = datetime.now(riyadh_tz)
    is_weekday = now.weekday() in [6, 0, 1, 2, 3]
    current_time = now.time()
    market_open = datetime.strptime("10:00", "%H:%M").time()
    market_close = datetime.strptime("15:10", "%H:%M").time()
    if is_weekday and market_open <= current_time <= market_close:
        return "مفتوح", "#00e676"
    return "مغلق", "#ff5252"

market_text, market_color = get_market_status()

css_code = f"""
<style>
    #MainMenu, header, footer, div[class*="viewerBadge"], div[data-testid="stStatusWidget"] {{
        visibility: hidden !important;
        display: none !important;
    }}
    .block-container {{
        padding: 0rem 0.6rem !important;
        max-width: 100% !important;
    }}
    .custom-header {{
        height: 72px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        background-color: #0e1117;
        border-bottom: 1px solid #262730;
        padding: 0 12px;
        margin-bottom: 6px;
        direction: rtl;
    }}
    .header-title {{ font-size: 19px; font-weight: 700; color: #ffffff; margin: 0; }}
    .market-status {{
        font-size: 14px; font-weight: 700; color: {market_color};
        background: rgba(255,255,255,0.04); padding: 3px 12px;
        border-radius: 4px; border: 1px solid {market_color};
        white-space: nowrap;
    }}
    div[data-baseweb="select"] > div {{
        min-height: 28px !important; height: 28px !important; font-size: 13px !important;
        padding-top: 0px !important; padding-bottom: 0px !important; direction: rtl;
    }}
    div[data-testid="InputInstructions"] {{ display: none !important; }}
    .stButton button {{
        height: 28px !important; min-height: 28px !important; padding: 0px 10px !important;
        font-size: 13px !important; line-height: 1 !important; border-radius: 4px !important; white-space: nowrap !important;
    }}

    /* استجابة شريط التحكم على الجوال (Stretch بدون انضغاط) */
    @media (max-width: 768px) {{
        .header-title {{ font-size: 15px; }}
        div[data-testid="stHorizontalBlock"]:first-of-type {{
            display: flex !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(1) {{
            width: 72% !important;
            flex: 0 0 72% !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(2) {{
            width: 25% !important;
            flex: 0 0 25% !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(3) {{
            display: none !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(4),
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(5) {{
            width: 48.5% !important;
            flex: 0 0 48.5% !important;
        }}
    }}

    .welcome-container {{
        position: relative; width: 100%; height: calc(100vh - 125px); min-height: 500px;
        background-image: url("data:image/jpeg;base64,{bg_base64}");
        background-size: cover; background-position: center center; background-repeat: no-repeat;
        border-radius: 8px; overflow: hidden; direction: rtl;
    }}
    .glass-box {{
        background: rgba(14, 17, 23, 0.80); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 8px; color: #ffffff; padding: 14px;
    }}
    .glass-top-left {{ position: absolute; top: 18px; left: 18px; width: 330px; text-align: right; }}
    .glass-top-left h4 {{ margin: 0 0 6px 0; font-size: 14px; color: #eab308; border-bottom: 1px solid rgba(234, 179, 8, 0.3); padding-bottom: 4px; }}
    .glass-top-left p {{ margin: 0; font-size: 12px; line-height: 1.6; color: #e2e8f0; }}
    .glass-center {{ position: absolute; top: 62%; left: 50%; transform: translate(-50%, -50%); text-align: center; width: 88%; max-width: 480px; }}
    .glass-bottom-ticker {{
        position: absolute; bottom: 0; left: 0; width: 100%; height: 34px;
        background: rgba(10, 13, 18, 0.92); border-top: 1px solid rgba(255, 255, 255, 0.12);
        display: flex; align-items: center; overflow: hidden;
    }}
    .ticker-move {{ display: inline-block; white-space: nowrap; animation: tickerAnim 28s linear infinite; font-size: 12px; color: #f8fafc; }}
    @keyframes tickerAnim {{ 0% {{ transform: translateX(-100%); }} 100% {{ transform: translateX(100%); }} }}

    @media (max-width: 768px) {{
        .welcome-container {{
            display: flex; flex-direction: column; justify-content: flex-start;
            height: auto; min-height: 75vh; padding: 14px 12px 48px 12px; gap: 14px;
        }}
        .glass-top-left, .glass-center {{
            position: static; transform: none; width: 100%; max-width: 100%;
        }}
    }}
    .metrics-bar {{
        display: flex; justify-content: space-between; background: #1e222d;
        padding: 6px 10px; border-radius: 4px; font-size: 12px; margin-top: 6px; color: #d1d4dc; direction: rtl;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)
st.markdown(f'<div class="custom-header"><div class="header-title">المساعد الذكي للتداول والتحليل الفني</div><div class="market-status">{market_text}</div></div>', unsafe_allow_html=True)
col_search, col_btn_search, col_space, col_refresh, col_sound = st.columns([2.5, 0.8, 4.0, 0.9, 1.4])
symbol_options = [""] + list(MARKET_SYMBOLS.values())
reverse_map = {v: k for k, v in MARKET_SYMBOLS.items()}

with col_search:
    selected_label = st.selectbox(
        "رمز التداول",
        options=symbol_options,
        index=0,
        placeholder="اختر سهماً سعودياً أو عالمياً...",
        label_visibility="collapsed",
        key="search_select"
    )

with col_btn_search:
    if st.button("Search", use_container_width=True):
        if selected_label and selected_label in reverse_map:
            symbol = reverse_map[selected_label]
            if symbol not in st.session_state.tickers:
                st.session_state.tickers.append(symbol)
                st.rerun()

with col_refresh:
    if st.button("تحديث", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

with col_sound:
    sound_label = "تنبيه صوتي: مفعل" if st.session_state.sound_alert else "تنبيه صوتي: صامت"
    if st.button(sound_label, use_container_width=True):
        st.session_state.sound_alert = not st.session_state.sound_alert
        st.rerun()

st.markdown("<div style='margin-bottom: 6px;'></div>", unsafe_allow_html=True)

@st.cache_data(ttl=60)
def fetch_single_stock(ticker):
    try:
        df = yf.download(ticker, period="3mo", interval="1d", progress=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close']).reset_index()
        if df.empty:
            return None
        df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
        df['EMA21'] = df['Close'].ewm(span=21, adjust=False).mean()
        
        # حساب RSI 14
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df['RSI'] = 100 - (100 / (1 + (gain / loss)))
        
        # حساب ATR 14 لوقف الخسارة الفني الدقيق
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift())
        low_close = np.abs(df['Low'] - df['Close'].shift())
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['ATR'] = tr.rolling(window=14).mean()
        return df
    except Exception:
        return None

def fetch_all_parallel(tickers_list):
    results = {}
    with ThreadPoolExecutor(max_workers=6) as executor:
        future_to_ticker = {executor.submit(fetch_single_stock, t): t for t in tickers_list}
        for future in future_to_ticker:
            results[future_to_ticker[future]] = future.result()
    return results

@st.cache_data(ttl=120)
def get_live_ticker_strip():
    strip_symbols = [
        ("2222.SR", "أرامكو"), ("1120.SR", "الراجحي"), ("2010.SR", "سابك"),
        ("AAPL", "أبل"), ("NVDA", "إنفيديا"), ("GC=F", "الذهب"), ("BTC-USD", "بيتكوين")
    ]
    parts = []
    for sym, name in strip_symbols:
        df = fetch_single_stock(sym)
        if df is not None and len(df) >= 2:
            valid_closes = df['Close'].dropna()
            if len(valid_closes) >= 2:
                curr, prev = float(valid_closes.iloc[-1]), float(valid_closes.iloc[-2])
                if not pd.isna(curr) and not pd.isna(prev) and prev != 0:
                    pct = ((curr - prev) / prev) * 100
                    color = "#00e676" if pct >= 0 else "#ff5252"
                    sign = "+" if pct >= 0 else ""
                    parts.append(f"<span style='margin:0 16px;'>{name}: <b>{curr:.2f}</b> <span style='color:{color};'>({sign}{pct:.2f}%)</span></span>")
    return "".join(parts) if parts else "<span style='margin:0 16px;'>الأسواق السعودية والعالمية — الأسعار محدثة</span>"

def render_lightweight_chart(df, ticker_id):
    candles, ema9_data, ema21_data = [], [], []
    for _, row in df.iterrows():
        date_str = row['Date'].strftime('%Y-%m-%d')
        candles.append({
            "time": date_str,
            "open": round(float(row['Open']), 2),
            "high": round(float(row['High']), 2),
            "low": round(float(row['Low']), 2),
            "close": round(float(row['Close']), 2)
        })
        if not pd.isna(row['EMA9']):
            ema9_data.append({"time": date_str, "value": round(float(row['EMA9']), 2)})
        if not pd.isna(row['EMA21']):
            ema21_data.append({"time": date_str, "value": round(float(row['EMA21']), 2)})

    chart_html = f"""
    <div id="chart_{ticker_id}" style="width: 100%; height: 245px;"></div>
    <script src="https://unpkg.com"></script>
    <script>
        const chartContainer = document.getElementById('chart_{ticker_id}');
        const chart = LightweightCharts.createChart(chartContainer, {{
            layout: {{ background: {{ type: 'solid', color: '#131722' }}, textColor: '#d1d4dc' }},
            grid: {{ vertLines: {{ color: 'rgba(42, 46, 57, 0.4)' }}, horzLines: {{ color: 'rgba(42, 46, 57, 0.4)' }} }},
            crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
            rightPriceScale: {{ borderColor: 'rgba(197, 203, 206, 0.3)' }},
            timeScale: {{ borderColor: 'rgba(197, 203, 206, 0.3)' }},
            handleScale: {{ axisPressedMouseMove: true, mouseWheel: true, pinch: true }},
            handleScroll: {{ mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true }}
        }});
        const candleSeries = chart.addCandlestickSeries({{
            upColor: '#00e676', downColor: '#ff5252',
            borderDownColor: '#ff5252', borderUpColor: '#00e676',
            wickDownColor: '#ff5252', wickUpColor: '#00e676'
        }});
        candleSeries.setData({json.dumps(candles)});
        const ema9Series = chart.addLineSeries({{ color: '#38bdf8', lineWidth: 2 }});
        ema9Series.setData({json.dumps(ema9_data)});
        const ema21Series = chart.addLineSeries({{ color: '#fb923c', lineWidth: 2 }});
        ema21Series.setData({json.dumps(ema21_data)});
        chart.timeScale().fitContent();
        new ResizeObserver(entries => {{
            if (entries.length === 0 || entries[0].target !== chartContainer) return;
            chart.applyOptions({{ height: entries[0].contentRect.height, width: entries[0].contentRect.width }});
        }}).observe(chartContainer);
    </script>
    """
    components.html(chart_html, height=250)

if not st.session_state.tickers:
    live_strip_html = get_live_ticker_strip()
    welcome_html = f"""
    <div class="welcome-container">
        <div class="glass-box glass-top-left">
            <h4>فكرة المنصة وآلية العمل</h4>
            <p>غرفة عمليات شخصية ذكية لمتابعة الأسواق السعودية والعالمية، تجمع بين القراءة الفنية اللحظية وإدارة المخاطر الصارمة. يرصد النظام تقاطعات المتوسطات الأسية (EMA 9 و EMA 21)، ومؤشر القوة النسبية (RSI)، وضغط السيولة الفوري، مع توفير حاسبة حماية آلية تضمن ألا تتجاوز مخاطرتك في أي صفقة نسبة 2% من رأس المال.</p>
        </div>
        <div class="glass-box glass-center">
            <h3 style="margin:0 0 6px 0; font-size:18px; color:#eab308;">مرحباً بك في المساعد الذكي للتداول</h3>
            <p style="margin:0; font-size:12px; color:#cbd5e1;">اختر سهماً سعودياً أو عالمياً من القائمة أعلاه لبدء المراقبة والتحليل اللحظي</p>
        </div>
        <div class="glass-bottom-ticker"><div class="ticker-move">{live_strip_html}</div></div>
    </div>
    """
    st.markdown(welcome_html, unsafe_allow_html=True)
else:
    active_list = [st.session_state.expanded_ticker] if st.session_state.expanded_ticker else st.session_state.tickers
    all_stocks_data = fetch_all_parallel(active_list)
    alert_triggered = False

    for i in range(0, len(active_list), 2):
        cols = st.columns(1 if st.session_state.expanded_ticker else 2)
        for j in range(len(cols)):
            if i + j < len(active_list):
                ticker = active_list[i + j]
                display_name = MARKET_SYMBOLS.get(ticker, ticker)
                with cols[j]:
                    df = all_stocks_data.get(ticker)
                    if df is not None and not df.empty:
                        last_close = round(float(df['Close'].iloc[-1]), 2)
                        last_high = round(float(df['High'].iloc[-1]), 2)
                        last_low = round(float(df['Low'].iloc[-1]), 2)
                        last_rsi = round(float(df['RSI'].iloc[-1]), 1) if not pd.isna(df['RSI'].iloc[-1]) else 50.0
                        last_atr = float(df['ATR'].iloc[-1]) if not pd.isna(df['ATR'].iloc[-1]) else (last_close * 0.02)

                        # فحص التقاطع الإيجابي لـ EMA9 و EMA21 في الأسهم المفتوحة فقط
                        if len(df) >= 2:
                            ema9_curr, ema21_curr = df['EMA9'].iloc[-1], df['EMA21'].iloc[-1]
                            ema9_prev, ema21_prev = df['EMA9'].iloc[-2], df['EMA21'].iloc[-2]
                            if ema9_prev <= ema21_prev and ema9_curr > ema21_curr:
                                alert_triggered = True

                        candle_range = max(last_high - last_low, 0.01)
                        buy_pressure = int(round(((last_close - last_low) / candle_range) * 100))
                        sell_pressure = 100 - buy_pressure

                        # وقف الخسارة الفني المعتمد على ATR
                        stop_loss = round(max(last_close - (last_atr * 1.5), 0.01), 2)
                        risk_unit = max(last_close - stop_loss, last_close * 0.01)
                        target_1 = round(last_close + (risk_unit * 1.5), 2)
                        target_2 = round(last_close + (risk_unit * 2.5), 2)

                        c_title, c_exp, c_close = st.columns([7, 1, 1])
                        with c_title:
def render_lightweight_chart(df, ticker_id):
    candles, ema9_data, ema21_data = [], [], []
    for _, row in df.iterrows():
        date_str = row['Date'].strftime('%Y-%m-%d')
        candles.append({"time": date_str, "open": round(float(row['Open']), 2), "high": round(float(row['High']), 2), "low": round(float(row['Low']), 2), "close": round(float(row['Close']), 2)})
        if not pd.isna(row['EMA9']):
            ema9_data.append({"time": date_str, "value": round(float(row['EMA9']), 2)})
        if not pd.isna(row['EMA21']):
            ema21_data.append({"time": date_str, "value": round(float(row['EMA21']), 2)})

    chart_html = f"""
    <div id="chart_{ticker_id}" style="width: 100%; height: 245px;"></div>
    <script src="https://unpkg.com"></script>
    <script>
        const chartContainer = document.getElementById('chart_{ticker_id}');
        const chart = LightweightCharts.createChart(chartContainer, {{
            layout: {{ background: {{ type: 'solid', color: '#131722' }}, textColor: '#d1d4dc' }},
            grid: {{ vertLines: {{ color: 'rgba(42, 46, 57, 0.4)' }}, horzLines: {{ color: 'rgba(42, 46, 57, 0.4)' }} }},
            crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
            rightPriceScale: {{ borderColor: 'rgba(197, 203, 206, 0.3)' }},
            timeScale: {{ borderColor: 'rgba(197, 203, 206, 0.3)' }},
            handleScale: {{ axisPressedMouseMove: true, mouseWheel: true, pinch: true }},
            handleScroll: {{ mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true }}
        }});
        const candleSeries = chart.addCandlestickSeries({{ upColor: '#00e676', downColor: '#ff5252', borderDownColor: '#ff5252', borderUpColor: '#00e676', wickDownColor: '#ff5252', wickUpColor: '#00e676' }});
        candleSeries.setData({json.dumps(candles)});
        const ema9Series = chart.addLineSeries({{ color: '#38bdf8', lineWidth: 2 }});
        ema9Series.setData({json.dumps(ema9_data)});
        const ema21Series = chart.addLineSeries({{ color: '#fb923c', lineWidth: 2 }});
        ema21Series.setData({json.dumps(ema21_data)});
        chart.timeScale().fitContent();
        new ResizeObserver(entries => {{
            if (entries.length === 0 || entries[0].target !== chartContainer) return;
            chart.applyOptions({{ height: entries[0].contentRect.height, width: entries[0].contentRect.width }});
        }}).observe(chartContainer);
    </script>
    """
    components.html(chart_html, height=250)

if not st.session_state.tickers:
    live_strip_html = get_live_ticker_strip()
    welcome_html = f"""
    <div class="welcome-container">
        <div class="glass-box glass-top-left">
            <h4>فكرة المنصة وآلية العمل</h4>
            <p>غرفة عمليات شخصية ذكية لمتابعة الأسواق السعودية والعالمية، تجمع بين القراءة الفنية اللحظية وإدارة المخاطر الصارمة. يرصد النظام تقاطعات المتوسطات الأسية (EMA 9 و EMA 21)، ومؤشر القوة النسبية (RSI)، وضغط السيولة الفوري، مع توفير حاسبة حماية آلية تضمن ألا تتجاوز مخاطرتك في أي صفقة نسبة 2% من رأس المال.</p>
        </div>
        <div class="glass-box glass-center">
            <h3 style="margin:0 0 6px 0; font-size:18px; color:#eab308;">مرحباً بك في المساعد الذكي للتداول</h3>
            <p style="margin:0; font-size:12px; color:#cbd5e1;">اختر سهماً سعودياً أو عالمياً من القائمة أعلاه لبدء المراقبة والتحليل اللحظي</p>
        </div>
        <div class="glass-bottom-ticker"><div class="ticker-move">{live_strip_html}</div></div>
    </div>
    """
    st.markdown(welcome_html, unsafe_allow_html=True)
else:
    active_list = [st.session_state.expanded_ticker] if st.session_state.expanded_ticker else st.session_state.tickers
    all_stocks_data = fetch_all_parallel(active_list)
    alert_triggered = False

    for i in range(0, len(active_list), 2):
        cols = st.columns(1 if st.session_state.expanded_ticker else 2)
        for j in range(len(cols)):
            if i + j < len(active_list):
                ticker = active_list[i + j]
                display_name = MARKET_SYMBOLS.get(ticker, ticker)
                with cols[j]:
                    df = all_stocks_data.get(ticker)
                    if df is not None and not df.empty:
                        last_close = round(float(df['Close'].iloc[-1]), 2)
                        last_high = round(float(df['High'].iloc[-1]), 2)
                        last_low = round(float(df['Low'].iloc[-1]), 2)
                        last_rsi = round(float(df['RSI'].iloc[-1]), 1) if not pd.isna(df['RSI'].iloc[-1]) else 50.0
                        last_atr = float(df['ATR'].iloc[-1]) if not pd.isna(df['ATR'].iloc[-1]) else (last_close * 0.02)

                        if len(df) >= 2:
                            if df['EMA9'].iloc[-2] <= df['EMA21'].iloc[-2] and df['EMA9'].iloc[-1] > df['EMA21'].iloc[-1]:
                                alert_triggered = True

                        candle_range = max(last_high - last_low, 0.01)
                        buy_pressure = int(round(((last_close - last_low) / candle_range) * 100))
                        sell_pressure = 100 - buy_pressure
                        stop_loss = round(max(last_close - (last_atr * 1.5), 0.01), 2)
                        risk_unit = max(last_close - stop_loss, last_close * 0.01)
                        target_1 = round(last_close + (risk_unit * 1.5), 2)
                        target_2 = round(last_close + (risk_unit * 2.5), 2)

                        c_title, c_exp, c_close = st.columns([7, 1, 1])
                        with c_title:
                            st.markdown(f"<div style='font-size:14px; font-weight:bold; color:#fff; padding-top:4px; direction:rtl;'>{display_name} — السعر: {last_close}</div>", unsafe_allow_html=True)
                        with c_exp:
                            if st.button("⛶", key=f"exp_{ticker}"):
                                st.session_state.expanded_ticker = None if st.session_state.expanded_ticker == ticker else ticker
                                st.rerun()
                        with c_close:
                            if st.button("✕", key=f"cls_{ticker}"):
                                st.session_state.tickers.remove(ticker)
                                if st.session_state.expanded_ticker == ticker:
                                    st.session_state.expanded_ticker = None
                                st.rerun()

                        st.markdown(f'<div style="display:flex; width:100%; height:18px; border-radius:3px; overflow:hidden; font-size:11px; font-weight:bold; margin:4px 0;"><div style="width:{buy_pressure}%; background:#00e676; color:#000; text-align:center; line-height:18px;">شراء {buy_pressure}%</div><div style="width:{sell_pressure}%; background:#ff5252; color:#fff; text-align:center; line-height:18px;">بيع {sell_pressure}%</div></div>', unsafe_allow_html=True)
                        clean_id = ticker.replace(".", "_").replace("=", "_").replace("-", "_").replace("^", "")
                        render_lightweight_chart(df, clean_id)
                        st.markdown(f'<div class="metrics-bar"><span>الهدف 1: <b style="color:#00e676;">{target_1}</b></span><span>الهدف 2: <b style="color:#00e676;">{target_2}</b></span><span>وقف الخسارة: <b style="color:#ff5252;">{stop_loss}</b></span><span>RSI: <b style="color:#38bdf8;">{last_rsi}</b></span></div>', unsafe_allow_html=True)

                        st.markdown("<div style='font-size:12px; font-weight:bold; color:#eab308; margin-top:6px; direction:rtl;'>حاسبة حماية رأس المال (مخاطرة 2% كحد أقصى)</div>", unsafe_allow_html=True)
                        calc_c1, calc_c2, calc_c3 = st.columns([1.2, 1.2, 1.6])
                        with calc_c1:
                            calc_price = st.number_input("سعر السهم", value=float(last_close), min_value=0.01, step=0.1, key=f"p_{ticker}")
                        with calc_c2:
                            calc_capital = st.number_input("المبلغ", value=10000.0, min_value=100.0, step=500.0, key=f"cap_{ticker}")
                        with calc_c3:
                            max_risk_amount = calc_capital * 0.02
                            risk_per_share = max(calc_price - stop_loss, calc_price * 0.02)
                            final_shares = min(int(max_risk_amount // risk_per_share), int(calc_capital // calc_price))
                            total_cost = round(final_shares * calc_price, 2)
                            st.markdown(f'<div style="background:#181c27; border:1px solid #2a2e39; border-radius:4px; padding:6px 10px; margin-top:22px; font-size:12px; color:#e2e8f0; direction:rtl;">الأسهم الآمنة: <b style="color:#00e676; font-size:14px;">{final_shares}</b> سهم<br><span style="color:#94a3b8; font-size:11px;">التكلفة: {total_cost} | المخاطرة: {round(max_risk_amount, 1)}</span></div>', unsafe_allow_html=True)

                        with st.expander("نسخ خطة الصفقة"):
                            plan_text = f"السهم: {display_name}\nسعر الدخول: {calc_price}\nالكمية الآمنة (2%): {final_shares}\nالهدف الأول: {target_1}\nالهدف الثاني: {target_2}\nوقف الخسارة (ATR): {stop_loss}"
                            st.code(plan_text, language="text")
                    else:
                        st.error(f"تعذر جلب بيانات الرمز: {display_name}")
                        if st.button("إزالة", key=f"err_{ticker}"):
                            st.session_state.tickers.remove(ticker)
                            st.rerun()

    if alert_triggered and st.session_state.sound_alert:
        components.html("<script>const ctx = new (window.AudioContext || window.webkitAudioContext)(); const osc = ctx.createOscillator(); osc.type = 'sine'; osc.frequency.setValueAtTime(880, ctx.currentTime); osc.connect(ctx.destination); osc.start(); osc.stop(ctx.currentTime + 0.25);</script>", height=0)
