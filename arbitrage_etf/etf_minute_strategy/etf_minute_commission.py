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