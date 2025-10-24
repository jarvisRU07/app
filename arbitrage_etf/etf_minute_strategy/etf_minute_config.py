# etf_minute_config.py - 50ETF分钟级期现套利配置文件
import datetime

class ETFMinuteConfig:
    # 交易参数
    INIT_CASH = 1000000  # 初始资金100万
    STOCK_COMMISSION = 0.0003  # 股票佣金万分之三
    ETF_COMMISSION = 0.0003  # ETF佣金万分之三
    STAMP_TAX = 0.001  # 印花税千分之一
    FUTURE_COMMISSION = 5  # 期货佣金5元/手
    FUTURE_MARGIN = 0.15  # 期货保证金比例15%
    FUTURE_MULTIPLIER = 1000  # 股指期货与ETF单位匹配 (IH合约乘数)
    
    # 白银期现套利参数
    SILVER_COMMISSION = 0.00015  # 白银现货佣金0.015%
    SILVER_FUTURE_COMMISSION = 1.5  # COMEX白银期货佣金$1.50/手
    SILVER_FUTURE_MULTIPLIER = 5000  # 白银期货合约乘数(5000盎司/手)
    SILVER_FUTURE_MARGIN = 0.08  # 白银期货保证金比例8%

    # 策略参数 - 适用于分钟级数据
    BASIS_WINDOW = 120  # 基差计算窗口(120分钟)
    OPEN_THRESHOLD = 2.0  # 开仓阈值(标准差倍数)
    CLOSE_THRESHOLD = 0.5  # 平仓阈值(标准差倍数)
    MAX_POSITION = 10  # 最大持仓手数

    # 风控参数 - 基于实际净收益比例
    STOP_LOSS = 0.05              # 止损比例 (5% 净收益损失时止损)
    TAKE_PROFIT_RATIO = 0.03      # 止盈比例 (3% 净收益时止盈)
    TRAILING_STOP_RATIO = 0.015   # 移动止损比例 (1.5% 净收益回撤时移动止损)
    MAX_DAILY_LOSS = 0.02         # 单日最大亏损比例 (2%)

    # 数据路径
    DATA_PATH = "/Users/lijiawei/Documents/鱼猴/套利/app/arbitrage_etf/上证50ETF&期货1分钟主连"
    ETF_FILE = "上证50ETF未分割.csv"
    FUTURE_FILE = "50股指主连未分割.csv"