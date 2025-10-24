# etf_minute_commission.py - 50ETF分钟级期现套利自定义佣金类
import backtrader as bt

class ETFCommission(bt.CommInfoBase):
    params = (
        ('commission', 0.0003),  # 0.03% 佣金
        ('stampduty', 0.001),    # 0.1% 印花税（仅卖出时收取）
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
        ('mult', 300),      # 合约乘数
        ('margin', 0.15),   # 保证金比例
    )

    def _getcommission(self, size, price, pseudoexec):
        # 期货佣金按手数计算
        commission = abs(size) * self.p.commission
        return commission

    def get_commission(self, size, price, pseudoexec):
        return self._getcommission(size, price, pseudoexec)

    def get_margin(self, price):
        return price * self.p.mult * self.p.margin

class SilverSpotCommission(bt.CommInfoBase):
    """LBMA白银现货佣金类 - 通常佣金较低，约为0.01% - 0.02%"""
    params = (
        ('commission', 0.00015),  # 0.015% 佣金
        ('stampduty', 0),        # 现货无印花税
    )

    def _getcommission(self, size, price, pseudoexec):
        # 计算佣金 (按成交金额的0.015%计算)
        commission = abs(size) * price * self.p.commission
        return commission

    def _getstampduty(self, size, price, pseudoexec):
        # 现货无印花税
        return 0

    def get_commission(self, size, price, pseudoexec):
        commission = self._getcommission(size, price, pseudoexec)
        stampduty = self._getstampduty(size, price, pseudoexec)
        return commission + stampduty

class SilverFutureCommission(bt.CommInfoBase):
    """COMEX白银期货佣金类 - 标准普尔迷你白银期货佣金约为$1.50/手"""
    params = (
        ('commission', 1.5),  # $1.50/手
        ('mult', 5000),       # 白银期货合约乘数 (5000盎司/手)
        ('margin', 0.08),     # 保证金比例
    )

    def _getcommission(self, size, price, pseudoexec):
        # 期货佣金按手数计算
        commission = abs(size) * self.p.commission
        return commission

    def get_commission(self, size, price, pseudoexec):
        return self._getcommission(size, price, pseudoexec)

    def get_margin(self, price):
        return price * self.p.mult * self.p.margin
