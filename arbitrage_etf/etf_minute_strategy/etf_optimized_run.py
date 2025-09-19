# etf_optimized_run.py - 50ETF分钟级期现套利优化主运行文件
import backtrader as bt
import pandas as pd
import matplotlib.pyplot as plt
import datetime
from etf_minute_config import ETFMinuteConfig
from etf_minute_data_loader import ETFMinuteDataLoader
from etf_optimized_strategy import ETFOptimizedArbitrageStrategy
from etf_minute_commission import ETFCommission, FutureCommission
from etf_optimized_visualization import ETFOptimizedVisualization

def run_backtest():
    # 创建回测引擎
    cerebro = bt.Cerebro()

    # 设置初始资金
    cerebro.broker.setcash(ETFMinuteConfig.INIT_CASH)

    # 设置交易滑点
    cerebro.broker.set_slippage_fixed(0.01)  # 固定滑点0.01元

    # 加载数据
    data_loader = ETFMinuteDataLoader()

    try:
        # 加载并合并数据
        etf_data, future_data, merged_data = data_loader.load_and_merge_data()
        print("使用真实分钟级数据")
    except Exception as e:
        print(f"数据加载失败: {e}")
        return

    # 由于数据量很大，我们只取最近一段时间的数据进行测试
    # 取最近30天的数据进行回测
    end_date = merged_data.index.max()
    start_date = end_date - pd.Timedelta(days=30)
    
    # 过滤数据
    merged_data = merged_data[start_date:end_date]
    
    # 分离数据
    etf_columns = [col for col in merged_data.columns if col.endswith('_etf')]
    future_columns = [col for col in merged_data.columns if col.endswith('_future')]
    
    etf_data = merged_data[etf_columns]
    future_data = merged_data[future_columns]
    
    # 重命名列（去掉后缀）
    etf_data.columns = [col.replace('_etf', '') for col in etf_data.columns]
    future_data.columns = [col.replace('_future', '') for col in future_data.columns]
    
    print(f"使用数据时间范围: {start_date} 到 {end_date}")
    print(f"ETF数据量: {len(etf_data)}, 期货数据量: {len(future_data)}")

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
    cerebro.addstrategy(ETFOptimizedArbitrageStrategy)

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

    # 收集结果数据
    performance_results = {
        '初始资金': ETFMinuteConfig.INIT_CASH,
        '最终资产': cerebro.broker.getvalue(),
        '净收益': cerebro.broker.getvalue() - ETFMinuteConfig.INIT_CASH
    }

    # 打印分析结果
    print("\n==================== 详细分析 ====================")
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        sharpe_value = sharpe_ratio.get('sharperatio', 0)
        performance_results['夏普比率'] = sharpe_value
        print(f"夏普比率: {sharpe_value:.3f}")
    except Exception as e:
        print(f"夏普比率计算失败: {e}")

    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        max_drawdown = drawdown.max.drawdown
        moneydown = drawdown.max.moneydown
        performance_results['最大回撤'] = max_drawdown
        performance_results['最大回撤金额'] = moneydown
        print(f"最大回撤: {max_drawdown:.2f}%")
        print(f"最大回撤金额: {moneydown:.2f}")
    except Exception as e:
        print(f"回撤分析失败: {e}")

    try:
        returns = strat.analyzers.returns.get_analysis()
        annual_return = returns.get('rnorm100', 0)
        total_return = returns.get('rtot', 0)*100
        performance_results['年化收益率'] = annual_return
        performance_results['总收益率'] = total_return
        print(f"年化收益率: {annual_return:.2f}%")
        print(f"总收益率: {total_return:.2f}%")
    except Exception as e:
        print(f"收益率分析失败: {e}")

    try:
        trades = strat.analyzers.trades.get_analysis()
        total_trades = trades.total.total
        performance_results['交易次数'] = total_trades
        print(f"交易次数: {total_trades}")
        if hasattr(trades, 'won') and trades.won.total > 0:
            winning_trades = trades.won.total
            avg_win = trades.won.pnl.average
            print(f"盈利次数: {winning_trades}")
            print(f"平均盈利: {avg_win:.2f}")
        if hasattr(trades, 'lost') and trades.lost.total > 0:
            losing_trades = trades.lost.total
            avg_loss = trades.lost.pnl.average
            print(f"亏损次数: {losing_trades}")
            print(f"平均亏损: {avg_loss:.2f}")
            
        # 计算胜率和盈亏比
        if total_trades > 0:
            win_rate = winning_trades / total_trades * 100 if 'winning_trades' in locals() else 0
            profit_loss_ratio = abs(avg_win / avg_loss) if 'avg_win' in locals() and 'avg_loss' in locals() and avg_loss != 0 else 0
            performance_results['胜率'] = win_rate
            performance_results['盈亏比'] = profit_loss_ratio
            print(f"胜率: {win_rate:.2f}%")
            print(f"盈亏比: {profit_loss_ratio:.2f}")
    except Exception as e:
        print(f"交易分析失败: {e}")

    try:
        sqn = strat.analyzers.sqn.get_analysis()
        sqn_value = sqn.sqn
        performance_results['SQN'] = sqn_value
        print(f"SQN(系统质量数): {sqn_value:.2f}")
    except Exception as e:
        print(f"SQN分析失败: {e}")

    # 使用优化版可视化模块绘制专业图表
    print("正在生成专业图表...")
    try:
        visualizer = ETFOptimizedVisualization()
        visualizer.plot_strategy_performance(cerebro, strat, etf_data, future_data)
        
        # 创建绩效汇总仪表盘
        visualizer.create_summary_dashboard(performance_results)
    except Exception as e:
        print(f"专业图表生成失败: {e}")

    return results, performance_results


if __name__ == '__main__':
    results, performance = run_backtest()