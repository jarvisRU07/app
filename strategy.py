import backtrader as bt
from trading import Trading

import logging
logger = logging.getLogger()


class BaseStrategy(Trading):
    ...


class ArbitrageStrategy(BaseStrategy):
    name = 'Arbitrage'
    params = dict(
        forbidden_date=[
            "2024-01-25",
            "2024-01-26",
            "2024-03-25",
            "2024-03-26",
            "2024-05-22",
            "2024-05-23",
            "2024-05-24",
            "2024-05-26",
            "2024-05-28",
            "2024-07-25",
            "2024-07-26",
            "2024-11-24",
            "2024-11-25",
            "2024-11-26",
            "2024-12-10",
            "2024-12-11",
        ],
        position_close=[
            '08:29:00', '08:30:00', '08:31:00', '16:43:00', '16:44:00', '16:58:00', '16:59:00', '18:00:00', '18:01:00'
        ],

        entry_hour_window=1,
        exit_hour_window=1,
        min_tp_spread=0.8,
        min_window_fluctuation=0.8
    )

    def __init__(self):
        super().__init__()
        self.spot_line = self.datas[0]
        self.future_line = self.datas[1]

        self.spread = self.future_line.close - self.spot_line.close

    @Trading.middleware_decorator
    def next(self):
        spread = self.spread[0] # 价差
        position_size = self.getposition(self.spot_line)

        if self._stime == "2024-12-31 09:58:00" and position_size:
            self.arb_exit()
            return

        entry_window_data = self.spread.get(size=int(self.p.entry_hour_window * 60))
        exit_window_data = self.spread.get(size=int(self.p.exit_hour_window * 60))
        if not entry_window_data or not exit_window_data:
            return

        if entry_window_data and spread >= max(entry_window_data) and not position_size:
            if max(entry_window_data) - min(entry_window_data) > self.p.min_window_fluctuation:
                self.arb_entry()
        if position_size:
            if spread <= min(exit_window_data) and self.unrealized_pnl() > self.p.min_tp_spread:
                self.arb_exit()
