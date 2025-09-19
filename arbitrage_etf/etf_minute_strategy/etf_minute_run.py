# etf_minute_run.py - 50ETF分钟级期现套利主运行文件
import backtrader as bt
import pandas as pd
import matplotlib.pyplot as plt
import datetime
from etf_minute_config import ETFMinuteConfig
from etf_minute_data_loader import ETFMinuteDataLoader
from etf_minute_strategy import ETFMinuteArbitrageStrategy
from etf_minute_commission import ETFCommission, FutureCommission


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
    cerebro.addstrategy(ETFMinuteArbitrageStrategy)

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

    # 打印分析结果
    print("\n==================== 详细分析 ====================")
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        print(f"夏普比率: {sharpe_ratio.get('sharperatio', 'N/A')}")
    except Exception as e:
        print(f"夏普比率计算失败: {e}")

    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        print(f"最大回撤: {drawdown.max.drawdown:.2f}%")
        print(f"最大回撤金额: {drawdown.max.moneydown:.2f}")
    except Exception as e:
        print(f"回撤分析失败: {e}")

    try:
        returns = strat.analyzers.returns.get_analysis()
        print(f"年化收益率: {returns.get('rnorm100', 'N/A')}")
        print(f"总收益率: {returns.get('rtot', 0)*100:.2f}%")
    except Exception as e:
        print(f"收益率分析失败: {e}")

    try:
        trades = strat.analyzers.trades.get_analysis()
        print(f"交易次数: {trades.total.total}")
        if hasattr(trades, 'won') and trades.won.total > 0:
            print(f"盈利次数: {trades.won.total}")
            print(f"平均盈利: {trades.won.pnl.average:.2f}")
        if hasattr(trades, 'lost') and trades.lost.total > 0:
            print(f"亏损次数: {trades.lost.total}")
            print(f"平均亏损: {trades.lost.pnl.average:.2f}")
    except Exception as e:
        print(f"交易分析失败: {e}")

    try:
        sqn = strat.analyzers.sqn.get_analysis()
        print(f"SQN(系统质量数): {sqn.sqn:.2f}")
    except Exception as e:
        print(f"SQN分析失败: {e}")

    # 绘制图表 (由于数据量大，可能需要较长时间)
    print("正在生成图表...")
    try:
        cerebro.plot(style='line', volume=False)
    except Exception as e:
        print(f"图表生成失败: {e}")

    return results


if __name__ == '__main__':
    run_backtest()