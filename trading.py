import backtrader as bt
import requests
from datetime import datetime, time as dtime
from collections import defaultdict
import uuid
from config import OPT_MODE
import tools
import time
import json
import logging
logger = logging.getLogger()


class Trading(bt.Strategy):
    TRADES_FORBIDDEN_TIME = [
            # '18:00:00',
            # '08:25:00',
            # '08:30:00',
            # '09:30:00',
            # '14:00:00',
            # '14:30:00',
            # '16:50:00',
            # '16:55:00',
            # '17:00:00',
        ]

    ETH1 = [18, 19, 20, 21, 22, 23, 0, 1, 2]
    ETH2 = [3, 4, 5, 6, 7, 8]
    RTH = [9, 10, 11, 12, 13, 14, 15, 16, 17]

    def __init__(self):
        self.open_order = {}
        self.position_size = 0
        self.last_complete_order = None
        self.daily_pnl = defaultdict(list)
        self.pnl_list = []

        self._best_trail = None
        self._check_stoptrail = True
        self._trade_id = None

        def inner_default_dict():
            return defaultdict(dict)
        self.trades_map = defaultdict(inner_default_dict)


    @staticmethod
    def middleware_decorator(next_func):
        def wrapper(self):
            if getattr(self, 'tqdm', None):
                self.tqdm.update(1)
            self.before_exec_strategy(next_func)
        return wrapper

    def before_exec_strategy(self, callback):
        self._check_stoptrail = True

        _datetime = self._time
        _date, _time = str(_datetime.date()), str(_datetime.time())
        if _date in getattr(self.p, 'forbidden_date', []):
            self.arb_exit()
            return

        if _time in getattr(self.p, 'position_close', []):
            self.arb_exit()
            return

        if _datetime.hour == 16:
            return

        # 执行策略
        callback(self)

    def arb_entry(self):
        self._trade_id = str(uuid.uuid1())
        self.sell(data=self.future_line, tradeid=self._trade_id, arb_type='entry_future')
        self.buy(data=self.spot_line, tradeid=self._trade_id, arb_type='entry_spot')

    def arb_exit(self):
        position_size = self.getposition(self.spot_line)
        if not position_size:
            return
        self.close(data=self.future_line, tradeid=self._trade_id, arb_type='exit_future')
        self.close(data=self.spot_line, tradeid=self._trade_id, arb_type='exit_spot')

    def notify_order(self, order):
        if order.status in [order.Completed]:
            arb_type = order.info.arb_type
            self.trades_map[self._trade_id][f'price_{arb_type}'] = order.executed.price
            self.trades_map[self._trade_id][f'time_{arb_type}'] = self.f2t(order.executed.dt)

    def notify_trade(self, trade):  # 记录交易收益情况
        if trade.isclosed:
            self.pnl_list.append(trade.pnl)
            self.daily_pnl[str(self._time.date())].append(trade.pnl)
            logger.debug(f'{self.name} trade_close@{self.f2t(trade.dtopen)} pnl:{trade.pnl}')

    def notify_store(self, msg, *args, **kwargs):
        logger.debug("notify_store -> " + str(msg))

    def unrealized_pnl(self):
        current_trade = self.trades_map[self._trade_id]
        entry_spread = current_trade["price_entry_future"] - current_trade["price_entry_spot"]
        current_spread = self.spread[0] # 价差
        return entry_spread - current_spread

    @property
    def timeframe_sl(self):
        _hour = self._time.hour
        if _hour in self.RTH:
            return self.p.RTH_stop
        elif _hour in self.ETH2:
            return self.p.ETH2_stop
        elif _hour in self.ETH1:
            return self.p.ETH1_stop

    @property
    def timeframe_tp(self):
        _hour = self._time.hour
        if _hour in self.RTH:
            return self.p.RTH_target
        elif _hour in self.ETH2:
            return self.p.ETH2_target
        elif _hour in self.ETH1:
            return self.p.ETH1_target

    def f2t(self, t):
        return str(bt.num2date(t))

    @property
    def _time(self):
        return self.data.datetime.datetime()

    @property
    def _stime(self):
        return str(self._time)

    @property
    def _tz(self):
        return "RTH" if dtime(16) > self._time.time() >= dtime(9, 30) else "ETH"

    def stop(self):
        if OPT_MODE:
            print(self.p.__dict__)

    # def sell(self, *args, **kwargs):
    #     kwargs["m_outsideRth"] = True
    #     kwargs["m_orderRef"] = json.dumps(dict(strategy=self.name, order_time=int(time.time()), tradeid=kwargs["tradeid"]))
    #     return super().sell(*args, **kwargs)
    #
    # def buy(self, *args, **kwargs):
    #     kwargs["m_outsideRth"] = True
    #     kwargs["m_orderRef"] = json.dumps(dict(strategy=self.name, order_time=int(time.time()), tradeid=kwargs["tradeid"]))
    #     return super().buy(*args, **kwargs)
