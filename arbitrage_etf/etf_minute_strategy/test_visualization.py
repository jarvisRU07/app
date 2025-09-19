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
from etf_optimized_visualization import ETFOptimizedVisualization

def test_visualization():
    print("Testing visualization...")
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
    
    # 收集结果数据
    performance_results = {
        '初始资金': ETFMinuteConfig.INIT_CASH,
        '最终资产': cerebro.broker.getvalue(),
        '净收益': cerebro.broker.getvalue() - ETFMinuteConfig.INIT_CASH
    }
    
    # 获取分析结果
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        sharpe_value = sharpe_ratio.get('sharperatio', 0)
        performance_results['夏普比率'] = sharpe_value if sharpe_value is not None else 0
    except Exception as e:
        print(f"Sharpe ratio calculation failed: {e}")
        performance_results['夏普比率'] = 0

    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        max_drawdown = drawdown.max.drawdown
        moneydown = drawdown.max.moneydown
        performance_results['最大回撤'] = max_drawdown
        performance_results['最大回撤金额'] = moneydown
    except Exception as e:
        print(f"Drawdown analysis failed: {e}")
        performance_results['最大回撤'] = 0
        performance_results['最大回撤金额'] = 0

    try:
        returns = strat.analyzers.returns.get_analysis()
        annual_return = returns.get('rnorm100', 0)
        total_return = returns.get('rtot', 0)*100
        performance_results['年化收益率'] = annual_return if annual_return is not None else 0
        performance_results['总收益率'] = total_return
    except Exception as e:
        print(f"Return analysis failed: {e}")
        performance_results['年化收益率'] = 0
        performance_results['总收益率'] = 0

    try:
        trades = strat.analyzers.trades.get_analysis()
        total_trades = trades.total.total
        performance_results['交易次数'] = total_trades
        if hasattr(trades, 'won') and trades.won.total > 0:
            winning_trades = trades.won.total
            avg_win = trades.won.pnl.average
            if 'winning_trades' in locals():
                win_rate = winning_trades / total_trades * 100
                performance_results['胜率'] = win_rate
        if hasattr(trades, 'lost') and trades.lost.total > 0:
            avg_loss = trades.lost.pnl.average
            if 'avg_win' in locals() and 'avg_loss' in locals() and avg_loss != 0:
                profit_loss_ratio = abs(avg_win / avg_loss)
                performance_results['盈亏比'] = profit_loss_ratio
    except Exception as e:
        print(f"Trade analysis failed: {e}")
        performance_results['交易次数'] = 0

    try:
        sqn = strat.analyzers.sqn.get_analysis()
        sqn_value = sqn.sqn
        performance_results['SQN'] = sqn_value if sqn_value is not None else 0
    except Exception as e:
        print(f"SQN analysis failed: {e}")
        performance_results['SQN'] = 0
        
    # 使用优化版可视化模块绘制专业图表
    print("Generating professional charts...")
    try:
        visualizer = ETFOptimizedVisualization()
        visualizer.plot_strategy_performance(cerebro, strat, etf_data, future_data)
        
        # 创建绩效汇总仪表盘
        visualizer.create_summary_dashboard(performance_results)
    except Exception as e:
        print(f"Professional chart generation failed: {e}")
        import traceback
        traceback.print_exc()

    print("\nVisualization test completed!")
    return results, performance_results

if __name__ == '__main__':
    test_visualization()