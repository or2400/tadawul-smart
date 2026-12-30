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

st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide", initial_sidebar_state="collapsed")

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

CATEGORIZED_MARKETS = {
    "الأسهم": {
        "2222.SR": "2222 - أرامكو السعودية", "1120.SR": "1120 - مصرف الراجحي",
        "1180.SR": "1180 - البنك الأهلي السعودي", "2010.SR": "2010 - سابك",
        "1150.SR": "1150 - مصرف الإنماء", "1140.SR": "1140 - بنك البلاد",
        "1010.SR": "1010 - بنك الرياض", "7010.SR": "7010 - إس تي سي",
        "7020.SR": "7020 - موبايلي", "2082.SR": "2082 - أكوا باور",
        "5110.SR": "5110 - كهرباء السعودية", "1211.SR": "1211 - معادن",
        "4013.SR": "4013 - سليمان الحبيب", "4190.SR": "4190 - جرير",
        "4164.SR": "4164 - النهدي", "4200.SR": "4200 - الدريس",
        "2280.SR": "2280 - المراعي", "4300.SR": "4300 - دار الأركان",
        "8010.SR": "8010 - التعاونية", "8210.SR": "8210 - بوبا العربية",
        "7203.SR": "7203 - علم", "7202.SR": "7202 - سلوشنز",
        "AAPL": "AAPL - أبل (أمريكي)", "NVDA": "NVDA - إنفيديا (أمريكي)",
        "TSLA": "TSLA - تسلا (أمريكي)", "MSFT": "MSFT - مايكروسوفت (أمريكي)",
        "AMZN": "AMZN - أمازون (أمريكي)", "META": "META - ميتا (أمريكي)",
        "GOOGL": "GOOGL - جوجل (أمريكي)", "AMD": "AMD - إي إم دي (أمريكي)"
    },
    "المؤشرات": {
        "^TASI.SR": "TASI - المؤشر العام السعودي",
        "^GSPC": "S&P 500 - مؤشر ستاندرد آند بورز",
        "^IXIC": "NASDAQ - مؤشر ناسداك المركب",
        "^DJI": "DOW JONES - مؤشر داو جونز",
        "^FTSE": "FTSE 100 - المؤشر البريطاني",
        "^GDAXI": "DAX - المؤشر الألماني"
    },
    "السلع": {
        "GC=F": "GOLD - الذهب العالمي (أونصة)",
        "SI=F": "SILVER - الفضة العالمية",
        "CL=F": "WTI - النفط الخام الأمريكي",
        "BZ=F": "BRENT - نفط برنت",
        "NG=F": "NATURAL GAS - الغاز الطبيعي",
        "HG=F": "COPPER - النحاس"
    },
    "الفوركس": {
        "EURUSD=X": "EUR/USD - اليورو مقابل الدولار",
        "GBPUSD=X": "GBP/USD - الباوند مقابل الدولار",
        "USDJPY=X": "USD/JPY - الدولار مقابل الين",
        "USDCHF=X": "USD/CHF - الدولار مقابل الفرنك",
        "AUDUSD=X": "AUD/USD - الدولار الأسترالي",
        "USDCAD=X": "USD/CAD - الدولار الكندي",
        "SAR=X": "USD/SAR - الدولار مقابل الريال"
    },
    "العملات المشفرة": {
        "BTC-USD": "BTC - بيتكوين",
        "ETH-USD": "ETH - إيثيريوم",
        "SOL-USD": "SOL - سولانا",
        "XRP-USD": "XRP - ريبل",
        "BNB-USD": "BNB - بينانس كوين",
        "ADA-USD": "ADA - كاردانو",
        "AVAX-USD": "AVAX - أفالانش",
        "LINK-USD": "LINK - تشين لينك",
        "PEPE24478-USD": "PEPE - عملة بيبي",
        "SHIB-USD": "SHIB - شيبا إينو",
        "DOGE-USD": "DOGE - دوجكوين",
        "FLOKI-USD": "FLOKI - فلوكي",
        "BONK-USD": "BONK - بونك",
        "WIF-USD": "WIF - دوج ويف هات",
        "BOME-USD": "BOME - بوك أوف ميم"
    },
    "صناديق الاستثمار المتداولة": {
        "9405.SR": "9405 - صندوق البلاد للذهب",
        "9403.SR": "9403 - صندوق الإنماء للذهب",
        "4330.SR": "4330 - الرياض ريت",
        "SPY": "SPY - صندوق S&P 500",
        "QQQ": "QQQ - صندوق ناسداك 100",
        "GLD": "GLD - صندوق الذهب العالمي",
        "IBIT": "IBIT - صندوق بلاك روك بيتكوين"
    }
}

# دمج جميع الرموز في قاموس موحد للبحث السريع والعرض
MARKET_SYMBOLS = {}
for cat_items in CATEGORIZED_MARKETS.values():
    MARKET_SYMBOLS.update(cat_items)

def get_price_decimals(price):
    if price < 0.001:
        return 8
    elif price < 2.0:
        return 4
    return 2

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
    @media (min-width: 769px) {{
        div[data-testid="stHorizontalBlock"]:first-of-type {{
            direction: rtl !important;
        }}
    }}
    @media (max-width: 768px) {{
        .header-title {{ font-size: 15px; }}
        div[data-testid="stHorizontalBlock"]:first-of-type {{
            display: flex !important;
            flex-wrap: wrap !important;
            direction: rtl !important;
            gap: 6px !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(1) {{
            width: 35% !important;
            flex: 0 0 35% !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(2) {{
            width: 40% !important;
            flex: 0 0 40% !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(3) {{
            width: 21% !important;
            flex: 0 0 21% !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(4) {{
            display: none !important;
        }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(5),
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(6) {{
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

col_cat, col_search, col_btn_search, col_space, col_refresh, col_sound = st.columns([1.6, 2.2, 0.8, 2.5, 0.9, 1.6])

with col_cat:
    category_choice = st.selectbox(
        "الفئة",
        options=["الكل"] + list(CATEGORIZED_MARKETS.keys()),
        index=0,
        label_visibility="collapsed",
        key="cat_select"
    )

if category_choice == "الكل":
    active_dict = MARKET_SYMBOLS
else:
    active_dict = CATEGORIZED_MARKETS[category_choice]

symbol_options = [""] + list(active_dict.values())
reverse_map = {v: k for k, v in active_dict.items()}

with col_search:
    selected_label = st.selectbox(
        "رمز التداول",
        options=symbol_options,
        index=0,
        placeholder=f"اختر من {category_choice}...",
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

