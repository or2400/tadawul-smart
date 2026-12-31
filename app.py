import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
from streamlit_lightweight_charts import renderLightweightCharts
from streamlit_autorefresh import st_autorefresh

# إعدادات الصفحة
st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide")

# تحديث تلقائي كل 30 ثانية لقراءة السوق بشكل مباشر
st_autorefresh(interval=30000, key="market_live_refresh")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #ffffff; direction: rtl; text-align: right; }
    .signal-buy { background-color: #1b4332; color: #40c057; padding: 12px; border-radius: 6px; text-align: center; font-weight: bold; font-size: 18px; margin-bottom: 10px; }
    .signal-sell { background-color: #4a151b; color: #fa5252; padding: 12px; border-radius: 6px; text-align: center; font-weight: bold; font-size: 18px; margin-bottom: 10px; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: right;'>المساعد الذكي للتداول والتحليل الفني (مباشر 🔴)</h2>", unsafe_allow_html=True)

# قاموس تصنيف الأسواق الشامل
MARKETS = {
    "الكل": {
        "PEPE - عملة بيبي": "PEPE24478-USD",
        "Bitcoin - بيتكوين": "BTC-USD",
        "Ethereum - إيثيريوم": "ETH-USD",
        "Gold - الذهب": "GC=F",
        "Silver - الفضة": "SI=F",
        "Crude Oil - النفط الخام": "CL=F",
        "EUR/USD - يورو / دولار": "EURUSD=X",
        "USD/SAR - دولار / ريال": "SAR=X",
        "TASI - مؤشر تاسي السعودي": "^TASI.SR",
        "S&P 500 - مؤشر إس آند بي": "^GSPC",
        "NASDAQ - مؤشر ناسداك": "^IXIC",
        "أرامكو السعودية (2222)": "2222.SR",
        "مصرف الراجحي (1120)": "1120.SR",
        "Apple - آبل": "AAPL",
        "NVIDIA - إنفيديا": "NVDA",
        "SPY - صندوق S&P 500": "SPY",
        "QQQ - صندوق ناسداك": "QQQ"
    },
    "العملات المشفرة": {
        "PEPE - عملة بيبي": "PEPE24478-USD",
        "Bitcoin - بيتكوين": "BTC-USD",
        "Ethereum - إيثيريوم": "ETH-USD",
        "Solana - سولانا": "SOL-USD",
        "XRP - ريبل": "XRP-USD",
        "Dogecoin - دوجكوين": "DOGE-USD"
    },
    "الأسهم": {
        "أرامكو السعودية (2222)": "2222.SR",
        "مصرف الراجحي (1120)": "1120.SR",
        "STC - الاتصالات السعودية": "7010.SR",
        "Apple - آبل": "AAPL",
        "NVIDIA - إنفيديا": "NVDA",
        "Tesla - تسلا": "TSLA",
        "Microsoft - مايكروسوفت": "MSFT"
    },
    "السلع": {
        "Gold - الذهب": "GC=F",
        "Silver - الفضة": "SI=F",
        "Crude Oil - النفط الخام": "CL=F",
        "Natural Gas - الغاز الطبيعي": "NG=F",
        "Copper - النحاس": "HG=F"
    },
    "الفوركس": {
        "EUR/USD - يورو / دولار": "EURUSD=X",
        "GBP/USD - باوند / دولار": "GBPUSD=X",
        "USD/JPY - دولار / ين": "USDJPY=X",
        "USD/SAR - دولار / ريال": "SAR=X",
        "XAU/USD - الذهب مقابل الدولار": "GC=F"
    },
    "المؤشرات": {
        "TASI - مؤشر تاسي السعودي": "^TASI.SR",
        "S&P 500 - مؤشر إس آند بي": "^GSPC",
        "NASDAQ - مؤشر ناسداك": "^IXIC",
        "Dow Jones - داو جونز": "^DJI"
    },
    "صندوق الاستثمار المتداول": {
        "SPY - صندوق SPDR S&P 500": "SPY",
        "QQQ - صندوق Invesco QQQ": "QQQ",
        "GLD - صندوق الذهب": "GLD",
        "IWM - صندوق راسل 2000": "IWM"
    }
}

# شريط التحكم العلوي
col1, col2, col3, col4, col5 = st.columns([1.5, 2, 1.5, 1, 1])

with col1:
    selected_category = st.selectbox("اكتشف الأسواق", list(MARKETS.keys()))

with col2:
    assets_dict = MARKETS[selected_category]
    selected_asset_name = st.selectbox("اختر الأصل", list(assets_dict.keys()))
    symbol = assets_dict[selected_asset_name]

with col3:
    custom_symbol = st.text_input("أو ابحث برمز مخصص", placeholder="مثال: BTC-USD أو 2222.SR")
    if custom_symbol.strip():
        clean_sym = custom_symbol.strip().upper().replace("/", "-")
        if clean_sym == "PEPE-USD":
            clean_sym = "PEPE24478-USD"
        symbol = clean_sym

with col4:
    timeframe = st.selectbox("الإطار الزمني", ["1m", "5m", "15m", "1h", "1d"], index=2)

with col5:
    period = st.selectbox("المدة", ["1d", "5d", "1mo", "3mo", "1y"], index=1)

# جلب البيانات الحية بدون تخزين مؤقت طويل لضمان القراءة المباشرة
def get_live_data(ticker, p, tf):
    df = yf.download(ticker, period=p, interval=tf, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

df = get_live_data(symbol, period, timeframe)

if not df.empty and len(df) > 25:
    # حساب المؤشرات الفنية
    df['RSI'] = RSIIndicator(close=df['Close'], window=14).rsi()
    macd = MACD(close=df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    df['EMA_20'] = EMAIndicator(close=df['Close'], window=20).ema_indicator()
    df['EMA_50'] = EMAIndicator(close=df['Close'], window=50).ema_indicator()

    # منطق الذكاء الاصطناعي لتحديد نقاط الدخول والخروج (اللون الأصفر)
    df['Signal'] = 0
    for i in range(1, len(df)):
        if (df['EMA_20'].iloc[i] > df['EMA_50'].iloc[i] and df['RSI'].iloc[i] < 68 and df['MACD'].iloc[i] > df['MACD_Signal'].iloc[i]) and \
           (df['EMA_20'].iloc[i-1] <= df['EMA_50'].iloc[i-1] or df['RSI'].iloc[i-1] < 38):
            df.loc[df.index[i], 'Signal'] = 1
        elif (df['EMA_20'].iloc[i] < df['EMA_50'].iloc[i] and df['RSI'].iloc[i] > 32 and df['MACD'].iloc[i] < df['MACD_Signal'].iloc[i]) and \
             (df['EMA_20'].iloc[i-1] >= df['EMA_50'].iloc[i-1] or df['RSI'].iloc[i-1] > 68):
            df.loc[df.index[i], 'Signal'] = -1

    last_row = df.iloc[-1]
    current_price = float(last_row['Close'])
    current_rsi = float(last_row['RSI'])
    
    # تحديد دقة الفواصل العشرية حسب سعر الأصل
    precision = 8 if current_price < 0.01 else (4 if current_price < 1 else 2)
    min_move = 10 ** (-precision)
    price_fmt = f".{precision}f"

    # تقييم الاتجاه العام
    bullish_points = 0
    if current_price > last_row['EMA_20']: bullish_points += 1
    if last_row['EMA_20'] > last_row['EMA_50']: bullish_points += 1
    if last_row['MACD'] > last_row['MACD_Signal']: bullish_points += 1
    if 40 < current_rsi < 70: bullish_points += 1

    if bullish_points >= 3:
        st.markdown(f"<div class='signal-buy'>شراء (اتجاه صاعد) {bullish_points*25}% | السعر المباشر: {current_price:{price_fmt}}</div>", unsafe_allow_html=True)
        stop_loss = current_price * 0.98
        tp1 = current_price * 1.02
        tp2 = current_price * 1.04
    else:
        st.markdown(f"<div class='signal-sell'>بيع / انتظار (اتجاه هابط) {(4-bullish_points)*25}% | السعر المباشر: {current_price:{price_fmt}}</div>", unsafe_allow_html=True)
        stop_loss = current_price * 1.02
        tp1 = current_price * 0.98
        tp2 = current_price * 0.96

    # تجهيز بيانات الشموع لمحرك TradingView التفاعلي
    candles_data = []
    markers_data = []

    for idx, row in df.iterrows():
        ts = int(idx.timestamp())
        sig = row['Signal']
        
        # تحديد لون الشمعة: أخضر للصعود، أحمر للهبوط، وأصفر لنقاط الدخول والخروج
        if sig != 0:
            c_color = "#ffd600"
            b_color = "#ffd600"
            w_color = "#ffd600"
        elif row['Close'] >= row['Open']:
            c_color = "#00c853"
            b_color = "#00c853"
            w_color = "#00c853"
        else:
            c_color = "#ff1744"
            b_color = "#ff1744"
            w_color = "#ff1744"

        candles_data.append({
            "time": ts,
            "open": float(row['Open']),
            "high": float(row['High']),
            "low": float(row['Low']),
            "close": float(row['Close']),
            "color": c_color,
            "borderColor": b_color,
            "wickColor": w_color
        })

        # إضافة علامات نصية صفراء للدخول والخروج
        if sig == 1:
            markers_data.append({
                "time": ts,
                "position": "belowBar",
                "color": "#ffd600",
                "shape": "arrowUp",
                "text": "دخول"
            })
        elif sig == -1:
            markers_data.append({
                "time": ts,
                "position": "aboveBar",
                "color": "#ffd600",
                "shape": "arrowDown",
                "text": "خروج"
            })

    # إعدادات الرسم البياني التفاعلي (يدعم الإصبعين وتحريك المحاور)
    chartOptions = {
        "height": 500,
        "layout": {
            "background": {"type": "solid", "color": "#0e1117"},
            "textColor": "#d1d4dc"
        },
        "grid": {
            "vertLines": {"color": "#1f242d"},
            "horzLines": {"color": "#1f242d"}
        },
        "crosshair": {
            "mode": 0  # مؤشر حر يتبع لمس الإصبع ويعرض السعر والوقت بدقة
        },
        "rightPriceScale": {
            "visible": True,
            "borderColor": "#2B2B43",
            "scaleMargins": {"top": 0.1, "bottom": 0.1}
        },
        "timeScale": {
            "visible": True,
            "borderColor": "#2B2B43",
            "timeVisible": True,
            "secondsVisible": False
        },
        "handleScroll": {
            "mouseWheel": True,
            "pressedMouseMove": True,
            "horzTouchDrag": True,
            "vertTouchDrag": True
        },
        "handleScale": {
            "axisPressedMouseMove": True,
            "mouseWheel": True,
            "pinch": True  # تفعيل التكبير والتصغير بالإصبعين على الآيباد والجوال
        }
    }

    seriesCandlestickChart = [{
        "type": "Candlestick",
        "data": candles_data,
        "markers": markers_data,
        "options": {
            "priceFormat": {
                "type": "price",
                "precision": precision,
                "minMove": min_move
            }
        }
    }]

    # عرض الرسم البياني التفاعلي
    renderLightweightCharts([
        {
            "chart": chartOptions,
            "series": seriesCandlestickChart
        }
    ], key=f"tv_chart_{symbol}_{timeframe}")

