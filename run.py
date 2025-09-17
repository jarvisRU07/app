from tools import time_decorator, export_result_to_json, PnlAnalysis, draw_mult_pnl_curve
from config import *
import pandas as pd
from tqdm import tqdm
from strategy import ArbitrageStrategy
import backtrader as bt
import logging
logging.basicConfig(level=logging.INFO)
logging.getLogger('matplotlib').setLevel(logging.ERROR)

class Backtest:
    def __init__(self, strategy_list):
        self.strategy_list = strategy_list

    @time_decorator
    def run(self):
        cerebro = bt.Cerebro(load_my_data=False)

        spot_data_df = pd.read_csv(SPOT_DATA_PATH, parse_dates=[0], index_col=0)
        future_data_df = pd.read_csv(FUTURE_DATA_PATH, parse_dates=[0], index_col=0)
        # spot_data_df = spot_data_df.head(10000)
        # future_data_df = future_data_df.head(10000)
        end = pd.to_datetime("2024-12-01 10:00:00")
        spot_data_df = spot_data_df[(spot_data_df.index <= end)]
        future_data_df = future_data_df[(future_data_df.index <= end)]

        spot_data_feed = bt.feeds.PandasData(dataname=spot_data_df, plot=False)
        future_data_feed = bt.feeds.PandasData(dataname=future_data_df, plot=False)

        cerebro.adddata(spot_data_feed)
        cerebro.adddata(future_data_feed)

        ArbitrageStrategy.tqdm = tqdm(total=len(spot_data_df)*len(self.strategy_list))

        for st in self.strategy_list:
            cerebro.addstrategy(st)

        cerebro.addanalyzer(PnlAnalysis, _name='pnl_analysis')
        cerebro.broker.setcash(100000.0)
        cerebro.broker.set_coc(CHEAT_ON_CLOSE)
        # cerebro.broker.setcommission(margin=True, mult=5, commission=0.77)
        back = cerebro.run()
        # cerebro.plot()
        ArbitrageStrategy.tqdm.close()
        export_result_to_json(spot_data_df, cerebro, back)

        print(f"最终资金: {cerebro.broker.getvalue()}")
        # cerebro.plot()


if __name__ == '__main__':
    _strategy_list = [
        ArbitrageStrategy
    ]
    b = Backtest(_strategy_list)
    b.run()

