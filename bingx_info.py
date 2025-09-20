
import os, ccxt, pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import ADXIndicator
from ta.volatility import AverageTrueRange
from config import get_keys
EXCHANGE_ID=os.getenv("EXCHANGE","bingx")
MARKET_TYPE=os.getenv("MARKET_TYPE","swap").lower()
def _ex():
    api_key, api_secret = get_keys()
    params={"apiKey": api_key or "", "secret": api_secret or "", "enableRateLimit": True}
    ex=getattr(ccxt, EXCHANGE_ID)(params)
    if hasattr(ex,"options"): ex.options["defaultType"]="swap"
    try:
        ex.load_markets(); print("[connect] markets loaded")
    except Exception as e:
        print(f"[connect-err] {e}")
    return ex
def _fetch_balance_all(ex):
    for t in ("swap","contract","future","futures","unified"):
        try:
            b=ex.fetch_balance({"type": t}); return b,t
        except Exception as e: last=e
    try: return ex.fetch_balance(),"default"
    except Exception as e: raise e
def indicators_and_balance(symbol="DOGE/USDT", timeframe="1m", limit=200):
    ex=_ex()
    try: ohlcv=ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    except Exception as e:
        print(f"[ohlcv-err] {e} | fallback 5m")
        ohlcv=ex.fetch_ohlcv(symbol, timeframe="5m", limit=max(100, limit//5))
    df=pd.DataFrame(ohlcv, columns=["time","open","high","low","close","volume"])
    rsi=RSIIndicator(close=df["close"],window=14).rsi().iloc[-1]
    adx=ADXIndicator(high=df["high"],low=df["low"],close=df["close"],window=14).adx().iloc[-1]
    atr=AverageTrueRange(high=df["high"],low=df["low"],close=df["close"],window=14).average_true_range().iloc[-1]
    ema50=df["close"].ewm(span=50).mean().iloc[-1]; ema200=df["close"].ewm(span=200).mean().iloc[-1]
    bal=None; source=""
    try:
        b,source=_fetch_balance_all(ex)
        bal=float(b.get("free",{}).get("USDT") or b.get("total",{}).get("USDT") or 0.0)
        print(f"[balance] source={source} usdt={bal}")
    except Exception as e:
        print(f"[balance-err] {e}"); bal=None
    return {"rsi":float(rsi),"adx":float(adx),"atr":float(atr),"ema50":float(ema50),"ema200":float(ema200),"last":float(df['close'].iloc[-1]),"balance_usdt":bal}
