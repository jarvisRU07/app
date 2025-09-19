# etf_run.py - 50ETF期现套利主运行文件
import backtrader as bt
import pandas as pd
import matplotlib.pyplot as plt
import datetime
from etf_config import ETFConfig
from etf_data_loader import ETFDataLoader
from etf_strategy import ETFArbitrageStrategy
from etf_commission import ETFCommission, FutureCommission
from etf_visualization import ETFVisualization


def run_backtest():
    # 创建回测引擎
    cerebro = bt.Cerebro()

    # 设置初始资金
    cerebro.broker.setcash(ETFConfig.INIT_CASH)

    # 设置交易滑点
    cerebro.broker.set_slippage_fixed(0.01)  # 固定滑点0.01元

    # 加载数据
    data_loader = ETFDataLoader()

    try:
        # 尝试获取真实数据
        etf_data = data_loader.load_etf_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
        future_data = data_loader.load_future_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
        print("使用真实数据")
    except Exception as e:
        # 如果获取失败，使用示例数据
        print("使用示例数据")
        print(f"获取数据失败: {e}")
        etf_data = data_loader._create_sample_etf_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
        future_data = data_loader._create_sample_future_data(ETFConfig.START_DATE, ETFConfig.END_DATE)

    # 转换为Backtrader数据格式
    etf_feed = bt.feeds.PandasData(dataname=etf_data)
    future_feed = bt.feeds.PandasData(dataname=future_data)

    # 添加数据到引擎
    cerebro.adddata(etf_feed, name='50ETF')
    cerebro.adddata(future_feed, name='IF')

    # 添加佣金方案
    etf_comm = ETFCommission()
    future_comm = FutureCommission()

    cerebro.broker.addcommissioninfo(etf_comm, name='50ETF')
    cerebro.broker.addcommissioninfo(future_comm, name='IF')

    # 添加策略
    cerebro.addstrategy(ETFArbitrageStrategy)

    # 添加分析器
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.SQN, _name='sqn')  # 系统质量数

    # 运行回测
    print('初始资金: %.2f' % cerebro.broker.getvalue())
    results = cerebro.run()
    print('最终资金: %.2f' % cerebro.broker.getvalue())

    # 获取策略实例
    strat = results[0]

    # 收集分析结果
    performance_results = {}
    performance_results['初始资金'] = ETFConfig.INIT_CASH
    performance_results['最终资产'] = cerebro.broker.getvalue()
    performance_results['净收益'] = cerebro.broker.getvalue() - ETFConfig.INIT_CASH

    # 打印分析结果
    print("\\n==================== 详细分析 ====================")
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        performance_results['夏普比率'] = sharpe_ratio.get('sharperatio', 0)
        print(f"夏普比率: {performance_results['夏普比率']}")
    except Exception as e:
        performance_results['夏普比率'] = 0
        print(f"夏普比率计算失败: {e}")

    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        performance_results['最大回撤'] = drawdown.max.drawdown
        performance_results['最大回撤金额'] = drawdown.max.moneydown
        print(f"最大回撤: {performance_results['最大回撤']:.2f}%")
        print(f"最大回撤金额: {performance_results['最大回撤金额']:.2f}")
    except Exception as e:
        performance_results['最大回撤'] = 0
        performance_results['最大回撤金额'] = 0
        print(f"回撤分析失败: {e}")

    try:
        returns = strat.analyzers.returns.get_analysis()
        performance_results['年化收益率'] = returns.get('rnorm100', 0)
        performance_results['总收益率'] = returns.get('rtot', 0)*100
        print(f"年化收益率: {performance_results['年化收益率']:.2f}%")
        print(f"总收益率: {performance_results['总收益率']:.2f}%")
    except Exception as e:
        performance_results['年化收益率'] = 0
        performance_results['总收益率'] = 0
        print(f"收益率分析失败: {e}")

    try:
        trades = strat.analyzers.trades.get_analysis()
        performance_results['交易次数'] = trades.total.total
        if hasattr(trades, 'won') and trades.won.total > 0:
            win_trades = trades.won.total
            avg_win = trades.won.pnl.average
        else:
            win_trades = 0
            avg_win = 0
            
        if hasattr(trades, 'lost') and trades.lost.total > 0:
            loss_trades = trades.lost.total
            avg_loss = trades.lost.pnl.average
        else:
            loss_trades = 0
            avg_loss = 0
            
        performance_results['胜率'] = (win_trades / performance_results['交易次数'] * 100) if performance_results['交易次数'] > 0 else 0
        performance_results['盈亏比'] = (abs(avg_win / avg_loss)) if avg_loss != 0 else 0
        
        print(f"交易次数: {performance_results['交易次数']}")
        print(f"盈利次数: {win_trades}")
        print(f"平均盈利: {avg_win:.2f}")
        print(f"亏损次数: {loss_trades}")
        print(f"平均亏损: {avg_loss:.2f}")
        print(f"胜率: {performance_results['胜率']:.2f}%")
        print(f"盈亏比: {performance_results['盈亏比']:.2f}")
    except Exception as e:
        performance_results['交易次数'] = 0
        performance_results['胜率'] = 0
        performance_results['盈亏比'] = 0
        print(f"交易分析失败: {e}")

    try:
        sqn = strat.analyzers.sqn.get_analysis()
        performance_results['SQN'] = sqn.sqn
        print(f"SQN(系统质量数): {performance_results['SQN']:.2f}")
    except Exception as e:
        performance_results['SQN'] = 0
        print(f"SQN分析失败: {e}")

    # 创建可视化
    visualizer = ETFVisualization()
    
    # 创建绩效汇总仪表盘
    try:
        visualizer.create_summary_dashboard(performance_results)
    except Exception as e:
        print(f"创建绩效仪表盘失败: {e}")

    # 绘制详细图表
    try:
        visualizer.plot_strategy_performance(cerebro, strat, etf_data, future_data)
    except Exception as e:
        print(f"绘制策略表现图表失败: {e}")

    return performance_results


def plot_performance():
    """绘制绩效图表"""
    # 这里可以添加自定义的绩效图表绘制逻辑
    pass


if __name__ == '__main__':
    run_backtest()