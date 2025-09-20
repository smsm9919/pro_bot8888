
import os, time
from ta.momentum import RSIIndicator
from ta.trend import ADXIndicator
from ta.volatility import AverageTrueRange
from metrics import set_reason
RSI_LONG_MAX=float(os.getenv("RSI_LONG_MAX",48)); RSI_SHORT_MIN=float(os.getenv("RSI_SHORT_MIN",52))
ADX_TREND_MIN=float(os.getenv("ADX_TREND_MIN",14)); ADX_STRONG=float(os.getenv("ADX_STRONG",25))
RANGE_MIN_PCT=float(os.getenv("RANGE_MIN_PCT",0.4)); BLOCK_SAME_DIR_MIN=int(os.getenv("BLOCK_SAME_DIR_MIN",20))
COOLDOWN_SEC=int(os.getenv("COOLDOWN_SEC",900)); MIN_TP_PERCENT=float(os.getenv("MIN_TP_PERCENT",0.35))
ATR_WINDOW=int(os.getenv("ATR_WINDOW",14)); ATR_MULT_TP=float(os.getenv("ATR_MULT_TP",1.6)); ATR_MULT_SL=float(os.getenv("ATR_MULT_SL",1.2))
_last_signal_ts=0; _last_side=None; _explosion_until=0; _explosion_dir=None
def compute(df):
    rsi=RSIIndicator(close=df['close'],window=14).rsi()
    adx=ADXIndicator(high=df['high'],low=df['low'],close=df['close'],window=14).adx()
    atr=AverageTrueRange(high=df['high'],low=df['low'],close=df['close'],window=ATR_WINDOW).average_true_range()
    ema50=df['close'].ewm(span=50).mean(); ema200=df['close'].ewm(span=200).mean()
    out=df.copy(); out['rsi']=rsi; out['adx']=adx; out['atr']=atr; out['ema50']=ema50; out['ema200']=ema200; return out
def _range_ok(df):
    if len(df)<50: set_reason("insufficient data"); return False
    lo=df['low'].tail(30).min(); hi=df['high'].tail(30).max(); rng=(hi-lo)/lo*100.0
    if rng<RANGE_MIN_PCT: set_reason(f"range {rng:.2f}% < {RANGE_MIN_PCT}%"); return False
    return True
def _explosion(df):
    global _explosion_until,_explosion_dir
    last=df.iloc[-1]; prev=df.iloc[-2]; atr=last['atr']; move=abs(last['close']-prev['close']); rng=last['high']-last['low']
    if move>=1.8*atr or rng>=2.2*atr: _explosion_until=time.time()+60; _explosion_dir="UP" if last['close']>prev['close'] else "DOWN"
    if time.time()<_explosion_until: return True,_explosion_dir
    return False,None
def next_signal(df):
    global _last_signal_ts,_last_side
    if not _range_ok(df): return None
    df=compute(df); last=df.iloc[-1]; prev=df.iloc[-2]
    price=float(last['close']); atr=float(last['atr']); rsi=float(last['rsi']); adx=float(last['adx'])
    ema50=float(last['ema50']); ema200=float(last['ema200']); now=time.time()
    if now-_last_signal_ts<COOLDOWN_SEC: set_reason("cooldown"); return None
    blocked,dirx=_explosion(df); if blocked: set_reason(f"explosion {dirx}"); return None
    trend_up=ema50>ema200; trend_down=ema50<ema200
    if _last_side and now<(_last_signal_ts+BLOCK_SAME_DIR_MIN*60):
        if (_last_side=="LONG" and trend_down and adx<ADX_STRONG) or (_last_side=="SHORT" and trend_up and adx<ADX_STRONG):
            set_reason("anti-opposite lock"); return None
    long_ok=(trend_up and rsi<=RSI_LONG_MAX and adx>=ADX_TREND_MIN and last['close']>prev['close'])
    short_ok=(trend_down and rsi>=RSI_SHORT_MIN and adx>=ADX_TREND_MIN and last['close']<prev['close'])
    if not long_ok and not short_ok: set_reason(f"no setup | rsi={rsi:.1f} adx={adx:.1f}"); return None
    tp=price+ATR_MULT_TP*atr if long_ok else price-ATR_MULT_TP*atr
    sl=price-ATR_MULT_SL*atr if long_ok else price+ATR_MULT_SL*atr
    min_tp=abs(tp-price)/price*100.0
    if min_tp<MIN_TP_PERCENT: set_reason(f"minTP {min_tp:.2f}%<{MIN_TP_PERCENT}%"); return None
    side="LONG" if long_ok else "SHORT"; _last_signal_ts=now; _last_side=side
    return {"side":side,"entry":price,"tp":tp,"sl":sl}
