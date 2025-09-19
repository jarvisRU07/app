# config.py - 配置文件
class Config:
    # 数据参数
    START_DATE = '2024-09-01 00:00:00'
    END_DATE = '2025-09-15 00:00:00'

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