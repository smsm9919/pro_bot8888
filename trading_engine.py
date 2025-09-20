
import os, time, ccxt
from termcolor import colored
from config import get_keys
LIVE_TRADING = os.getenv("LIVE_TRADING","false").lower() == "true"
EXCHANGE_ID = os.getenv("EXCHANGE","bingx").lower()
MARKET_TYPE = os.getenv("MARKET_TYPE","swap").lower()
def log(title, value, color="white"):
    try: print(colored(f"{title:<24}: {value}", color))
    except Exception: print(f"{title}: {value}")
def _create_ex():
    api_key, api_secret = get_keys()
    params = {"apiKey": api_key or "", "secret": api_secret or "", "enableRateLimit": True}
    ex = getattr(ccxt, EXCHANGE_ID)(params)
    if hasattr(ex, "options"):
        ex.options["defaultType"] = "swap"
    try:
        ex.load_markets()
        log("[connect]", "markets loaded", "green")
    except Exception as e:
        log("[connect-err]", str(e), "red")
    return ex
def _retry(fn, *a, **k):
    delay = 0.7
    for i in range(3):
        try: return fn(*a, **k)
        except Exception as e:
            if i==2: raise
            time.sleep(delay); delay *= 1.5
def exchange(): return _create_ex()
def _symbol(): return os.getenv("SYMBOL", "DOGE/USDT")
def fetch_klines(symbol=None, limit=200, timeframe="1m"):
    ex = exchange(); sym = symbol or _symbol()
    try:
        ohlcv = _retry(ex.fetch_ohlcv, sym, timeframe=timeframe, limit=limit)
    except Exception as e:
        log("[ohlcv-err]", f"{e} | fallback to 5m", "yellow")
        ohlcv = _retry(ex.fetch_ohlcv, sym, timeframe="5m", limit=max(100, limit//5))
    return [{"time": int(ts/1000), "open": o, "high": h, "low": l, "close": c, "volume": v} for ts,o,h,l,c,v in ohlcv]
def fetch_price(symbol=None):
    ex = exchange(); sym = symbol or _symbol()
    return float(_retry(ex.fetch_ticker, sym)["last"])
def submit_order(symbol, side, qty, tp=None, sl=None):
    sym = symbol or _symbol(); ex = exchange()
    price = fetch_price(sym); cap = float(os.getenv("MAX_NOTIONAL_PER_TRADE","1500"))
    if qty * price > cap: qty = round(cap / price, 4)
    if LIVE_TRADING:
        try:
            if MARKET_TYPE == "swap":
                order = _retry(ex.create_order, sym, "market", "buy" if side=="LONG" else "sell", qty)
                log("EXEC", f"entry {side} {qty} {sym}", "cyan"); return {"ok": True, "order": order}
            else:
                if side == "LONG": order = _retry(ex.create_order, sym, "market", "buy", qty)
                else: order = {"warning":"spot_short_not_supported"}
                return {"ok": True, "order": order}
        except Exception as e:
            log("ORDER_ERR", str(e), "red"); return {"ok": False, "error": str(e)}
    log("ORDER", f"{side} {qty} {sym} | TP={tp} SL={sl}", "cyan"); return {"ok": True}
def close_position_market(side, qty, symbol=None):
    sym = symbol or _symbol(); ex = exchange()
    try:
        if LIVE_TRADING and MARKET_TYPE == "swap":
            order = _retry(ex.create_order, sym, "market", "sell" if side=="LONG" else "buy", qty)
            log("CLOSE", f"{side} qty={qty}", "yellow"); return order
        else: log("CLOSE_PAPER", f"{side} qty={qty}", "yellow")
    except Exception as e: log("CLOSE_ERR", str(e), "red")
