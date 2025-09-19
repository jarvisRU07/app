# -*- coding: utf-8 -*-
import sys
import os
sys.path.append('/Users/lijiawei/Documents/鱼猴/套利/app/arbitrage_etf/etf_minute_strategy')
import backtrader as bt
import pandas as pd
from etf_minute_config import ETFMinuteConfig
from etf_minute_data_loader import ETFMinuteDataLoader
from etf_optimized_strategy import ETFOptimizedArbitrageStrategy
from etf_minute_commission import ETFCommission, FutureCommission

def test_run_optimized_strategy():
    print("Testing optimized strategy...")
    cerebro = bt.Cerebro()
    cerebro.broker.setcash(ETFMinuteConfig.INIT_CASH)
    cerebro.broker.set_slippage_fixed(0.01)
    data_loader = ETFMinuteDataLoader()
    try:
        etf_data, future_data, merged_data = data_loader.load_and_merge_data()
        print("Data loaded successfully")
    except Exception as e:
        print(f"Data loading failed: {e}")
        return
    end_date = merged_data.index.max()
    start_date = end_date - pd.Timedelta(days=3)
    merged_data = merged_data[start_date:end_date]
    etf_columns = [col for col in merged_data.columns if col.endswith('_etf')]
    future_columns = [col for col in merged_data.columns if col.endswith('_future')]
    etf_data = merged_data[etf_columns]
    future_data = merged_data[future_columns]
    etf_data.columns = [col.replace('_etf', '') for col in etf_data.columns]
    future_data.columns = [col.replace('_future', '') for col in future_data.columns]
    print(f"Using data from {start_date} to {end_date}")
    etf_feed = bt.feeds.PandasData(dataname=etf_data)
    future_feed = bt.feeds.PandasData(dataname=future_data)
    cerebro.adddata(etf_feed, name='50ETF')
    cerebro.adddata(future_feed, name='IH')
    etf_comm = ETFCommission()
    future_comm = FutureCommission()
    cerebro.broker.addcommissioninfo(etf_comm, name='50ETF')
    cerebro.broker.addcommissioninfo(future_comm, name='IH')
    cerebro.addstrategy(ETFOptimizedArbitrageStrategy)
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.SQN, _name='sqn')
    print('Initial cash: %.2f' % cerebro.broker.getvalue())
    results = cerebro.run()
    print('Final cash: %.2f' % cerebro.broker.getvalue())
    strat = results[0]
    print("\n==================== Analysis ====================")
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        print(f"Sharpe Ratio: {sharpe_ratio.get('sharperatio', 'N/A')}")
    except Exception as e:
        print(f"Sharpe ratio calculation failed: {e}")
    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        print(f"Max Drawdown: {drawdown.max.drawdown:.2f}%")
        print(f"Max Drawdown Amount: {drawdown.max.moneydown:.2f}")
    except Exception as e:
        print(f"Drawdown analysis failed: {e}")
    try:
        returns = strat.analyzers.returns.get_analysis()
        print(f"Annual Return: {returns.get('rnorm100', 'N/A')}")
        print(f"Total Return: {returns.get('rtot', 0)*100:.2f}%")
    except Exception as e:
        print(f"Return analysis failed: {e}")
    try:
        trades = strat.analyzers.trades.get_analysis()
        print(f"Trade Count: {trades.total.total}")
        if hasattr(trades, 'won') and trades.won.total > 0:
            print(f"Winning Trades: {trades.won.total}")
            print(f"Average Win: {trades.won.pnl.average:.2f}")
        if hasattr(trades, 'lost') and trades.lost.total > 0:
            print(f"Losing Trades: {trades.lost.total}")
            print(f"Average Loss: {trades.lost.pnl.average:.2f}")
    except Exception as e:
        print(f"Trade analysis failed: {e}")
    try:
        sqn = strat.analyzers.sqn.get_analysis()
        print(f"SQN: {sqn.sqn:.2f}")
    except Exception as e:
        print(f"SQN analysis failed: {e}")
    print("\nOptimized strategy test completed!")
    return results

if __name__ == '__main__':
    test_run_optimized_strategy()