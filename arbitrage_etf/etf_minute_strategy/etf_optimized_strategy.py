# etf_optimized_strategy.py - 50ETF分钟级期现套利优化策略实现
import backtrader as bt
import numpy as np
import pandas as pd
from etf_minute_config import ETFMinuteConfig


class ETFOptimizedArbitrageStrategy(bt.Strategy):
    params = dict(
        # 基础参数
        basis_window=ETFMinuteConfig.BASIS_WINDOW,          # 基差计算窗口
        open_threshold=ETFMinuteConfig.OPEN_THRESHOLD,      # 开仓阈值(标准差倍数)
        close_threshold=ETFMinuteConfig.CLOSE_THRESHOLD,    # 平仓阈值(标准差倍数)
        max_position=ETFMinuteConfig.MAX_POSITION,          # 最大持仓手数
        
        # 优化参数
        trailing_stop_ratio=0.015,     # 移动止损比例 (1.5%)
        profit_take_ratio=0.03,        # 止盈比例 (3%)
        min_basis_diff=0.05,           # 最小基差开仓阈值
        cooldown_period=30,            # 冷却期(分钟)，避免频繁交易
        position_sizing_method='kelly', # 仓位管理方法: fixed, kelly, volatility
        risk_factor=0.02,              # 风险因子(用于凯利公式)
        
        # 风控参数
        stop_loss=ETFMinuteConfig.STOP_LOSS,             # 固定止损比例
        margin_warning=ETFMinuteConfig.MARGIN_WARNING,   # 保证金警戒线
        max_daily_loss=ETFMinuteConfig.MAX_DAILY_LOSS,   # 单日最大亏损
        max_drawdown=0.10,             # 最大回撤限制 (10%)
        
        # 动态风控参数
        volatility_multiplier=1.5,     # 波动率调整系数
        max_position_by_volatility=0.02,  # 基于波动率的最大仓位比例
        
        # 时间参数
        start_time=(9, 30),            # 交易开始时间 (9:30)
        end_time=(14, 50)              # 交易结束时间 (14:50)
    )

    def __init__(self):
        # 保存数据引用
        self.etf = self.datas[0]      # 50ETF现货
        self.future = self.datas[1]   # IF期货

        # 计算基差 = 期货价格 - 现货价格
        self.basis = self.future.close - self.etf.close

        # 计算基差均值和标准差
        self.basis_mean = bt.indicators.SimpleMovingAverage(self.basis, period=self.p.basis_window)
        self.basis_std = bt.indicators.StandardDeviation(self.basis, period=self.p.basis_window)

        # 计算开仓信号线
        self.upper_band = self.basis_mean + self.p.open_threshold * self.basis_std
        self.lower_band = self.basis_mean - self.p.open_threshold * self.basis_std

        # 计算波动率指标用于仓位管理
        self.etf_returns = bt.indicators.PercentChange(self.etf.close, period=1)
        self.etf_volatility = bt.indicators.StandardDeviation(self.etf_returns, period=20)
        
        # 计算期货波动率
        self.future_returns = bt.indicators.PercentChange(self.future.close, period=1)
        self.future_volatility = bt.indicators.StandardDeviation(self.future_returns, period=20)
        
        # 基差波动率
        self.basis_returns = bt.indicators.PercentChange(self.basis, period=1)
        self.basis_volatility = bt.indicators.StandardDeviation(self.basis_returns, period=20)

        # 状态跟踪
        self.position_size = 0
        self.entry_price = 0
        self.entry_date = None
        self.stop_price = 0
        self.take_profit_price = 0
        self.trade_count = 0
        self.win_count = 0
        self.daily_pnl = 0
        self.prev_value = self.broker.getvalue()

        # 用于计算日收益率
        self.start_value = self.broker.getvalue()
        
        # 跟踪每日最大亏损
        self.current_day = None
        self.day_pnl = 0
        
        # 交易冷却期控制
        self.last_trade_time = None
        self.cooldown_active = False
        
        # 资金曲线记录
        self._value_history = [self.broker.getvalue()]
        self._date_history = []  # 初始化为空列表，在next中添加数据
        
        # 回撤跟踪
        self.max_value = self.broker.getvalue()
        self.current_drawdown = 0

    def next(self):
        # 记录资金曲线
        self._value_history.append(self.broker.getvalue())
        try:
            self._date_history.append(self.datetime.date(0))
        except:
            # 如果无法获取日期，使用当前索引作为替代
            self._date_history.append(len(self._date_history))
        
        # 更新最大净值和当前回撤
        if self.broker.getvalue() > self.max_value:
            self.max_value = self.broker.getvalue()
        self.current_drawdown = (self.broker.getvalue() - self.max_value) / self.max_value
        
        # 获取当前日期和时间
        current_day = self.datetime.date()
        current_time = self.datetime.time()
        
        # 检查是否是新的一天
        if self.current_day != current_day:
            # 新的一天开始，重置日盈亏
            self.current_day = current_day
            self.day_pnl = 0
            
        # 检查交易时间
        if not self._is_trading_time(current_time):
            # 非交易时间平仓
            if self.position_size > 0:
                self.close_positions()
            return
            
        # 更新冷却期状态
        if self.cooldown_active and self.last_trade_time:
            minutes_since_last_trade = (self.datetime.datetime() - self.last_trade_time).total_seconds() / 60
            if minutes_since_last_trade >= self.p.cooldown_period:
                self.cooldown_active = False
        
        # 检查单日最大亏损
        current_value = self.broker.getvalue()
        if self.prev_value > 0:
            daily_return = (current_value - self.prev_value) / self.prev_value
            if daily_return < -self.p.max_daily_loss:
                print(f"{self.datetime.datetime()} 触发单日最大亏损限制: {daily_return:.2%}")
                self.close_positions()
                return

        # 更新前一日净值 (每小时更新一次以避免频繁计算)
        if self.datetime.time().minute == 0:
            self.prev_value = self.broker.getvalue()

        # 检查保证金水平
        if self.check_margin():
            self.close_positions()
            return
            
        # 检查最大回撤
        if self.current_drawdown < -self.p.max_drawdown:
            print(f"{self.datetime.datetime()} 触发最大回撤限制: {self.current_drawdown:.2%}")
            self.close_positions()
            return

        # 检查市场异常波动
        if self._check_market_volatility():
            print(f"{self.datetime.datetime()} 检测到市场异常波动，暂停交易")
            return

        # 检查止损条件
        if self.position_size > 0 and self.check_stop_loss():
            self.close_positions()
            return
            
        # 检查止盈条件
        if self.position_size > 0 and self.check_take_profit():
            self.close_positions()
            return

        # 没有仓位时检查开仓条件
        if self.position_size == 0 and not self.cooldown_active:
            # 基差超过上轨 - 买现货卖期货 (正基差套利)
            if (self.basis[0] > self.upper_band[0] and 
                abs(self.basis[0]) > self.p.min_basis_diff):
                self.open_positions()
                
            # 基差低于下轨 - 卖现货买期货 (负基差套利)
            elif (self.basis[0] < self.lower_band[0] and 
                  abs(self.basis[0]) > self.p.min_basis_diff):
                self.open_positions(reverse=True)

        # 有仓位时检查平仓条件
        elif self.position_size > 0:
            # 基差回归到均值附近 - 平仓
            if abs(self.basis[0] - self.basis_mean[0]) < self.p.close_threshold * self.basis_std[0]:
                self.close_positions()

    def _is_trading_time(self, current_time):
        """检查是否在交易时间内"""
        hour, minute = current_time.hour, current_time.minute
        start_hour, start_minute = self.p.start_time
        end_hour, end_minute = self.p.end_time
        
        current_minutes = hour * 60 + minute
        start_minutes = start_hour * 60 + start_minute
        end_minutes = end_hour * 60 + end_minute
        
        return start_minutes <= current_minutes <= end_minutes

    def _check_market_volatility(self):
        """检查市场异常波动"""
        # 检查ETF波动率是否异常
        if len(self.etf_volatility) > 0 and self.etf_volatility[0] > 0.02:  # 2%的波动率阈值
            return True
            
        # 检查期货波动率是否异常
        if len(self.future_volatility) > 0 and self.future_volatility[0] > 0.02:
            return True
            
        # 检查基差波动率是否异常
        if len(self.basis_volatility) > 0 and self.basis_volatility[0] > 0.01:  # 1%的基差波动率阈值
            return True
            
        return False

    def open_positions(self, reverse=False):
        """开仓函数"""
        # 计算可开仓手数 (根据仓位管理方法)
        size = self._calculate_position_size(reverse)
        
        if size > 0:
            if not reverse:
                # 正向套利: 买现货卖期货
                # 买现货 (50ETF)
                self.buy(data=self.etf, size=size * 10000)  # 1手=10000份

                # 卖期货 (IF主力合约)
                self.sell(data=self.future, size=size)
                
                print(f'{self.datetime.datetime()} 开仓(正向): {size}手, 现货价:{self.etf.close[0]:.3f}, 期货价:{self.future.close[0]:.3f}, 基差:{self.basis[0]:.3f}')
            else:
                # 反向套利: 卖现货买期货
                # 卖现货 (50ETF)
                self.sell(data=self.etf, size=size * 10000)  # 1手=10000份

                # 买期货 (IF主力合约)
                self.buy(data=self.future, size=size)
                
                print(f'{self.datetime.datetime()} 开仓(反向): {size}手, 现货价:{self.etf.close[0]:.3f}, 期货价:{self.future.close[0]:.3f}, 基差:{self.basis[0]:.3f}')

            # 更新仓位信息
            self.position_size = size
            self.entry_price = (self.etf.close[0] + self.future.close[0]) / 2
            self.entry_date = self.datetime.datetime()
            
            # 设置止损和止盈价格
            if not reverse:
                # 正向套利止损
                self.stop_price = self.entry_price * (1 - self.p.stop_loss)
                # 正向套利止盈
                self.take_profit_price = self.entry_price * (1 + self.p.profit_take_ratio)
            else:
                # 反向套利止损
                self.stop_price = self.entry_price * (1 + self.p.stop_loss)
                # 反向套利止盈
                self.take_profit_price = self.entry_price * (1 - self.p.profit_take_ratio)

            # 启动冷却期
            self.last_trade_time = self.datetime.datetime()
            self.cooldown_active = True

    def _calculate_position_size(self, reverse=False):
        """计算仓位大小"""
        # 50ETF每手10000份，IF期货每手300份指数点
        etf_value_per_lot = self.etf.close[0] * 10000  # 一手ETF价值
        future_value_per_lot = self.future.close[0] * ETFMinuteConfig.FUTURE_MULTIPLIER  # 一手期货价值
        margin_per_lot = future_value_per_lot * ETFMinuteConfig.FUTURE_MARGIN  # 一手期货保证金
        
        # 基于波动率调整的最大仓位
        if len(self.basis_volatility) > 0 and self.basis_volatility[0] > 0:
            volatility_adjusted_max_position = int(
                (self.p.max_position_by_volatility * self.broker.getvalue()) / 
                (future_value_per_lot * self.basis_volatility[0] * self.p.volatility_multiplier)
            )
            max_position = min(self.p.max_position, volatility_adjusted_max_position)
        else:
            max_position = self.p.max_position
        
        # 计算可开仓手数 (不超过最大持仓，且保证金不超过账户净值的70%)
        max_by_margin = int(self.broker.getvalue() * 0.7 / margin_per_lot) if margin_per_lot > 0 else 0
        max_size = min(max_position, max_by_margin, 5)  # 限制最大开仓手数为5手
        
        if max_size <= 0:
            return 0
            
        # 根据仓位管理方法调整仓位
        if self.p.position_sizing_method == 'fixed':
            # 固定仓位
            return max_size
        elif self.p.position_sizing_method == 'kelly':
            # 凯利公式仓位管理
            win_rate = self.win_count / self.trade_count if self.trade_count > 0 else 0.5
            # 简化的凯利公式 (实际应用中应使用更精确的计算)
            kelly_fraction = max(0, min(1, win_rate - (1 - win_rate) / 1.5))  # 假设盈亏比为1.5
            return max(1, int(max_size * kelly_fraction))
        elif self.p.position_sizing_method == 'volatility':
            # 波动率调整仓位
            if len(self.etf_volatility) > 0 and self.etf_volatility[0] > 0:
                vol_adjustment = min(1, self.p.risk_factor / self.etf_volatility[0])
                return max(1, int(max_size * vol_adjustment))
            else:
                return max_size
        else:
            return max_size

    def close_positions(self):
        """平仓函数"""
        if self.position_size > 0:
            # 获取当前持仓
            etf_position = self.getposition(self.etf)
            future_position = self.getposition(self.future)
            
            # 平仓操作
            if etf_position.size > 0:  # 有多头ETF持仓
                self.sell(data=self.etf, size=etf_position.size)
            elif etf_position.size < 0:  # 有空头ETF持仓
                self.buy(data=self.etf, size=abs(etf_position.size))
                
            if future_position.size > 0:  # 有多头期货持仓
                self.sell(data=self.future, size=future_position.size)
            elif future_position.size < 0:  # 有空头期货持仓
                self.buy(data=self.future, size=abs(future_position.size))

            # 计算持仓收益
            # 计算持仓分钟数
            if self.entry_date:
                holding_minutes = (self.datetime.datetime() - self.entry_date).total_seconds() / 60
            else:
                holding_minutes = 0
                
            # 计算收益
            current_value = self.broker.getvalue()
            profit = current_value - self.prev_value

            # 更新交易统计
            self.trade_count += 1
            if profit > 0:
                self.win_count += 1

            win_rate = self.win_count / self.trade_count if self.trade_count > 0 else 0

            print(f'{self.datetime.datetime()} 平仓: {self.position_size}手, 持仓:{holding_minutes:.0f}分钟, 收益:{profit:.2f}, 胜率:{win_rate:.2%}')

            # 重置仓位信息
            self.position_size = 0
            self.entry_price = 0
            self.entry_date = None
            self.stop_price = 0
            self.take_profit_price = 0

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
        # 移动止损逻辑
        if hasattr(self, '_highest_price') and self._highest_price:
            trailing_stop = self._highest_price * (1 - self.p.trailing_stop_ratio)
            return current_price <= trailing_stop
        else:
            return current_price <= self.stop_price

    def check_take_profit(self):
        """检查止盈条件"""
        if self.position_size == 0:
            return False

        current_price = (self.etf.close[0] + self.future.close[0]) / 2
        return current_price >= self.take_profit_price

    def stop(self):
        """回测结束时的处理"""
        # 回测结束时强制平仓
        if self.position_size > 0:
            self.close_positions()

        # 打印最终结果
        end_value = self.broker.getvalue()
        total_return = (end_value / self.start_value - 1) * 100 if self.start_value > 0 else 0
        annual_return = total_return / (len(self) / (252 * 240)) if len(self) > 0 else 0  # 分钟级数据年化
        
        print("\n==================== 回测结果 ====================")
        print(f"初始资金: {ETFMinuteConfig.INIT_CASH:,.2f}")
        print(f"最终资产: {end_value:,.2f}")
        print(f"净收益: {end_value - ETFMinuteConfig.INIT_CASH:,.2f}")
        print(f"总收益率: {total_return:.2f}%")
        print(f"年化收益率: {annual_return:.2f}%")
        print(f"总交易次数: {self.trade_count}")
        print(f"盈利交易次数: {self.win_count}")
        print(f"胜率: {self.win_count / self.trade_count:.2%}" if self.trade_count > 0 else "胜率: 0.00%")