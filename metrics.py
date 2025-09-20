
import time
class Metrics:
    def __init__(self):
        self.total = 0; self.win = 0; self.lose = 0
        self.compound_profit = 0.0
        self.last_no_trade_reason = "booting"
        self.last_trade_time = 0
        self.open_positions = 0
M = Metrics()
def set_reason(r: str): M.last_no_trade_reason = r
