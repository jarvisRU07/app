# -*- coding: utf-8 -*-
"""
50ETF与IH期货期现套利策略 - 完整运行脚本
此脚本整合了数据加载、策略回测、结果分析和可视化展示功能
"""

import sys
import os

# 添加项目路径
sys.path.append('/Users/lijiawei/Documents/鱼猴/套利/app/arbitrage_etf/etf_minute_strategy')

import backtrader as bt
import pandas as pd
from etf_minute_config import ETFMinuteConfig
from etf_minute_data_loader import ETFMinuteDataLoader
from etf_optimized_strategy import ETFOptimizedArbitrageStrategy
from etf_minute_commission import ETFCommission, FutureCommission
from etf_optimized_visualization import ETFOptimizedVisualization

def run_full_backtest():
    """
    运行完整的回测流程
    """
    print("=" * 60)
    print("50ETF与IH期货期现套利策略回测")
    print("=" * 60)
    
    # 创建回测引擎
    cerebro = bt.Cerebro()
    
    # 设置初始资金
    cerebro.broker.setcash(ETFMinuteConfig.INIT_CASH)
    print(f"初始资金设置: ¥{ETFMinuteConfig.INIT_CASH:,.2f}")
    
    # 设置交易滑点
    cerebro.broker.set_slippage_fixed(0.01)  # 固定滑点0.01元
    print("交易滑点设置: 0.01元")
    
    # 加载数据
    print("\n[1/4] 加载数据...")
    data_loader = ETFMinuteDataLoader()
    
    try:
        etf_data, future_data, merged_data = data_loader.load_and_merge_data()
        print("✓ 数据加载成功")
    except Exception as e:
        print(f"✗ 数据加载失败: {e}")
        return None, None
    
    # 由于数据量很大，我们只取最近一段时间的数据进行测试
    # 取最近7天的数据进行回测
    end_date = merged_data.index.max()
    start_date = end_date - pd.Timedelta(days=7)
    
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
    cerebro.adddata(future_feed, name='IH')
    
    # 添加佣金方案
    etf_comm = ETFCommission()
    future_comm = FutureCommission()
    
    cerebro.broker.addcommissioninfo(etf_comm, name='50ETF')
    cerebro.broker.addcommissioninfo(future_comm, name='IH')
    
    # 添加优化策略
    print("\n[2/4] 添加策略...")
    cerebro.addstrategy(ETFOptimizedArbitrageStrategy)
    print("✓ 策略添加成功")
    
    # 添加分析器
    print("\n[3/4] 添加分析器...")
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.SQN, _name='sqn')  # 系统质量数
    print("✓ 分析器添加成功")
    
    # 运行回测
    print("\n[4/4] 运行回测...")
    print('开始回测...')
    results = cerebro.run()
    print('回测完成!')
    
    # 获取策略实例
    strat = results[0]
    
    # 收集结果数据
    performance_results = {
        '初始资金': ETFMinuteConfig.INIT_CASH,
        '最终资产': cerebro.broker.getvalue(),
        '净收益': cerebro.broker.getvalue() - ETFMinuteConfig.INIT_CASH
    }
    
    # 打印分析结果
    print("\n" + "=" * 60)
    print("回测结果分析")
    print("=" * 60)
    
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        sharpe_value = sharpe_ratio.get('sharperatio', 0)
        performance_results['夏普比率'] = sharpe_value if sharpe_value is not None else 0
        print(f"夏普比率: {performance_results['夏普比率']:.3f}")
    except Exception as e:
        print(f"夏普比率计算失败: {e}")
        performance_results['夏普比率'] = 0

    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        max_drawdown = drawdown.max.drawdown
        moneydown = drawdown.max.moneydown
        performance_results['最大回撤'] = max_drawdown
        performance_results['最大回撤金额'] = moneydown
        print(f"最大回撤: {performance_results['最大回撤']:.2f}%")
        print(f"最大回撤金额: ¥{performance_results['最大回撤金额']:,.2f}")
    except Exception as e:
        print(f"回撤分析失败: {e}")
        performance_results['最大回撤'] = 0
        performance_results['最大回撤金额'] = 0

    try:
        returns = strat.analyzers.returns.get_analysis()
        annual_return = returns.get('rnorm100', 0)
        total_return = returns.get('rtot', 0)*100
        performance_results['年化收益率'] = annual_return if annual_return is not None else 0
        performance_results['总收益率'] = total_return
        print(f"年化收益率: {performance_results['年化收益率']:.2f}%")
        print(f"总收益率: {performance_results['总收益率']:.2f}%")
    except Exception as e:
        print(f"收益率分析失败: {e}")
        performance_results['年化收益率'] = 0
        performance_results['总收益率'] = 0

    try:
        trades = strat.analyzers.trades.get_analysis()
        total_trades = trades.total.total
        performance_results['交易次数'] = total_trades
        print(f"交易次数: {performance_results['交易次数']}")
        
        if hasattr(trades, 'won') and trades.won.total > 0:
            winning_trades = trades.won.total
            avg_win = trades.won.pnl.average
            print(f"盈利次数: {winning_trades}")
            print(f"平均盈利: ¥{avg_win:.2f}")
            
        if hasattr(trades, 'lost') and trades.lost.total > 0:
            losing_trades = trades.lost.total
            avg_loss = trades.lost.pnl.average
            print(f"亏损次数: {losing_trades}")
            print(f"平均亏损: ¥{avg_loss:.2f}")
            
        # 计算胜率和盈亏比
        if total_trades > 0:
            win_rate = winning_trades / total_trades * 100 if 'winning_trades' in locals() else 0
            profit_loss_ratio = abs(avg_win / avg_loss) if 'avg_win' in locals() and 'avg_loss' in locals() and avg_loss != 0 else 0
            performance_results['胜率'] = win_rate
            performance_results['盈亏比'] = profit_loss_ratio
            print(f"胜率: {performance_results['胜率']:.2f}%")
            print(f"盈亏比: {performance_results['盈亏比']:.2f}")
    except Exception as e:
        print(f"交易分析失败: {e}")
        performance_results['交易次数'] = 0

    try:
        sqn = strat.analyzers.sqn.get_analysis()
        sqn_value = sqn.sqn
        performance_results['SQN'] = sqn_value if sqn_value is not None else 0
        print(f"SQN(系统质量数): {performance_results['SQN']:.2f}")
    except Exception as e:
        print(f"SQN分析失败: {e}")
        performance_results['SQN'] = 0
    
    # 最终资金
    print(f"\n初始资金: ¥{ETFMinuteConfig.INIT_CASH:,.2f}")
    print(f"最终资金: ¥{cerebro.broker.getvalue():,.2f}")
    print(f"净收益: ¥{cerebro.broker.getvalue() - ETFMinuteConfig.INIT_CASH:,.2f}")
    
    # 使用优化版可视化模块绘制专业图表
    print("\n" + "=" * 60)
    print("生成可视化图表")
    print("=" * 60)
    try:
        visualizer = ETFOptimizedVisualization()
        visualizer.plot_strategy_performance(cerebro, strat, etf_data, future_data)
        print("✓ 详细策略图表生成完成")
        
        # 创建绩效汇总仪表盘
        visualizer.create_summary_dashboard(performance_results)
        print("✓ 绩效汇总仪表盘生成完成")
        print("\n图表已生成，可用于向领导汇报展示!")
    except Exception as e:
        print(f"✗ 图表生成失败: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("回测完成!")
    print("=" * 60)
    
    return results, performance_results

if __name__ == '__main__':
    run_full_backtest()