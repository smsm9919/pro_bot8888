
import os, time, threading
from bingx_info import indicators_and_balance
_started=False
def _loop():
    print("[indicators] logger started")
    interval=int(os.getenv("INDICATORS_LOG_INTERVAL","60"))
    sym=os.getenv("SYMBOL","DOGE/USDT")
    while True:
        try:
            info=indicators_and_balance(sym)
            print(f"[indicators] last={info['last']} rsi={info['rsi']:.2f} adx={info['adx']:.2f} atr={info['atr']:.6f} ema50={info['ema50']:.6f} ema200={info['ema200']:.6f} balUSDT={info['balance_usdt']}")
        except Exception as e:
            print(f"[indicators] error: {e}")
        time.sleep(interval)
def start():
    global _started
    if _started: return
    _started=True
    threading.Thread(target=_loop, daemon=True).start()
def once():
    try:
        info=indicators_and_balance(os.getenv("SYMBOL","DOGE/USDT"))
        print(f"[indicators:once] last={info['last']} rsi={info['rsi']:.2f} adx={info['adx']:.2f} atr={info['atr']:.6f} ema50={info['ema50']:.6f} ema200={info['ema200']:.6f} balUSDT={info['balance_usdt']}")
        return info
    except Exception as e:
        print(f"[indicators:once] error: {e}"); return {"error": str(e)}
