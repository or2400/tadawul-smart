import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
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
if 'latest_plan' not in st.session_state:
    st.session_state.latest_plan = "لا توجد صفقة مفتوحة حالياً"

CATEGORIZED_MARKETS = {
    "الأسهم": {
        "2222.SR": "[السعودية] 2222 - أرامكو السعودية",
        "1120.SR": "[السعودية] 1120 - مصرف الراجحي",
        "1180.SR": "[السعودية] 1180 - البنك الأهلي السعودي",
        "2010.SR": "[السعودية] 2010 - سابك",
        "1150.SR": "[السعودية] 1150 - مصرف الإنماء",
        "1140.SR": "[السعودية] 1140 - بنك البلاد",
        "1010.SR": "[السعودية] 1010 - بنك الرياض",
        "7010.SR": "[السعودية] 7010 - إس تي سي",
        "7020.SR": "[السعودية] 7020 - موبايلي",
        "2082.SR": "[السعودية] 2082 - أكوا باور",
        "5110.SR": "[السعودية] 5110 - كهرباء السعودية",
        "1211.SR": "[السعودية] 1211 - معادن",
        "4013.SR": "[السعودية] 4013 - سليمان الحبيب",
        "4190.SR": "[السعودية] 4190 - جرير",
        "4164.SR": "[السعودية] 4164 - النهدي",
        "4200.SR": "[السعودية] 4200 - الدريس",
        "2280.SR": "[السعودية] 2280 - المراعي",
        "4300.SR": "[السعودية] 4300 - دار الأركان",
        "8010.SR": "[السعودية] 8010 - التعاونية",
        "8210.SR": "[السعودية] 8210 - بوبا العربية",
        "7203.SR": "[السعودية] 7203 - علم",
        "7202.SR": "[السعودية] 7202 - سلوشنز",
        "AAPL": "[أمريكا] AAPL - أبل",
        "NVDA": "[أمريكا] NVDA - إنفيديا",
        "TSLA": "[أمريكا] TSLA - تسلا",
        "MSFT": "[أمريكا] MSFT - مايكروسوفت",
        "AMZN": "[أمريكا] AMZN - أمازون",
        "META": "[أمريكا] META - ميتا",
        "GOOGL": "[أمريكا] GOOGL - جوجل",
        "AMD": "[أمريكا] AMD - إي إم دي"
    },
    "المؤشرات": {
        "^TASI.SR": "[السعودية] TASI - المؤشر العام السعودي",
        "^GSPC": "[أمريكا] S&P 500 - ستاندرد آند بورز",
        "^IXIC": "[أمريكا] NASDAQ - ناسداك المركب",
        "^DJI": "[أمريكا] DOW JONES - داو جونز",
        "^FTSE": "[بريطانيا] FTSE 100 - المؤشر البريطاني",
        "^GDAXI": "[ألمانيا] DAX - المؤشر الألماني"
    },
    "السلع": {
        "GC=F": "[عالمي] GOLD - الذهب (أونصة)",
        "SI=F": "[عالمي] SILVER - الفضة",
        "CL=F": "[أمريكا] WTI - النفط الخام الأمريكي",
        "BZ=F": "[بريطانيا] BRENT - نفط برنت",
        "NG=F": "[عالمي] NATURAL GAS - الغاز الطبيعي",
        "HG=F": "[عالمي] COPPER - النحاس"
    },
    "الفوركس": {
        "EURUSD=X": "[أوروبا/أمريكا] EUR/USD - يورو / دولار",
        "GBPUSD=X": "[بريطانيا/أمريكا] GBP/USD - باوند / دولار",
        "USDJPY=X": "[أمريكا/اليابان] USD/JPY - دولار / ين",
        "USDCHF=X": "[أمريكا/سويسرا] USD/CHF - دولار / فرنك",
        "AUDUSD=X": "[أستراليا/أمريكا] AUD/USD - أسترالي / دولار",
        "USDCAD=X": "[أمريكا/كندا] USD/CAD - دولار / كندي",
        "SAR=X": "[أمريكا/السعودية] USD/SAR - دولار / ريال"
    },
    "العملات المشفرة": {
        "BTC-USD": "[رقمية] BTC - بيتكوين",
        "ETH-USD": "[رقمية] ETH - إيثيريوم",
        "SOL-USD": "[رقمية] SOL - سولانا",
        "XRP-USD": "[رقمية] XRP - ريبل",
        "BNB-USD": "[رقمية] BNB - بينانس كوين",
        "ADA-USD": "[رقمية] ADA - كاردانو",
        "AVAX-USD": "[رقمية] AVAX - أفالانش",
        "LINK-USD": "[رقمية] LINK - تشين لينك",
        "PEPE24478-USD": "[ميم] PEPE - عملة بيبي",
        "SHIB-USD": "[ميم] SHIB - شيبا إينو",
        "DOGE-USD": "[ميم] DOGE - دوجكوين",
        "FLOKI-USD": "[ميم] FLOKI - فلوكي",
        "BONK-USD": "[ميم] BONK - بونك",
        "WIF-USD": "[ميم] WIF - دوج ويف هات",
        "BOME-USD": "[ميم] BOME - بوك أوف ميم"
    },
    "صناديق الاستثمار المتداولة": {
        "9405.SR": "[السعودية] 9405 - صندوق البلاد للذهب",
        "9403.SR": "[السعودية] 9403 - صندوق الإنماء للذهب",
        "4330.SR": "[السعودية] 4330 - الرياض ريت",
        "SPY": "[أمريكا] SPY - صندوق S&P 500",
        "QQQ": "[أمريكا] QQQ - صندوق ناسداك 100",
        "GLD": "[عالمي] GLD - صندوق الذهب العالمي",
        "IBIT": "[أمريكا] IBIT - صندوق بلاك روك بيتكوين"
    }
}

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
    #MainMenu, header, footer, div[class*="viewerBadge"], div[data-testid="stStatusWidget"] {{ visibility: hidden !important; display: none !important; }}
    .block-container {{ padding: 0rem 0.6rem !important; max-width: 100% !important; }}
    .custom-header {{ height: 72px; display: flex; justify-content: space-between; align-items: center; background-color: #0e1117; border-bottom: 1px solid #262730; padding: 0 12px; margin-bottom: 6px; direction: rtl; }}
    .header-title {{ font-size: 19px; font-weight: 700; color: #ffffff; margin: 0; }}
    .market-status {{ font-size: 14px; font-weight: 700; color: {market_color}; background: rgba(255,255,255,0.04); padding: 3px 12px; border-radius: 4px; border: 1px solid {market_color}; white-space: nowrap; }}
    div[data-baseweb="select"] > div {{ min-height: 28px !important; height: 28px !important; font-size: 13px !important; padding-top: 0px !important; padding-bottom: 0px !important; direction: rtl; }}
    div[data-testid="InputInstructions"] {{ display: none !important; }}
    .stButton button {{ height: 28px !important; min-height: 28px !important; padding: 0px 10px !important; font-size: 13px !important; line-height: 1 !important; border-radius: 4px !important; white-space: nowrap !important; }}
    @media (min-width: 769px) {{ div[data-testid="stHorizontalBlock"]:first-of-type {{ direction: rtl !important; }} }}
    @media (max-width: 768px) {{
        .header-title {{ font-size: 15px; }}
        div[data-testid="stHorizontalBlock"]:first-of-type {{ display: flex !important; flex-wrap: wrap !important; direction: rtl !important; gap: 6px !important; }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(1) {{ width: 35% !important; flex: 0 0 35% !important; }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(2) {{ width: 40% !important; flex: 0 0 40% !important; }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(3) {{ width: 21% !important; flex: 0 0 21% !important; }}
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(4),
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(5),
        div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="column"]:nth-child(6) {{ width: 31.5% !important; flex: 0 0 31.5% !important; }}
    }}
    .metrics-bar {{ display: flex; justify-content: space-between; background: #1e222d; padding: 6px 10px; border-radius: 4px; font-size: 12px; margin-top: 4px; color: #d1d4dc; direction: rtl; }}
    .yellow-signal-banner {{
        background: rgba(250, 204, 21, 0.16);
        border: 1px solid #facc15;
        color: #facc15;
        padding: 4px 10px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: bold;
        text-align: center;
        margin-bottom: 4px;
        direction: rtl;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)
st.markdown(f'<div class="custom-header"><div class="header-title">المساعد الذكي للتداول والتحليل الفني</div><div class="market-status">{market_text}</div></div>', unsafe_allow_html=True)

col_cat, col_search, col_btn_search, col_copy, col_refresh, col_sound = st.columns([1.5, 2.3, 0.8, 1.5, 0.9, 1.5])

with col_cat:
    category_choice = st.selectbox("الفئة", options=["الكل"] + list(CATEGORIZED_MARKETS.keys()), index=0, label_visibility="collapsed", key="cat_select")

active_dict = MARKET_SYMBOLS if category_choice == "الكل" else CATEGORIZED_MARKETS[category_choice]
symbol_options = [""] + list(active_dict.values())
reverse_map = {v: k for k, v in active_dict.items()}

with col_search:
    selected_label = st.selectbox("رمز التداول", options=symbol_options, index=0, placeholder=f"اختر من {category_choice}...", label_visibility="collapsed", key="search_select")

with col_btn_search:
    if st.button("Search", use_container_width=True):
        if selected_label and selected_label in reverse_map:
            symbol = reverse_map[selected_label]
            if symbol not in st.session_state.tickers:
                st.session_state.tickers.append(symbol)
                st.rerun()

with col_copy:
    if st.button("نسخ خطة الصفقة", use_container_width=True):
        st.toast("تم نسخ خطة الصفقة في الحافظة")
        components.html(f"<script>navigator.clipboard.writeText({repr(st.session_state.latest_plan)});</script>", height=0)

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
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df['RSI'] = 100 - (100 / (1 + (gain / loss)))
        tr = pd.concat([df['High'] - df['Low'], np.abs(df['High'] - df['Close'].shift()), np.abs(df['Low'] - df['Close'].shift())], axis=1).max(axis=1)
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

def render_candle_chart(df, ticker_id, decimals=2, is_expanded=False):
    chart_height = 460 if is_expanded else 340
    data_list = []
    for idx, row in df.iterrows():
        sig = 0
        if idx > 0:
            prev_e9, prev_e21 = df['EMA9'].iloc[idx - 1], df['EMA21'].iloc[idx - 1]
            curr_e9, curr_e21 = row['EMA9'], row['EMA21']
            if prev_e9 <= prev_e21 and curr_e9 > curr_e21:
                sig = 1   # إشارة دخول
            elif prev_e9 >= prev_e21 and curr_e9 < curr_e21:
                sig = -1  # إشارة خروج

        data_list.append({
            "d": row['Date'].strftime('%m-%d'),
            "o": float(row['Open']),
            "h": float(row['High']),
            "l": float(row['Low']),
            "c": float(row['Close']),
            "e9": float(row['EMA9']) if not pd.isna(row['EMA9']) else float(row['Close']),
            "e21": float(row['EMA21']) if not pd.isna(row['EMA21']) else float(row['Close']),
            "sig": sig
        })

    chart_html = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0; padding:0; background:#131722; overflow:hidden; touch-action:none;">
    <canvas id="cv_{ticker_id}" style="width:100%; height:{chart_height}px; display:block;"></canvas>
    <script>
        const data = {json.dumps(data_list)};
        const dec = {decimals};
        const canvas = document.getElementById('cv_{ticker_id}');
        const ctx = canvas.getContext('2d');
        let visibleCount = Math.min(45, data.length);
        let offset = 0;

        function resize() {{
            const dpr = window.devicePixelRatio || 1;
            const rect = canvas.getBoundingClientRect();
            canvas.width = rect.width * dpr;
            canvas.height = rect.height * dpr;
            ctx.scale(dpr, dpr);
            draw();
        }}

        function draw() {{
            const w = canvas.getBoundingClientRect().width;
            const h = canvas.getBoundingClientRect().height;
            ctx.clearRect(0, 0, w, h);
            if (!data.length) return;

            const padR = 68, padB = 22, padT = 24, padL = 8;
            const plotW = w - padR - padL;
            const plotH = h - padT - padB;

            const endIdx = Math.max(visibleCount, data.length - offset);
            const startIdx = Math.max(0, endIdx - visibleCount);
            const slice = data.slice(startIdx, endIdx);
            if (!slice.length) return;

            let minP = Infinity, maxP = -Infinity;
            slice.forEach(pt => {{
                minP = Math.min(minP, pt.l, pt.e9, pt.e21);
                maxP = Math.max(maxP, pt.h, pt.e9, pt.e21);
            }});
            const range = (maxP - minP) || (maxP * 0.01) || 1;
            minP -= range * 0.08;
            maxP += range * 0.08;
            const totalR = maxP - minP;
            const getY = p => padT + plotH - ((p - minP) / totalR) * plotH;

            ctx.strokeStyle = 'rgba(42, 46, 57, 0.6)';
            ctx.fillStyle = '#94a3b8';
            ctx.font = '11px sans-serif';
            ctx.lineWidth = 1;
            for (let i = 0; i <= 4; i++) {{
                const y = padT + (plotH / 4) * i;
                const priceVal = maxP - (totalR / 4) * i;
                ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(w - padR, y); ctx.stroke();
                ctx.fillText(priceVal.toFixed(dec), w - padR + 5, y + 4);
            }}

            const step = plotW / slice.length;
            const candleW = Math.max(2, step * 0.65);

            slice.forEach((pt, idx) => {{
                const x = padL + idx * step + step / 2;
                const isUp = pt.c >= pt.o;
                ctx.strokeStyle = isUp ? '#00e676' : '#ff5252';
                ctx.fillStyle = isUp ? '#00e676' : '#ff5252';

                ctx.beginPath();
                ctx.moveTo(x, getY(pt.h));
                ctx.lineTo(x, getY(pt.l));
                ctx.stroke();

                const topY = getY(Math.max(pt.o, pt.c));
                const botY = getY(Math.min(pt.o, pt.c));
                ctx.fillRect(x - candleW / 2, topY, candleW, Math.max(1.5, botY - topY));

                // رسم السهم الأصفر الذهبي عند الدخول أو الخروج
                if (pt.sig === 1) {{
                    const yLow = getY(pt.l) + 14;
                    ctx.fillStyle = '#facc15';
                    ctx.beginPath();
                    ctx.moveTo(x, yLow - 8);
                    ctx.lineTo(x - 6, yLow + 2);
                    ctx.lineTo(x + 6, yLow + 2);
                    ctx.closePath();
                    ctx.fill();
                    ctx.font = 'bold 10px sans-serif';
                    ctx.fillText('دخول', x - 11, yLow + 13);
                }} else if (pt.sig === -1) {{
                    const yHigh = getY(pt.h) - 14;
                    ctx.fillStyle = '#facc15';
                    ctx.beginPath();
                    ctx.moveTo(x, yHigh + 8);
                    ctx.lineTo(x - 6, yHigh - 2);
                    ctx.lineTo(x + 6, yHigh - 2);
                    ctx.closePath();
                    ctx.fill();
                    ctx.font = 'bold 10px sans-serif';
                    ctx.fillText('خروج', x - 11, yHigh - 6);
                }}

                if (idx % Math.ceil(slice.length / 5) === 0) {{
                    ctx.fillStyle = '#64748b';
                    ctx.font = '11px sans-serif';
                    ctx.fillText(pt.d, x - 14, h - 6);
                }}
            }});

            function drawLine(key, color) {{
                ctx.strokeStyle = color;
                ctx.lineWidth = 1.8;
                ctx.beginPath();
                slice.forEach((pt, idx) => {{
                    const x = padL + idx * step + step / 2;
                    const y = getY(pt[key]);
                    if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
                }});
                ctx.stroke();
            }}
            drawLine('e9', '#38bdf8');
            drawLine('e21', '#fb923c');
        }}

        let lastDist = 0, lastX = 0, isDragging = false;
        canvas.addEventListener('touchstart', e => {{
            if (e.touches.length === 2) {{
                lastDist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
            }} else if (e.touches.length === 1) {{
                isDragging = true;
                lastX = e.touches[0].clientX;
            }}
        }});
        canvas.addEventListener('touchmove', e => {{
            e.preventDefault();
            if (e.touches.length === 2) {{
                const dist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
                if (lastDist > 0) {{
                    const delta = (lastDist - dist) * 0.15;
                    visibleCount = Math.max(10, Math.min(data.length, Math.round(visibleCount + delta)));
                    draw();
                }}
                lastDist = dist;
            }} else if (e.touches.length === 1 && isDragging) {{
                const dx = e.touches[0].clientX - lastX;
                if (Math.abs(dx) > 6) {{
                    offset = Math.max(0, Math.min(data.length - visibleCount, offset + (dx > 0 ? 1 : -1)));
                    lastX = e.touches[0].clientX;
                    draw();
                }}
            }}
        }}, {{ passive: false }});
        canvas.addEventListener('touchend', () => {{ isDragging = false; lastDist = 0; }});
        canvas.addEventListener('wheel', e => {{
            e.preventDefault();
            visibleCount = Math.max(10, Math.min(data.length, visibleCount + (e.deltaY > 0 ? 3 : -3)));
            draw();
        }}, {{ passive: false }});

        window.addEventListener('resize', resize);
        resize();
    </script>
    </body>
    </html>
    """
    components.html(chart_html, height=chart_height + 4)
if not st.session_state.tickers:
    st.markdown("<div style='text-align:center; color:#64748b; padding: 60px 20px; font-size:14px; direction:rtl;'>اختر الفئة والأصل من القائمة أعلاه ثم اضغط Search لبدء المراقبة والتحليل اللحظي</div>", unsafe_allow_html=True)
else:
    is_exp = bool(st.session_state.expanded_ticker)
    active_list = [st.session_state.expanded_ticker] if is_exp else st.session_state.tickers
    all_stocks_data = fetch_all_parallel(active_list)
    alert_triggered = False

    for i in range(0, len(active_list), 2):
        cols = st.columns(1 if is_exp else 2)
        for j in range(len(cols)):
            if i + j < len(active_list):
                ticker = active_list[i + j]
                display_name = MARKET_SYMBOLS.get(ticker, ticker)
                with cols[j]:
                    df = all_stocks_data.get(ticker)
                    if df is not None and not df.empty:
                        raw_close = float(df['Close'].iloc[-1])
                        dec = get_price_decimals(raw_close)
                        last_close = round(raw_close, dec)
                        last_high = round(float(df['High'].iloc[-1]), dec)
                        last_low = round(float(df['Low'].iloc[-1]), dec)
                        last_rsi = round(float(df['RSI'].iloc[-1]), 1) if not pd.isna(df['RSI'].iloc[-1]) else 50.0
                        last_atr = float(df['ATR'].iloc[-1]) if not pd.isna(df['ATR'].iloc[-1]) else (raw_close * 0.02)

                        signal_msg = ""
                        if len(df) >= 2:
                            prev_e9, prev_e21 = df['EMA9'].iloc[-2], df['EMA21'].iloc[-2]
                            curr_e9, curr_e21 = df['EMA9'].iloc[-1], df['EMA21'].iloc[-1]
                            if prev_e9 <= prev_e21 and curr_e9 > curr_e21:
                                alert_triggered = True
                                signal_msg = "تنبيه إشارة دخول صفقة جديدة (تقاطع EMA 9 صعوداً فوق EMA 21)"
                            elif prev_e9 >= prev_e21 and curr_e9 < curr_e21:
                                alert_triggered = True
                                signal_msg = "تنبيه إشارة خروج صفقة (كسر EMA 9 هبوطاً تحت EMA 21)"

                        candle_range = max(last_high - last_low, 10 ** (-dec))
                        buy_pressure = int(round(((last_close - last_low) / candle_range) * 100))
                        sell_pressure = 100 - buy_pressure
                        stop_loss = round(max(raw_close - (last_atr * 1.5), 10 ** (-dec)), dec)
                        risk_unit = max(raw_close - stop_loss, raw_close * 0.01)
                        target_1 = round(raw_close + (risk_unit * 1.5), dec)
                        target_2 = round(raw_close + (risk_unit * 2.5), dec)

                        c_close, c_exp, c_title = st.columns([0.6, 0.6, 8.8])
                        with c_close:
                            if st.button("✕", key=f"cls_{ticker}"):
                                st.session_state.tickers.remove(ticker)
                                if st.session_state.expanded_ticker == ticker:
                                    st.session_state.expanded_ticker = None
                                st.rerun()
                        with c_exp:
                            if st.button("⛶", key=f"exp_{ticker}"):
                                st.session_state.expanded_ticker = None if st.session_state.expanded_ticker == ticker else ticker
                                st.rerun()
                        with c_title:
                            st.markdown(f"<div style='font-size:14px; font-weight:bold; color:#fff; padding-top:4px; text-align:right; direction:rtl;'>{display_name} — السعر: {last_close:.{dec}f}</div>", unsafe_allow_html=True)

                        if signal_msg:
                            st.markdown(f"<div class='yellow-signal-banner'>{signal_msg}</div>", unsafe_allow_html=True)

                        st.markdown(f'<div style="display:flex; width:100%; height:18px; border-radius:3px; overflow:hidden; font-size:11px; font-weight:bold; margin:4px 0;"><div style="width:{buy_pressure}%; background:#00e676; color:#000; text-align:center; line-height:18px;">شراء {buy_pressure}%</div><div style="width:{sell_pressure}%; background:#ff5252; color:#fff; text-align:center; line-height:18px;">بيع {sell_pressure}%</div></div>', unsafe_allow_html=True)
                        clean_id = ticker.replace(".", "_").replace("=", "_").replace("-", "_").replace("^", "")
                        render_candle_chart(df, clean_id, dec, is_exp)
                        st.markdown(f'<div class="metrics-bar"><span>الهدف 1: <b style="color:#00e676;">{target_1:.{dec}f}</b></span><span>الهدف 2: <b style="color:#00e676;">{target_2:.{dec}f}</b></span><span>وقف الخسارة: <b style="color:#ff5252;">{stop_loss:.{dec}f}</b></span><span>RSI: <b style="color:#38bdf8;">{last_rsi}</b></span></div>', unsafe_allow_html=True)

                        st.markdown("<div style='font-size:12px; font-weight:bold; color:#eab308; margin-top:6px; direction:rtl;'>حاسبة حماية رأس المال (مخاطرة 2% كحد أقصى)</div>", unsafe_allow_html=True)
                        calc_c1, calc_c2, calc_c3 = st.columns([1.2, 1.2, 1.6])
                        step_val = float(10 ** (-dec)) if dec > 2 else 0.1
                        with calc_c1:
                            calc_price = st.number_input("سعر الوحدة", value=float(last_close), min_value=step_val, step=step_val, format=f"%.{dec}f", key=f"p_{ticker}")
                        with calc_c2:
                            calc_capital = st.number_input("المبلغ", value=10000.0, min_value=100.0, step=500.0, key=f"cap_{ticker}")
                        with calc_c3:
                            max_risk_amount = calc_capital * 0.02
                            risk_per_share = max(calc_price - stop_loss, calc_price * 0.02)
                            final_shares = min(int(max_risk_amount // risk_per_share), int(calc_capital // calc_price))
                            total_cost = round(final_shares * calc_price, 2)
                            st.markdown(f'<div style="background:#181c27; border:1px solid #2a2e39; border-radius:4px; padding:6px 10px; margin-top:22px; font-size:12px; color:#e2e8f0; direction:rtl;">الكمية الآمنة: <b style="color:#00e676; font-size:14px;">{final_shares:,}</b> وحدة<br><span style="color:#94a3b8; font-size:11px;">التكلفة: {total_cost} | المخاطرة: {round(max_risk_amount, 1)}</span></div>', unsafe_allow_html=True)

                        st.session_state.latest_plan = f"الأصل: {display_name} | الدخول: {calc_price:.{dec}f} | الكمية الآمنة (2%): {final_shares:,} | الهدف 1: {target_1:.{dec}f} | الهدف 2: {target_2:.{dec}f} | الوقف: {stop_loss:.{dec}f}"
                    else:
                        st.error(f"تعذر جلب بيانات الرمز: {display_name}")
                        if st.button("✕", key=f"err_{ticker}"):
                            st.session_state.tickers.remove(ticker)
                            st.rerun()

    if alert_triggered and st.session_state.sound_alert:
        components.html("<script>const ctx = new (window.AudioContext || window.webkitAudioContext)(); const osc = ctx.createOscillator(); osc.type = 'sine'; osc.frequency.setValueAtTime(880, ctx.currentTime); osc.connect(ctx.destination); osc.start(); osc.stop(ctx.currentTime + 0.25);</script>", height=0)
