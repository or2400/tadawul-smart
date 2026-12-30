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

MARKET_SYMBOLS = {
    "2222.SR": "2222 - أرامكو السعودية", "1120.SR": "1120 - مصرف الراجحي", "1180.SR": "1180 - البنك الأهلي السعودي",
    "2010.SR": "2010 - سابك", "1150.SR": "1150 - مصرف الإنماء", "1140.SR": "1140 - بنك البلاد",
    "1010.SR": "1010 - بنك الرياض", "1060.SR": "1060 - البنك السعودي الأول", "1050.SR": "1050 - البنك السعودي الفرنسي",
    "1080.SR": "1080 - البنك العربي الوطني", "1020.SR": "1020 - بنك الجزيرة", "1030.SR": "1030 - البنك السعودي للاستثمار",
    "7010.SR": "7010 - إس تي سي", "7020.SR": "7020 - موبايلي", "7030.SR": "7030 - زين السعودية",
    "7040.SR": "7040 - عذيب", "2082.SR": "2082 - أكوا باور", "5110.SR": "5110 - كهرباء السعودية",
    "2020.SR": "2020 - سابك للمغذيات", "1211.SR": "1211 - معادن", "2380.SR": "2380 - بترو رابغ",
    "2350.SR": "2350 - كيان السعودية", "2310.SR": "2310 - سبكيم", "2290.SR": "2290 - ينساب",
    "2060.SR": "2060 - التصنيع", "2250.SR": "2250 - المجموعة السعودية", "2330.SR": "2330 - المتقدمة",
    "4001.SR": "4001 - أسواق العثيم", "4002.SR": "4002 - المواساة", "4004.SR": "4004 - دله الصحية",
    "4013.SR": "4013 - سليمان الحبيب", "4190.SR": "4190 - جرير", "4003.SR": "4003 - إكسترا",
    "4161.SR": "4161 - بن داود", "4164.SR": "4164 - النهدي", "4260.SR": "4260 - بدجت",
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
    "AAPL": "AAPL - أبل (أمريكي)", "NVDA": "NVDA - إنفيديا (أمريكي)", "TSLA": "TSLA - تسلا (أمريكي)",
    "MSFT": "MSFT - مايكروسوفت (أمريكي)", "AMZN": "AMZN - أمازون (أمريكي)", "META": "META - ميتا (أمريكي)",
    "GOOGL": "GOOGL - جوجل (أمريكي)", "AMD": "AMD - إي إم دي (أمريكي)", "NFLX": "NFLX - نتفليكس (أمريكي)",
    "GC=F": "GC=F - الذهب العالمي", "SI=F": "SI=F - الفضة العالمية", "CL=F": "CL=F - النفط الخام",
    "BTC-USD": "BTC-USD - بيتكوين", "ETH-USD": "ETH-USD - إيثيريوم", "^GSPC": "^GSPC - مؤشر S&P 500"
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
    selected_label = st.selectbox("رمز التداول", options=symbol_options, index=0, placeholder="اختر سهماً سعودياً أو عالمياً...", label_visibility="collapsed", key="search_select")

with col_btn_search:
    if st.button("Search", use_container_width=True):
        if selected_label and selected_label in reverse_map:
            symbol = reverse_map[selected_label]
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
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df['RSI'] = 100 - (100 / (1 + (gain / loss)))
        tr = pd.concat([
            df['High'] - df['Low'],
            np.abs(df['High'] - df['Close'].shift()),
            np.abs(df['Low'] - df['Close'].shift())
        ], axis=1).max(axis=1)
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
