import json

def build_chart_html(candles_list, markers_list, current_price_str, precision, min_move, ws_symbol, ws_interval):
    candles_json = json.dumps(candles_list)
    markers_json = json.dumps(markers_list)
    
    lib_src = "https://" + "https://unpkg.com"
    ws_url = "wss://" + "https://binance.com"
    
    lines = [
        '<!DOCTYPE html><html><head><meta charset="utf-8">',
        f'<script src="{lib_src}"></script>',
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
        f'  const ws = new WebSocket("{ws_url}" + sym + "@kline_" + tf);',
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
