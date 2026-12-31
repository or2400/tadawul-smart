import json

def build_chart_html(candles_list, markers_list, current_price_str, precision, min_move, ws_symbol, ws_interval):
    candles_json = json.dumps(candles_list)
    markers_json = json.dumps(markers_list)
    
    lines = [
        '<!DOCTYPE html><html><head><meta charset="utf-8">',
        '<script src="https://unpkg.com"></script>',
        '<style>body{margin:0;padding:0;background:#0e1117;overflow:hidden;font-family:sans-serif;}',
        '#chart{width:100%;height:600px;position:relative;}',
        '#badge{position:absolute;top:12px;left:15px;z-index:10;background:rgba(22,27,34,0.85);color:#ffd600;padding:6px 12px;border-radius:5px;font-size:13px;border:1px solid #30363d;direction:rtl;}</style>',
        '</head><body>',
        f'<div id="chart"><div id="badge">متصل بالسوق المباشر | السعر: <span id="lp">{current_price_str}</span></div></div>',
        '<script>',
        'const el = document.getElementById("chart");',
        'const chart = LightweightCharts.createChart(el, {',
        '  width: el.clientWidth, height: 600,',
        '  layout: { background: { type: "solid", color: "#0e1117" }, textColor: "#d1d4dc" },',
        '  grid: { vertLines: { color: "#1f242d" }, horzLines: { color: "#1f242d" } },',
        '  crosshair: { mode: 0 },',
        '  rightPriceScale: { visible: true, borderColor: "#2B2B43", autoScale: true },',
        '  timeScale: { visible: true, borderColor: "#2B2B43", timeVisible: true, secondsVisible: false, rightOffset: 6 },',
        '  handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true },',
        '  handleScale: { axisPressedMouseMove: true, mouseWheel: true, pinch: true }',
        '});',
        f'const series = chart.addCandlestickSeries({{ priceFormat: {{ type: "price", precision: {precision}, minMove: {min_move} }} }});',
        f'const data = {candles_json};',
        f'const markers = {markers_json};',
        'series.setData(data);',
        'series.setMarkers(markers);',
        'if (data.length > 60) { chart.timeScale().setVisibleLogicalRange({ from: data.length - 60, to: data.length + 5 }); }',
        f'const sym = "{ws_symbol}"; const tf = "{ws_interval}";',
        'if (sym !== "") {',
        '  const ws = new WebSocket("wss://https://binance.com" + sym + "@kline_" + tf);',
        '  ws.onmessage = function(e) {',
        '    const k = JSON.parse(e.data).k;',
        '    const c = parseFloat(k.c), o = parseFloat(k.o), h = parseFloat(k.h), l = parseFloat(k.l);',
        '    const col = c >= o ? "#00c853" : "#ff1744";',
        '    series.update({ time: Math.floor(k.t / 1000), open: o, high: h, low: l, close: c, color: col, borderColor: col, wickColor: col });',
        f'    document.getElementById("lp").innerText = c.toFixed({precision});',
        '  };',
        '}',
        'window.addEventListener("resize", () => { chart.applyOptions({ width: el.clientWidth }); });',
        '</script></body></html>'
    ]
    return "\n".join(lines)
import streamlit as st
import yfinance as yf
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
import streamlit.components.v1 as components
from chart_view import build_chart_html

st.set_page_config(page_title="المساعد الذكي للتداول والتحليل الفني", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #ffffff; direction: rtl; text-align: right; }
    .signal-buy { background-color: #1b4332; color: #40c057; padding: 12px; border-radius: 6px; text-align: center; font-weight: bold; font-size: 18px; margin-bottom: 10px; }
    .signal-sell { background-color: #4a151b; color: #fa5252; padding: 12px; border-radius: 6px; text-align: center; font-weight: bold; font-size: 18px; margin-bottom: 10px; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: right;'>المساعد الذكي للتداول والتحليل الفني (مباشر)</h2>", unsafe_allow_html=True)

MARKETS = {
    "الكل": {
        "PEPE - عملة بيبي": ("PEPE24478-USD", "PEPEUSDT"),
        "Bitcoin - بيتكوين": ("BTC-USD", "BTCUSDT"),
        "Ethereum - إيثيريوم": ("ETH-USD", "ETHUSDT"),
        "Gold - الذهب": ("GC=F", "PAXGUSDT"),
        "Silver - الفضة": ("SI=F", None),
        "Crude Oil - النفط الخام": ("CL=F", None),
        "EUR/USD - يورو / دولار": ("EURUSD=X", "EURUSDT"),
        "USD/SAR - دولار / ريال": ("SAR=X", None),
        "TASI - مؤشر تاسي السعودي": ("^TASI.SR", None),
        "S&P 500 - مؤشر إس آند بي": ("^GSPC", None),
        "NASDAQ - مؤشر ناسداك": ("^IXIC", None),
        "أرامكو السعودية (2222)": ("2222.SR", None),
        "مصرف الراجحي (1120)": ("1120.SR", None),
        "Apple - آبل": ("AAPL", None),
        "NVIDIA - إنفيديا": ("NVDA", None),
        "SPY - صندوق S&P 500": ("SPY", None),
        "QQQ - صندوق ناسداك": ("QQQ", None)
    },
    "العملات المشفرة": {
        "PEPE - عملة بيبي": ("PEPE24478-USD", "PEPEUSDT"),
        "Bitcoin - بيتكوين": ("BTC-USD", "BTCUSDT"),
        "Ethereum - إيثيريوم": ("ETH-USD", "ETHUSDT"),
        "Solana - سولانا": ("SOL-USD", "SOLUSDT"),
        "XRP - ريبل": ("XRP-USD", "XRPUSDT"),
        "Dogecoin - دوجكوين": ("DOGE-USD", "DOGEUSDT")
    },
    "الأسهم": {
        "أرامكو السعودية (2222)": ("2222.SR", None),
        "مصرف الراجحي (1120)": ("1120.SR", None),
        "STC - الاتصالات السعودية": ("7010.SR", None),
        "Apple - آبل": ("AAPL", None),
        "NVIDIA - إنفيديا": ("NVDA", None),
        "Tesla - تسلا": ("TSLA", None),
        "Microsoft - مايكروسوفت": ("MSFT", None)
    },
    "السلع": {
        "Gold - الذهب": ("GC=F", "PAXGUSDT"),
        "Silver - الفضة": ("SI=F", None),
        "Crude Oil - النفط الخام": ("CL=F", None),
        "Natural Gas - الغاز الطبيعي": ("NG=F", None),
        "Copper - النحاس": ("HG=F", None)
    },
    "الفوركس": {
        "EUR/USD - يورو / دولار": ("EURUSD=X", "EURUSDT"),
        "GBP/USD - باوند / دولار": ("GBPUSD=X", None),
        "USD/JPY - دولار / ين": ("USDJPY=X", None),
        "USD/SAR - دولار / ريال": ("SAR=X", None)
    },
    "المؤشرات": {
        "TASI - مؤشر تاسي السعودي": ("^TASI.SR", None),
        "S&P 500 - مؤشر إس آند بي": ("^GSPC", None),
        "NASDAQ - مؤشر ناسداك": ("^IXIC", None),
        "Dow Jones - داو جونز": ("^DJI", None)
    },
    "صندوق الاستثمار المتداول": {
        "SPY - صندوق SPDR S&P 500": ("SPY", None),
        "QQQ - صندوق Invesco QQQ": ("QQQ", None),
        "GLD - صندوق الذهب": ("GLD", None),
        "IWM - صندوق راسل 2000": ("IWM", None)
    }
}

col1, col2, col3, col4, col5 = st.columns([1.5, 2, 1.5, 1, 1])

with col1:
    selected_category = st.selectbox("اكتشف الأسواق", list(MARKETS.keys()))

with col2:
    assets_dict = MARKETS[selected_category]
    selected_asset_name = st.selectbox("اختر الأصل", list(assets_dict.keys()))
    symbol, binance_sym = assets_dict[selected_asset_name]

with col3:
    custom_symbol = st.text_input("أو ابحث برمز مخصص", placeholder="مثال: BTC-USD أو 2222.SR")
    if custom_symbol.strip():
        clean_sym = custom_symbol.strip().upper().replace("/", "-")
        if clean_sym == "PEPE-USD":
            clean_sym = "PEPE24478-USD"
            binance_sym = "PEPEUSDT"
        else:
            binance_sym = None
        symbol = clean_sym

with col4:
    timeframe = st.selectbox("الإطار الزمني", ["1m", "5m", "15m", "1h", "1d"], index=2)

with col5:
    period = st.selectbox("المدة", ["1d", "5d", "1mo", "3mo", "1y"], index=1)

def get_data(ticker, p, tf):
    df = yf.download(ticker, period=p, interval=tf, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

df = get_data(symbol, period, timeframe)

if not df.empty and len(df) > 25:
    df['RSI'] = RSIIndicator(close=df['Close'], window=14).rsi()
    macd = MACD(close=df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    df['EMA_20'] = EMAIndicator(close=df['Close'], window=20).ema_indicator()
    df['EMA_50'] = EMAIndicator(close=df['Close'], window=50).ema_indicator()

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
    
    precision = 8 if current_price < 0.01 else (4 if current_price < 1 else 2)
    min_move = 10 ** (-precision)
    price_fmt = f".{precision}f"

    bullish_points = 0
    if current_price > last_row['EMA_20']: bullish_points += 1
    if last_row['EMA_20'] > last_row['EMA_50']: bullish_points += 1
    if last_row['MACD'] > last_row['MACD_Signal']: bullish_points += 1
    if 40 < current_rsi < 70: bullish_points += 1

    if bullish_points >= 3:
        st.markdown(f"<div class='signal-buy'>شراء (اتجاه صاعد) {bullish_points*25}% | السعر الافتتاحي للجلسة: {current_price:{price_fmt}}</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='signal-sell'>بيع / انتظار (اتجاه هابط) {(4-bullish_points)*25}% | السعر الافتتاحي للجلسة: {current_price:{price_fmt}}</div>", unsafe_allow_html=True)

    candles_list = []
    markers_list = []

    for idx, row in df.iterrows():
        ts = int(idx.timestamp())
        sig = row['Signal']
        
        if sig != 0:
            c_color = "#ffd600"
        elif row['Close'] >= row['Open']:
            c_color = "#00c853"
        else:
            c_color = "#ff1744"

        candles_list.append({
            "time": ts,
            "open": float(row['Open']),
            "high": float(row['High']),
            "low": float(row['Low']),
            "close": float(row['Close']),
            "color": c_color,
            "borderColor": c_color,
            "wickColor": c_color
        })

        if sig == 1:
            markers_list.append({
                "time": ts,
                "position": "belowBar",
                "color": "#ffd600",
                "shape": "arrowUp",
                "text": "دخول"
            })
        elif sig == -1:
            markers_list.append({
                "time": ts,
                "position": "aboveBar",
                "color": "#ffd600",
                "shape": "arrowDown",
                "text": "خروج"
            })

    ws_symbol = binance_sym.lower() if binance_sym else ""
    ws_interval = timeframe if timeframe in ["1m", "5m", "15m", "1h", "1d"] else "15m"
    
    chart_html = build_chart_html(
        candles_list,
        markers_list,
        f"{current_price:{price_fmt}}",
        precision,
        min_move,
        ws_symbol,
        ws_interval
    )

    components.html(chart_html, height=610)
else:
    st.warning("لم تتوفر بيانات كافية لهذا الإطار الزمني. جرّب تغيير الإطار الزمني أو المدة.")
