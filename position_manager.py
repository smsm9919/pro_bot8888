
import os, time, threading
from dataclasses import dataclass, field
from typing import List
from trading_engine import fetch_price, close_position_market
from metrics import M
TRAILING_ENABLE=os.getenv("TRAILING_ENABLE","false").lower()=="true"
TRAILING_PERCENT=float(os.getenv("TRAILING_PERCENT","0.3"))/100.0
@dataclass
class Position: symbol:str; side:str; qty:float; entry:float; tp:float; sl:float; active:bool=field(default=True)
_positions:List[Position]=[]; _lock=threading.Lock()
def add_position(p:Position):
    with _lock:
        _positions.append(p); M.open_positions=len([x for x in _positions if x.active])
def list_positions():
    with _lock: return [p for p in _positions if p.active]
def _loop():
    while True:
        time.sleep(1.5)
        for p in list_positions():
            last=fetch_price(p.symbol)
            hit_tp=(last>=p.tp) if p.side=="LONG" else (last<=p.tp)
            hit_sl=(last<=p.sl) if p.side=="LONG" else (last>=p.sl)
            if TRAILING_ENABLE:
                if p.side=="LONG":
                    new_sl=last-last*TRAILING_PERCENT; 
                    if new_sl>p.sl: p.sl=new_sl
                else:
                    new_sl=last+last*TRAILING_PERCENT; 
                    if new_sl<p.sl: p.sl=new_sl
            if hit_tp or hit_sl:
                close_position_market(p.side, p.qty, p.symbol)
                pnl=(last-p.entry)*p.qty*(1 if p.side=="LONG" else -1)
                with _lock:
                    p.active=False; M.open_positions=len([x for x in _positions if x.active])
                M.compound_profit+=pnl
                if pnl>=0: M.win+=1
                else: M.lose+=1
                print(f"[exit {'TP' if hit_tp else 'SL'}] PnL={pnl:.4f} USDT")
def start(): threading.Thread(target=_loop, daemon=True).start()
