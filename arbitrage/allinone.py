# arbitrage_backtest.py - 完整的50ETF期现套利回测系统
import backtrader as bt
import pandas as pd
import numpy as np
import random
import matplotlib.pyplot as plt


# 配置参数
class Config:
    # 数据参数
    START_DATE = '2023-01-01'
    END_DATE = '2023-12-31'

    # 交易参数
    INIT_CASH = 1000000  # 初始资金100万
    STOCK_COMMISSION = 0.0003  # 股票佣金万分之三
    FUTURE_COMMISSION = 5  # 期货佣金5元/手
    STAMP_TAX = 0.001  # 印花税千分之一
    FUTURE_MARGIN = 0.15  # 期货保证金比例15%
    FUTURE_MULTIPLIER = 300  # 股指期货合约乘数

    # 策略参数
    BASIS_WINDOW = 20  # 基差计算窗口
    OPEN_THRESHOLD = 1.5  # 开仓阈值(标准差倍数)
    CLOSE_THRESHOLD = 0.5  # 平仓阈值(标准差倍数)
    MAX_POSITION = 5  # 最大持仓手数

    # 风控参数
    STOP_LOSS = 0.05  # 止损比例5%
    MARGIN_WARNING = 0.3  # 保证金警戒线30%


# 自定义佣金类
class StockCommission(bt.CommInfoBase):
    params = (
        ('commission', 0.0003),  # 0.03% 佣金
        ('stampduty', 0.001),  # 0.1% 印花税（仅卖出时收取）
    )

    def _getcommission(self, size, price, pseudoexec):
        # 计算佣金
        commission = abs(size) * price * self.p.commission
        return commission

    def _getstampduty(self, size, price, pseudoexec):
        # 仅卖出时收取印花税
        if size < 0:  # 卖出
            stampduty = abs(size) * price * self.p.stampduty
        else:
            stampduty = 0
        return stampduty

    def get_commission(self, size, price, pseudoexec):
        commission = self._getcommission(size, price, pseudoexec)
        stampduty = self._getstampduty(size, price, pseudoexec)
        return commission + stampduty


class FutureCommission(bt.CommInfoBase):
    params = (
        ('commission', 5),  # 5元/手
        ('mult', 300),  # 合约乘数
        ('margin', 0.15),  # 保证金比例
    )

    def _getcommission(self, size, price, pseudoexec):
        # 期货佣金按手数计算
        commission = abs(size) * self.p.commission
        return commission

    def get_commission(self, size, price, pseudoexec):
        return self._getcommission(size, price, pseudoexec)

    def get_margin(self, price):
        return price * self.p.mult * self.p.margin


# 自定义基差指标
class BasisIndicator(bt.Indicator):
    lines = ('basis',)

    def __init__(self):
        self.lines.basis = self.data1 - self.data0


# 数据加载函数
def create_sample_data():
    """创建示例数据"""
    dates = pd.date_range(start=Config.START_DATE, end=Config.END_DATE, freq='B')  # 使用工作日

    # 创建50ETF示例数据
    np.random.seed(42)
    random.seed(42)

    # 生成更真实的股价走势
    spot_prices = [2.5]
    for i in range(1, len(dates)):
        change = np.random.normal(0.0005, 0.015)
        spot_prices.append(max(2.0, spot_prices[-1] * (1 + change)))  # 防止价格过低

    spot_df = pd.DataFrame({
        'datetime': dates,
        'open': [p * (1 + np.random.normal(0, 0.005)) for p in spot_prices],
        'high': [p * (1 + abs(np.random.normal(0.01, 0.005))) for p in spot_prices],
        'low': [p * (1 - abs(np.random.normal(0.01, 0.005))) for p in spot_prices],
        'close': spot_prices,
        'volume': [random.randint(1000000, 5000000) for _ in range(len(dates))]
    })
    spot_df.set_index('datetime', inplace=True)

    # 创建IH期货示例数据（包含基差）
    future_prices = [p + np.random.normal(0.005, 0.01) for p in spot_prices]
    future_df = pd.DataFrame({
        'datetime': dates,
        'open': [p * (1 + np.random.normal(0, 0.005)) for p in future_prices],
        'high': [p * (1 + abs(np.random.normal(0.01, 0.005))) for p in future_prices],
        'low': [p * (1 - abs(np.random.normal(0.01, 0.005))) for p in future_prices],
        'close': future_prices,
        'volume': [random.randint(50000, 200000) for _ in range(len(dates))]
    })
    future_df.set_index('datetime', inplace=True)

    return spot_df, future_df


# 策略实现
class ArbitrageStrategy(bt.Strategy):
    params = dict(
        basis_window=Config.BASIS_WINDOW,
        open_threshold=Config.OPEN_THRESHOLD,
        close_threshold=Config.CLOSE_THRESHOLD,
        max_position=Config.MAX_POSITION,
        stop_loss=Config.STOP_LOSS,
        margin_warning=Config.MARGIN_WARNING
    )

    def __init__(self):
        # 保存数据引用
        self.spot = self.datas[0]
        self.future = self.datas[1]

        # 计算基差 = 期货价格 - 现货价格
        self.basis = self.future.close - self.spot.close

        # 计算基差均值和标准差
        self.basis_mean = bt.indicators.SimpleMovingAverage(self.basis, period=self.p.basis_window)
        self.basis_std = bt.indicators.StandardDeviation(self.basis, period=self.p.basis_window)

        # 计算开仓信号线
        self.upper_band = self.basis_mean + self.p.open_threshold * self.basis_std
        self.lower_band = self.basis_mean - self.p.open_threshold * self.basis_std

        # 状态跟踪
        self.position_size = 0
        self.entry_price = 0
        self.entry_date = None
        self.stop_price = 0
        self.trade_count = 0
        self.win_count = 0
        self.total_profit = 0

    def next(self):
        # 跳过前20天，等待指标计算
        if len(self) < self.p.basis_window:
            return

        # 检查保证金水平
        if self.check_margin():
            self.close_positions()
            return

        # 检查止损条件
        if self.position_size > 0 and self.check_stop_loss():
            self.close_positions()
            return

        # 没有仓位时检查开仓条件
        if self.position_size == 0:
            # 基差超过上轨 - 买现货卖期货
            if self.basis[0] > self.upper_band[0]:
                self.open_positions()

        # 有仓位时检查平仓条件
        elif self.position_size > 0:
            # 基差回归到均值附近 - 平仓
            if abs(self.basis[0] - self.basis_mean[0]) < self.p.close_threshold * self.basis_std[0]:
                self.close_positions()

    def open_positions(self):
        # 计算可开仓手数 (考虑最大持仓限制)
        size = min(self.p.max_position,
                   int(self.broker.getvalue() * 0.5 /
                       (self.spot.close[0] * 10000 +
                        self.future.close[0] * 300 * 0.15)))

        if size > 0:
            # 买现货 (50ETF)
            self.buy(data=self.spot, size=size * 10000)  # 1手=10000份

            # 卖期货 (IH主力合约)
            self.sell(data=self.future, size=size)

            # 更新仓位信息
            self.position_size = size
            self.entry_price = (self.spot.close[0] + self.future.close[0]) / 2
            self.entry_date = self.datetime.date()

            # 设置止损价
            self.stop_price = self.entry_price * (1 - self.p.stop_loss)

            print(
                f'{self.datetime.date()} 开仓: {size}手, 现货价:{self.spot.close[0]:.3f}, 期货价:{self.future.close[0]:.3f}')

    def close_positions(self):
        if self.position_size > 0:
            # 卖现货
            self.sell(data=self.spot, size=self.position_size * 10000)

            # 买平期货
            self.buy(data=self.future, size=self.position_size)

            # 计算持仓收益
            holding_days = (self.datetime.date() - self.entry_date).days
            profit = (self.position_size * 10000 * (self.spot.close[0] - self.spot.close[-1])) + \
                     (self.position_size * 300 * (self.future.close[-1] - self.future.close[0]))

            # 更新交易统计
            self.trade_count += 1
            self.total_profit += profit
            if profit > 0:
                self.win_count += 1

            win_rate = self.win_count / self.trade_count if self.trade_count > 0 else 0

            print(
                f'{self.datetime.date()} 平仓: {self.position_size}手, 持仓:{holding_days}天, 收益:{profit:.2f}, 胜率:{win_rate:.2%}')

            # 重置仓位信息
            self.position_size = 0
            self.entry_price = 0
            self.entry_date = None
            self.stop_price = 0

    def check_margin(self):
        """检查保证金水平"""
        if self.position_size == 0:
            return False

        # 计算当前保证金占用
        margin_used = self.position_size * self.future.close[0] * 300 * 0.15

        # 计算当前账户净值
        net_value = self.broker.getvalue()

        # 保证金使用率超过警戒线
        margin_ratio = margin_used / net_value
        if margin_ratio > self.p.margin_warning:
            print(f"保证金警告: 使用率{margin_ratio:.2%}超过{self.p.margin_warning:.0%}")
            return True

        return False

    def check_stop_loss(self):
        """检查止损条件"""
        if self.position_size == 0:
            return False

        current_price = (self.spot.close[0] + self.future.close[0]) / 2
        return current_price <= self.stop_price

    def stop(self):
        # 回测结束时强制平仓
        if self.position_size > 0:
            self.close_positions()

        # 打印最终结果
        print("\n" + "=" * 50)
        print("回测结果")
        print("=" * 50)
        print(f"初始资金: {Config.INIT_CASH:,.2f}")
        print(f"最终资产: {self.broker.getvalue():,.2f}")
        print(f"净收益: {self.broker.getvalue() - Config.INIT_CASH:,.2f}")
        print(f"收益率: {(self.broker.getvalue() / Config.INIT_CASH - 1) * 100:.2f}%")
        print(f"总交易次数: {self.trade_count}")
        print(f"盈利交易次数: {self.win_count}")
        if self.trade_count > 0:
            print(f"胜率: {self.win_count / self.trade_count:.2%}")
        else:
            print("胜率: 0.00%")
        print(f"总利润: {self.total_profit:.2f}")


# 主运行函数
def run_backtest():
    # 创建回测引擎
    cerebro = bt.Cerebro()

    # 设置初始资金
    cerebro.broker.setcash(Config.INIT_CASH)

    # 加载数据
    spot_data, future_data = create_sample_data()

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
    print('=' * 50)
    print('开始50ETF期现套利回测')
    print('=' * 50)
    print(f'初始资金: {cerebro.broker.getvalue():,.2f}')

    results = cerebro.run()

    print(f'最终资金: {cerebro.broker.getvalue():,.2f}')

    # 打印分析结果
    strat = results[0]

    # 获取分析器结果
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
    print("\n正在生成图表...")
    cerebro.plot(style='candlestick', volume=False, iplot=False)


if __name__ == '__main__':
    run_backtest()