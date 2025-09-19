# etf_final_strategy.py - 50ETF分钟级期现套利最终优化策略
import backtrader as bt
import numpy as np
import pandas as pd
from datetime import datetime, time
from etf_minute_config import ETFMinuteConfig


class ETFFinalStrategy(bt.Strategy):
    params = dict(
        # 策略核心参数（来自参数优化结果）
        basis_window=120,      # 基差计算窗口（分钟）
        open_threshold=2.0,    # 开仓阈值（标准差倍数）
        close_threshold=0.3,   # 平仓阈值（标准差倍数）
        max_position=5,        # 最大持仓手数
        
        # 风险控制参数
        stop_loss=0.02,        # 止损比例2%
        margin_warning=0.3,    # 保证金警戒线30%
        max_daily_loss=0.05    # 单日最大亏损5%
    )

    def __init__(self):
        """初始化策略"""
        # 保存数据引用
        self.etf = self.datas[0]      # 50ETF现货
        self.future = self.datas[1]   # IF期货

        # 计算基差 = 期货价格 - 现货价格 * 合约乘数
        self.basis = self.future.close - self.etf.close * ETFMinuteConfig.FUTURE_MULTIPLIER

        # 计算基差均值和标准差
        self.basis_mean = bt.indicators.SimpleMovingAverage(self.basis, period=self.p.basis_window)
        self.basis_std = bt.indicators.StandardDeviation(self.basis, period=self.p.basis_window)

        # 计算开仓信号线
        self.upper_band = self.basis_mean + self.p.open_threshold * self.basis_std
        self.lower_band = self.basis_mean - self.p.open_threshold * self.basis_std

        # 状态跟踪变量
        self.position_size = 0
        self.entry_price = 0
        self.entry_date = None
        self.stop_price = 0
        self.trade_count = 0
        self.win_count = 0
        self.daily_pnl = 0
        self.prev_value = self.broker.getvalue()
        self.current_day = None

    def next(self):
        """主策略逻辑"""
        # 获取当前日期
        current_day = self.datetime.date()
        
        # 检查是否是新的一天
        if self.current_day != current_day:
            # 新的一天开始，重置日盈亏
            self.current_day = current_day
            self.daily_pnl = 0
            
        # 检查单日最大亏损
        current_value = self.broker.getvalue()
        if self.prev_value > 0:
            daily_return = (current_value - self.prev_value) / self.prev_value
            if daily_return < -self.p.max_daily_loss:
                print(f"{self.datetime.datetime()} 触发单日最大亏损限制: {daily_return:.2%}")
                self.close_positions()
                return

        # 每小时更新一次前一日净值
        if self.datetime.time().minute == 0:
            self.prev_value = self.broker.getvalue()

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
            # 基差超过上轨 - 买现货卖期货 (正基差套利)
            if self.basis[0] > self.upper_band[0]:
                self.open_positions()

        # 有仓位时检查平仓条件
        elif self.position_size > 0:
            # 基差回归到均值附近 - 平仓
            if abs(self.basis[0] - self.basis_mean[0]) < self.p.close_threshold * self.basis_std[0]:
                self.close_positions()

    def open_positions(self):
        """开仓操作"""
        # 计算可开仓手数 (考虑最大持仓限制和资金管理)
        # 50ETF每手10000份，IF期货每手300份指数点
        etf_value_per_lot = self.etf.close[0] * 10000  # 一手ETF价值
        future_value_per_lot = self.future.close[0] * ETFMinuteConfig.FUTURE_MULTIPLIER  # 一手期货价值
        margin_per_lot = future_value_per_lot * ETFMinuteConfig.FUTURE_MARGIN  # 一手期货保证金
        
        # 计算可开仓手数 (不超过最大持仓，且保证金不超过账户净值的70%)
        max_by_margin = int(self.broker.getvalue() * 0.7 / margin_per_lot) if margin_per_lot > 0 else 0
        size = min(self.p.max_position, max_by_margin, 5)  # 限制最大开仓手数为5手

        if size > 0:
            # 买现货 (50ETF)
            self.buy(data=self.etf, size=size * 10000)  # 1手=10000份

            # 卖期货 (IF主力合约)
            self.sell(data=self.future, size=size)

            # 更新仓位信息
            self.position_size = size
            self.entry_price = (self.etf.close[0] + self.future.close[0]) / 2
            self.entry_date = self.datetime.datetime()

            # 设置止损价
            self.stop_price = self.entry_price * (1 - self.p.stop_loss)

            print(
                f'{self.datetime.datetime()} 开仓: {size}手, 现货价:{self.etf.close[0]:.3f}, 期货价:{self.future.close[0]:.3f}')

    def close_positions(self):
        """平仓操作"""
        if self.position_size > 0:
            # 卖现货
            self.sell(data=self.etf, size=self.position_size * 10000)

            # 买平期货
            self.buy(data=self.future, size=self.position_size)

            # 计算持仓时间（分钟）
            if self.entry_date:
                holding_minutes = (self.datetime.datetime() - self.entry_date).total_seconds() / 60
            else:
                holding_minutes = 0
            
            # 计算收益
            # ETF收益 = (卖出价格 - 买入价格) * 数量
            etf_profit = self.position_size * 10000 * (self.etf.close[0] - self.etf.close[-1])
            # 期货收益 = (卖出价格 - 买入价格) * 合约乘数 * 手数
            future_profit = self.position_size * ETFMinuteConfig.FUTURE_MULTIPLIER * (self.future.close[-1] - self.future.close[0])
            profit = etf_profit + future_profit

            # 更新交易统计
            self.trade_count += 1
            if profit > 0:
                self.win_count += 1
                self.daily_pnl += profit

            win_rate = self.win_count / self.trade_count if self.trade_count > 0 else 0

            print(
                f'{self.datetime.datetime()} 平仓: {self.position_size}手, 持仓:{holding_minutes:.0f}分钟, 收益:{profit:.2f}, 胜率:{win_rate:.2%}')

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
        margin_used = self.position_size * self.future.close[0] * ETFMinuteConfig.FUTURE_MULTIPLIER * ETFMinuteConfig.FUTURE_MARGIN

        # 计算当前账户净值
        net_value = self.broker.getvalue()

        # 保证金使用率超过警戒线
        margin_ratio = margin_used / net_value if net_value > 0 else 0
        if margin_ratio > self.p.margin_warning:
            print(f"{self.datetime.datetime()} 保证金警告: 使用率{margin_ratio:.2%}超过{self.p.margin_warning:.0%}")
            return True

        return False

    def check_stop_loss(self):
        """检查止损条件"""
        if self.position_size == 0:
            return False

        current_price = (self.etf.close[0] + self.future.close[0]) / 2
        return current_price <= self.stop_price

    def stop(self):
        """回测结束时的清理工作"""
        # 回测结束时强制平仓
        if self.position_size > 0:
            self.close_positions()

        # 打印最终结果
        end_value = self.broker.getvalue()
        total_return = (end_value / ETFMinuteConfig.INIT_CASH - 1) * 100 if ETFMinuteConfig.INIT_CASH > 0 else 0
        
        # 计算年化收益率（假设252个交易日，每个交易日240分钟）
        annual_return = total_return / (len(self) / (252 * 240)) if len(self) > 0 else 0
        
        print("\n==================== 回测结果 ====================")
        print(f"初始资金: {ETFMinuteConfig.INIT_CASH:,.2f}")
        print(f"最终资产: {end_value:,.2f}")
        print(f"净收益: {end_value - ETFMinuteConfig.INIT_CASH:,.2f}")
        print(f"总收益率: {total_return:.2f}%")
        print(f"年化收益率: {annual_return:.2f}%")
        print(f"总交易次数: {self.trade_count}")
        print(f"盈利交易次数: {self.win_count}")
        print(f"胜率: {self.win_count / self.trade_count:.2%}" if self.trade_count > 0 else "胜率: 0.00%")