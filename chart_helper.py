import json
import streamlit.components.v1 as components

def render_tv_chart(df, latest_buy, chart_id):
    candles, markers = [], []
    for idx, row in df.iloc[-60:].iterrows():
        ts = int(idx.timestamp())
        candles.append({
            "time": ts,
            "open": round(float(row['Open']), 3),
            "high": round(float(row['High']), 3),
            "low": round(float(row['Low']), 3),
            "close": round(float(row['Close']), 3)
        })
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
