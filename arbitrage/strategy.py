# strategy.py - 策略实现
import backtrader as bt
import numpy as np
from config import Config



class ArbitrageStrategy(bt.Strategy):
    params = dict(
        basis_window=20,
        open_threshold=1.5,
        close_threshold=0.5,
        max_position=5,
        stop_loss=0.05,
        margin_warning=0.3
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

    def next(self):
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
        print("\n==================== 回测结果 ====================")
        print(f"初始资金: {Config.INIT_CASH:,.2f}")
        print(f"最终资产: {self.broker.getvalue():,.2f}")
        print(f"净收益: {self.broker.getvalue() - Config.INIT_CASH:,.2f}")
        print(f"收益率: {(self.broker.getvalue() / Config.INIT_CASH - 1) * 100:.2f}%")
        print(f"总交易次数: {self.trade_count}")
        print(f"盈利交易次数: {self.win_count}")
        print(f"胜率: {self.win_count / self.trade_count:.2%}" if self.trade_count > 0 else "胜率: 0.00%")