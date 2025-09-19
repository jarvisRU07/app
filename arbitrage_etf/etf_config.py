# etf_config.py - 50ETF期现套利配置文件
import datetime

class ETFConfig:
    # 数据参数 - 回测近一年数据
    START_DATE = (datetime.datetime.now() - datetime.timedelta(days=365)).strftime('%Y-%m-%d')
    END_DATE = datetime.datetime.now().strftime('%Y-%m-%d')

    # 交易参数
    INIT_CASH = 1000000  # 初始资金100万
    STOCK_COMMISSION = 0.0003  # 股票佣金万分之三
    ETF_COMMISSION = 0.0003  # ETF佣金万分之三
    STAMP_TAX = 0.001  # 印花税千分之一
    FUTURE_COMMISSION = 5  # 期货佣金5元/手
    FUTURE_MARGIN = 0.15  # 期货保证金比例15%
    FUTURE_MULTIPLIER = 300  # 股指期货合约乘数 (IF合约乘数)

    # 策略参数
    BASIS_WINDOW = 20  # 基差计算窗口
    OPEN_THRESHOLD = 2.0  # 开仓阈值(标准差倍数)
    CLOSE_THRESHOLD = 0.5  # 平仓阈值(标准差倍数)
    MAX_POSITION = 10  # 最大持仓手数

    # 风控参数
    STOP_LOSS = 0.05  # 止损比例5%
    MARGIN_WARNING = 0.3  # 保证金警戒线30%
    MAX_DAILY_LOSS = 0.02  # 单日最大亏损2%