
import os, time, threading
from flask import Flask, jsonify, request, render_template_string, redirect
from dotenv import load_dotenv
from utils import safe_dataframe_from
from trading_engine import fetch_klines, submit_order, fetch_price
from strategy_balanced import next_signal
from position_manager import Position, add_position, list_positions, start as pos_start
from keepalive import start as keep_start
from metrics import M, set_reason
from bingx_info import indicators_and_balance
from config import set_keys, get_keys
import indicators_logger
load_dotenv()
SYMBOL=os.getenv("SYMBOL","DOGE/USDT")
POSITION_SIZE_PCT=float(os.getenv("POSITION_SIZE_PCT",0.60))
LEVERAGE=int(os.getenv("LEVERAGE",10))
MAX_CONCURRENT=int(os.getenv("MAX_CONCURRENT_POSITIONS","1"))
app=Flask(__name__)
def bot_loop():
    print("[BOT] loop start")
    while True:
        try:
            candles=fetch_klines(SYMBOL, limit=300, timeframe="1m")
            df=safe_dataframe_from(candles)
            if len(list_positions())>=MAX_CONCURRENT:
                set_reason("max positions reached"); time.sleep(10); continue
            sig=next_signal(df)
            if sig:
                price=fetch_price(SYMBOL)
                info=indicators_and_balance(SYMBOL)
                quote=info.get("balance_usdt") if info else None
                if quote is None: quote=float(os.getenv("QUOTE_BALANCE","1000"))
                size_quote=quote*POSITION_SIZE_PCT
                qty=max(size_quote/price*LEVERAGE,1)
                res=submit_order(SYMBOL, sig['side'], round(qty,4), tp=sig['tp'], sl=sig['sl'])
                if res.get("ok"):
                    add_position(Position(symbol=SYMBOL, side=sig['side'], qty=round(qty,4), entry=price, tp=sig['tp'], sl=sig['sl']))
                    M.total+=1; M.last_trade_time=time.time()
                else: set_reason(f"order_error {res.get('error')}")
            time.sleep(10)
        except Exception as e:
            set_reason(f"loop_err {e}"); time.sleep(3)
@app.route("/")
def home():
    api_key,_=get_keys()
    html='''<html><head><title>DOGE Bot — PRO v9</title></head><body>
      <h2>DOGE Bot — PRO v9</h2>
      <ul>
        <li>Total Trades: {{M.total}}</li>
        <li>Wins: {{M.win}} | Loses: {{M.lose}}</li>
        <li>Compound Profit (USDT): {{'%.4f'%M.compound_profit}}</li>
        <li>Open Positions: {{M.open_positions}}</li>
        <li>Last No-Trade Reason: {{M.last_no_trade_reason}}</li>
        <li>API Key Set: <b>{{ 'YES' if api_key else 'NO' }}</b></li>
      </ul>
      <p>Endpoints: <a href="/metrics">/metrics</a> | <a href="/indicators">/indicators</a> | <a href="/positions">/positions</a> | <a href="/setup">/setup</a> | <a href="/debug/indicators">/debug/indicators</a></p>
    </body></html>'''
    return render_template_string(html, M=M, api_key=bool(api_key))
@app.route("/setup", methods=["GET","POST"])
def setup():
    token=request.args.get("token","")
    if token!=os.getenv("SETUP_TOKEN",""): return ("unauthorized (invalid token)",401)
    if request.method=="POST":
        api_key=request.form.get("api_key","").strip()
        api_secret=request.form.get("api_secret","").strip()
        set_keys(api_key, api_secret); return redirect("/?saved=1")
    page='''<html><body><h3>Setup BingX Keys</h3>
      <form method="POST">
        <label>API KEY</label><br/><input name="api_key" type="password" style="width:320px" /><br/><br/>
        <label>API SECRET</label><br/><input name="api_secret" type="password" style="width:320px" /><br/><br/>
        <button type="submit">Save (in-memory)</button>
      </form>
      <p>Note: Prefer Render Env for production. Keys are kept in memory only.</p>
    </body></html>'''
    return page
@app.route("/metrics")
def metrics():
    return jsonify({"total_trades":M.total,"wins":M.win,"loses":M.lose,"compound_profit":M.compound_profit,"open_positions":M.open_positions,"last_no_trade_reason":M.last_no_trade_reason,"last_trade_time":M.last_trade_time})
@app.route("/indicators")
def indicators():
    try:
        info=indicators_and_balance(SYMBOL, timeframe="1m", limit=200); return jsonify(info)
    except Exception as e: return jsonify({"error":str(e)}),500
@app.route("/debug/indicators")
def debug_indicators():
    from indicators_logger import once
    info=once(); return jsonify(info)
@app.route("/positions")
def positions():
    ps=[p.__dict__ for p in list_positions()]; return jsonify(ps)
@app.route("/healthz")
def health():
    token=request.args.get("token"); expected=os.getenv("KEEPALIVE_TOKEN","")
    if expected and token!=expected: return ("unauthorized",401)
    return ("ok",200)
def start_background():
    threading.Thread(target=bot_loop, daemon=True).start()
    from indicators_logger import start as log_start
    keep_start(); pos_start(); log_start()
if __name__=="__main__":
    start_background(); port=int(os.getenv("PORT",8000)); app.run(host="0.0.0.0",port=port)
else:
    start_background()
