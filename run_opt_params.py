from tools import time_decorator, PnlAnalysis
import json
import numpy as np
import pandas as pd
from strategy import ArbitrageStrategy
import backtrader as bt
from config import *


class Backtest:
    def __init__(self, opt_strategy, opt_params):
        self.opt_strategy = opt_strategy
        self.opt_params = opt_params

    def params_pnl_curve(self, back):
        export_data = []
        for idx, _b in enumerate(back, start=1):
            if len(_opt_params) == 1:
                idx = getattr(_b[0].p, next(iter(_opt_params)))
            pnl_list = _b[0].analyzers.pnl_analysis.get_analysis()["Pnl_list"]
            if not pnl_list: continue
            x_list = list(range(len(pnl_list)))
            y_list = np.cumsum(pnl_list).tolist()
            export_data.append({
                'x': x_list,
                'y': y_list,
                'name': idx
            })
        return export_data

    def params_performance_table(self, back):
        summary_list = []
        for idx, _b in enumerate(back, start=1):
            performance = _b[0].analyzers.pnl_analysis.get_analysis()
            # sharperatio = _b[0].analyzers.sharpe.get_analysis()['sharperatio']
            sharperatio = 0
            returns = _b[0].analyzers.returns.get_analysis()['rnorm100']
            drawdown = _b[0].analyzers.drawdown.get_analysis()['max']['drawdown']
            summary = dict(
                id=idx,
                Sharperatio=sharperatio,
                Drawdown=drawdown,
                Returns=returns,
                **performance
            )
            summary.pop("Pnl_list")
            for _param in self.opt_params.keys():
                summary[_param] = getattr(_b[0].params, _param)
            summary_list.append(summary)
        return summary_list

    @time_decorator
    def run(self):
        cerebro = bt.Cerebro(load_my_data=False)

        spot_data_df = pd.read_csv(SPOT_DATA_PATH, parse_dates=[0], index_col=0)
        future_data_df = pd.read_csv(FUTURE_DATA_PATH, parse_dates=[0], index_col=0)
        # spot_data_df = spot_data_df.head(10000)
        # future_data_df = future_data_df.head(10000)

        spot_data_feed = bt.feeds.PandasData(dataname=spot_data_df, plot=False)
        future_data_feed = bt.feeds.PandasData(dataname=future_data_df, plot=False)

        cerebro.adddata(spot_data_feed)
        cerebro.adddata(future_data_feed)

        cerebro.optstrategy(self.opt_strategy, **self.opt_params)

        # cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe")
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
        cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
        cerebro.addanalyzer(PnlAnalysis, _name='pnl_analysis')

        cerebro.broker.setcash(10000.0)
        cerebro.broker.set_coc(CHEAT_ON_CLOSE)
        back = cerebro.run(maxcpus=60)

        with open(REPORT_OPT_SAVE_PATH, "w") as outfile:
            json.dump({"lines": self.params_pnl_curve(back), "table": self.params_performance_table(back)}, outfile)


if __name__ == '__main__':
    _opt_strategy = ArbitrageStrategy
    _opt_params = dict(
        # min_tp_spread=[0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
        # min_tp_spread = [0.3, 0.4, 0.5, 0.6]
        # min_tp_spread = [0.3, 0.5]

        entry_hour_window=range(1, 10, 1),
        exit_hour_window=range(1, 10, 1),
        min_tp_spread=[i/ 10 for i in range(8, 13)],
        min_window_fluctuation=[i/ 10 for i in range(8, 13)]
    )

    b = Backtest(_opt_strategy, _opt_params)
    b.run()
