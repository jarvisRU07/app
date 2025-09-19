# run.py - 主运行文件
import backtrader as bt
import pandas as pd
from config import Config
from data_loader import DataLoader
from strategy import ArbitrageStrategy
from commission import StockCommission, FutureCommission


def run_backtest():
    # 创建回测引擎
    cerebro = bt.Cerebro()

    # 设置初始资金
    cerebro.broker.setcash(Config.INIT_CASH)

    # 加载数据
    data_loader = DataLoader()

    try:
        # 尝试获取真实数据
        spot_data = data_loader.load_etf_data(Config.START_DATE, Config.END_DATE)
        future_data = data_loader.load_future_data(Config.START_DATE, Config.END_DATE)
        print("使用真实数据")
    except Exception as e:
        # 如果获取失败，使用示例数据
        print("使用示例数据")
        print(f"获取数据失败: {e}")
        spot_data, future_data = data_loader.create_sample_data()

    # 转换为Backtrader数据格式
    spot_feed = bt.feeds.PandasData(dataname=spot_data)
    future_feed = bt.feeds.PandasData(dataname=future_data)

    # 添加数据到引擎
    cerebro.adddata(spot_feed, name='50ETF')
    cerebro.adddata(future_feed, name='IH')

    # 添加佣金方案
    stock_comm = StockCommission()
    future_comm = FutureCommission()

    cerebro.broker.addcommissioninfo(stock_comm, name='50ETF')
    cerebro.broker.addcommissioninfo(future_comm, name='IH')

    # 添加策略
    cerebro.addstrategy(ArbitrageStrategy)

    # 添加分析器
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')

    # 运行回测
    print('初始资金: %.2f' % cerebro.broker.getvalue())
    results = cerebro.run()
    print('最终资金: %.2f' % cerebro.broker.getvalue())

    # 打印分析结果
    strat = results[0]

    # 获取分析器结果

    print("\n==================== 详细分析 ====================")
    try:
        sharpe_ratio = strat.analyzers.sharpe.get_analysis()
        print(f"夏普比率: {sharpe_ratio['sharperatio']:.3f}")
    except:
        print("夏普比率: N/A")

    try:
        drawdown = strat.analyzers.drawdown.get_analysis()
        print(f"最大回撤: {drawdown['max']['drawdown']:.2f}%")
    except:
        print("最大回撤: N/A")

    try:
        returns = strat.analyzers.returns.get_analysis()
        print(f"年化收益率: {returns['rnorm100']:.2f}%")
    except:
        print("年化收益率: N/A")

    # 绘制图表
    cerebro.plot(style='candlestick', volume=False)


if __name__ == '__main__':
    run_backtest()