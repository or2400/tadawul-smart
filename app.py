import streamlit as st
import yfinance as yf
import pandas as pd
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

TADAWUL_SYMBOLS = {
    "2222.SR": "2222 - أرامكو السعودية",
    "1120.SR": "1120 - مصرف الراجحي",
    "1180.SR": "1180 - البنك الأهلي السعودي",
    "2010.SR": "2010 - سابك",
    "1150.SR": "1150 - مصرف الإنماء",
    "1140.SR": "1140 - بنك البلاد",
    "1010.SR": "1010 - بنك الرياض",
    "1060.SR": "1060 - البنك السعودي الأول",
    "1050.SR": "1050 - البنك السعودي الفرنسي",
    "1080.SR": "1080 - البنك العربي الوطني",
    "1020.SR": "1020 - بنك الجزيرة",
    "1030.SR": "1030 - البنك السعودي للاستثمار",
    "7010.SR": "7010 - إس تي سي (الاتصالات)",
    "7020.SR": "7020 - موبايلي",
    "7030.SR": "7030 - زين السعودية",
    "7040.SR": "7040 - عذيب للاتصالات",
    "2082.SR": "2082 - أكوا باور",
    "5110.SR": "5110 - كهرباء السعودية",
    "2020.SR": "2020 - سابك للمغذيات الزراعية",
    "1211.SR": "1211 - معادن",
    "2380.SR": "2380 - بترو رابغ",
    "2350.SR": "2350 - كيان السعودية",
    "2310.SR": "2310 - سبكيم العالمية",
    "2290.SR": "2290 - ينساب",
    "2060.SR": "2060 - التصنيع الوطنية",
    "2250.SR": "2250 - المجموعة السعودية",
    "2330.SR": "2330 - المتقدمة",
    "2001.SR": "2001 - كيمانول",
    "2170.SR": "2170 - اللجين",
    "2210.SR": "2210 - نماء للكيماويات",
    "4001.SR": "4001 - أسواق العثيم",
    "4002.SR": "4002 - المواساة",
    "4004.SR": "4004 - دله الصحية",
    "4005.SR": "4005 - رعاية",
    "4007.SR": "4007 - الحمادي",
    "4009.SR": "4009 - السعودي الألماني الصحية",
    "4013.SR": "4013 - سليمان الحبيب",
    "4014.SR": "4014 - دار المعدات",
    "4190.SR": "4190 - جرير",
    "4051.SR": "4051 - باعظيم",
    "4240.SR": "4240 - سينومي ريتيل",
    "4003.SR": "4003 - إكسترا",
    "4161.SR": "4161 - بن داود",
    "4164.SR": "4164 - النهدي",
    "4260.SR": "4260 - بدجت السعودية",
    "4261.SR": "4261 - ذيب",
    "4262.SR": "4262 - لومي",
    "4030.SR": "4030 - البحري",
    "4031.SR": "4031 - الخدمات الأرضية",
    "4040.SR": "4040 - سابتكو",
    "4110.SR": "4110 - باتك",
    "4200.SR": "4200 - الدريس",
    "2280.SR": "2280 - المراعي",
    "2050.SR": "2050 - صافولا",
    "2270.SR": "2270 - سدافكو",
    "6001.SR": "6001 - حلواني إخوان",
    "6002.SR": "6002 - هرفي للأغذية",
    "6004.SR": "6004 - كاتريون (التموين)",
    "6010.SR": "6010 - نادك",
    "6012.SR": "6012 - ريدان",
    "6013.SR": "6013 - التطويرية الغذائية",
    "6014.SR": "6014 - الآمار",
    "6015.SR": "6015 - أمريكانا",
    "6020.SR": "6020 - جاكو",
    "6040.SR": "6040 - تبوك الزراعية",
    "6050.SR": "6050 - الأسماك",
    "6060.SR": "6060 - الشرقية للتنمية",
    "6070.SR": "6070 - الجوف الزراعية",
    "6090.SR": "6090 - جازادكو",
    "4300.SR": "4300 - دار الأركان",
    "4310.SR": "4310 - مدينة المعرفة",
    "4320.SR": "4320 - الأندلس",
    "4321.SR": "4321 - سينومي سنترز",
    "4322.SR": "4322 - رتال",
    "4250.SR": "4250 - جبل عمر",
    "4220.SR": "4220 - إعمار",
    "4150.SR": "4150 - التعمير",
    "4100.SR": "4100 - مكة للإنشاء",
    "4090.SR": "4090 - طيبة",
    "4020.SR": "4020 - العقارية",
    "8010.SR": "8010 - التعاونية",
    "8210.SR": "8210 - بوبا العربية",
    "8030.SR": "8030 - ميدغلف للتأمين",
    "8040.SR": "8040 - أليانز إس إف",
    "8050.SR": "8050 - سلامة",
    "8060.SR": "8060 - ولاء",
    "8070.SR": "8070 - الدرع العربي",
    "8100.SR": "8100 - سايكو",
    "8120.SR": "8120 - إتحاد الخليج الأهلية",
    "8150.SR": "8150 - أسيج",
    "8160.SR": "8160 - التأمين العربية",
    "8170.SR": "8170 - الاتحاد",
    "8180.SR": "8180 - الصقر للتأمين",
    "8190.SR": "8190 - المتحدة للتأمين",
    "8200.SR": "8200 - الإعادة السعودية",
    "8230.SR": "8230 - تكافل الراجحي",
    "8240.SR": "8240 - تشب",
    "8250.SR": "8250 - جي آي جي",
    "8260.SR": "8260 - الخليجية العامة",
    "8280.SR": "8280 - العالمية",
    "8300.SR": "8300 - الوطنية",
    "8310.SR": "8310 - أمانة للتأمين",
    "8311.SR": "8311 - عناية",
    "7200.SR": "7200 - أم آي إس (المعمر)",
    "7201.SR": "7201 - بحر العرب",
    "7202.SR": "7202 - سلوشنز",
    "7203.SR": "7203 - علم",
    "7204.SR": "7204 - توبي",
    "1830.SR": "1830 - لجام للرياضة (وقت اللياقة)",
    "1831.SR": "1831 - مهارة",
    "1832.SR": "1832 - صدر",
    "1833.SR": "1833 - الموارد",
    "4290.SR": "4290 - الخليج للتدريب",
    "4291.SR": "4291 - الوطنية للتعليم",
    "4292.SR": "4292 - عطاء",
    "3001.SR": "3001 - أسمنت حائل",
    "3002.SR": "3002 - أسمنت نجران",
    "3003.SR": "3003 - أسمنت المدينة",
    "3004.SR": "3004 - أسمنت الشمالية",
    "3005.SR": "3005 - أسمنت أم القرى",
    "3007.SR": "3007 - الواحة",
    "3008.SR": "3008 - الكثيري",
    "3010.SR": "3010 - أسمنت العربية",
    "3020.SR": "3020 - أسمنت اليمامة",
    "3030.SR": "3030 - أسمنت السعودية",
    "3040.SR": "3040 - أسمنت القصيم",
    "3050.SR": "3050 - أسمنت الجنوب",
    "3060.SR": "3060 - أسمنت ينبع",
    "3080.SR": "3080 - أسمنت الشرقية",
    "3090.SR": "3090 - أسمنت تبوك",
    "3091.SR": "3091 - أسمنت الجوف",
    "1301.SR": "1301 - أسلاك",
    "1302.SR": "1302 - بوان",
    "1303.SR": "1303 - الصناعات الكهربائية",
    "1304.SR": "1304 - اليمامة للحديد",
    "1320.SR": "1320 - أنابيب السعودية",
    "1321.SR": "1321 - أنابيب الشرق",
    "1322.SR": "1322 - أماك",
    "2040.SR": "2040 - الخزف السعودي",
    "2110.SR": "2110 - الكابلات السعودية",
    "2140.SR": "2140 - أيان",
    "2150.SR": "2150 - زجاج",
    "2160.SR": "2160 - أميانتيت",
    "2180.SR": "2180 - فيبكو",
    "2190.SR": "2190 - سيسكو القابضة",
    "2200.SR": "2200 - أنابيب",
    "2220.SR": "2220 - معدنية",
    "2240.SR": "2240 - الزامل للصناعة",
    "2300.SR": "2300 - صناعة الورق",
    "2320.SR": "2320 - البابطين",
    "2340.SR": "2340 - العبداللطيف",
    "2360.SR": "2360 - الفخارية",
    "2370.SR": "2370 - مسك",
    "4070.SR": "4070 - تهامة",
    "4071.SR": "4071 - العربية",
    "4072.SR": "4072 - إم بي سي",
    "4210.SR": "4210 - الأبحاث والإعلام",
    "9405.SR": "9405 - صندوق البلاد للذهب"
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

st.markdown(f"""
<style>
    /* إخفاء قوائم وأيقونات Streamlit السفلية والعلوية بالكامل */
    #MainMenu, header, footer, div[class*="viewerBadge"], div[data-testid="stStatusWidget"] {{
        visibility: hidden !important;
        display: none !important;
    }}
    .block-container {{
        padding-top: 0rem !important;
        padding-bottom: 0rem !important;
        padding-left: 0.6rem !important;
        padding-right: 0.6rem !important;
        max-width: 100% !important;
    }}
    
    /* الهيدر العلوي المدمج 72px */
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
    .header-title {{
        font-size: 19px;
        font-weight: 700;
        color: #ffffff;
        margin: 0;
    }}
    .market-status {{
        font-size: 14px;
        font-weight: 700;
        color: {market_color};
        background: rgba(255,255,255,0.04);
        padding: 3px 12px;
        border-radius: 4px;
        border: 1px solid {market_color};
    }}

    /* إجبار شريط التحكم على البقاء في سطر واحد حتى في الجوال */
    div[data-testid="stHorizontalBlock"]:first-of-type {{
        flex-wrap: nowrap !important;
        gap: 6px !important;
        align-items: center !important;
    }}
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"] {{
        min-width: 0 !important;
        flex: 1 1 auto !important;
    }}
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(1) {{
        flex: 3.5 1 auto !important;
    }}
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(3) {{
        display: none !important;
    }}
    @media (min-width: 769px) {{
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(3) {{
            display: block !important;
            flex: 4 1 auto !important;
        }}
    }}

    /* ارتفاع 28px موحد لجميع عناصر شريط التحكم */
    div[data-baseweb="select"] > div {{
        min-height: 28px !important;
        height: 28px !important;
        font-size: 12px !important;
        padding-top: 0px !important;
        padding-bottom: 0px !important;
        direction: rtl;
    }}
    div[data-testid="InputInstructions"] {{
        display: none !important;
    }}
    .stButton button {{
        height: 28px !important;
        min-height: 28px !important;
        padding: 0px 8px !important;
        font-size: 12px !important;
        line-height: 1 !important;
        border-radius: 4px !important;
        white-space: nowrap !important;
    }}

    /* واجهة الترحيب والصورة */
    .welcome-container {{
