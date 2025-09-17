import time
from collections import defaultdict
import numpy as np
import pandas as pd
import json
import backtrader as bt
from config import REPORT_BACKTEST_SAVE_PATH


def time_decorator(func):
    def wrapper(*args, **kwargs):
        start_ts = time.time()
        result = func(*args, **kwargs)
        end_ts = time.time()
        t = round(end_ts - start_ts, 2)
        print(f"运行结束: 时间{t}s")
        return result
    return wrapper


def order_group(orders):
    all_trades_map = defaultdict(list)
    for order in orders:
        if order.status in [order.Completed]:
            all_trades_map[order.tradeid].append(order)

    return all_trades_map.values()


def get_performance(df, grouped_order, pnl_map):
    hour_returns_distribution = defaultdict(int)
    hour_trades_distribution = defaultdict(int)

    sort_hour = [18, 19, 20, 21, 22, 23, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17]

    time_returns_distribution = {hour: defaultdict(float) for hour in sort_hour}
    time_trades_distribution = {hour: defaultdict(int) for hour in sort_hour}
    duration_list = []

    days_pnl = defaultdict(float)
    month_pnl = defaultdict(float)
    _return = []
    for entry1, entry2, out1, out2 in grouped_order:
        open_time = bt.num2date(entry1.executed.dt)
        close_time = bt.num2date(out2.executed.dt)
        duration = (close_time - open_time).seconds / 60

        pnl = pnl_map[entry1.tradeid]

        time_returns_distribution[open_time.hour][open_time.minute] += pnl
        time_trades_distribution[open_time.hour][open_time.minute] += 1
        duration_list.append(duration)

        _return.append(pnl)
        hour_returns_distribution[str(open_time.hour) + "点"] += pnl
        hour_trades_distribution[str(open_time.hour) + "点"] += 1
        days_pnl[str(close_time.date())] += pnl
        month_pnl[str(close_time.date())[:-2] + "01"] += pnl

    _win_trades = [i for i in _return if i > 0]
    _loss_trades = [i for i in _return if i <= 0]
    _trading_day = len({i.date() for i in list(df.index)})

    durations = np.array(duration_list)
    durations_info = dict(
        durations_sum=durations.sum() if len(durations) > 0 else 0,
        durations_avg=durations.mean() if len(durations) > 0 else 0,
        durations_min=durations.min() if len(durations) > 0 else 0,
        durations_max=durations.max() if len(durations) > 0 else 0,
        durations_median=np.median(durations) if len(durations) > 0 else 0,
        duration_list=duration_list
    )

    performance = {
        "Total net profit": round(sum(_return), 2),
        "Gross profit": round(sum(_win_trades), 2),
        "Gross loss": abs(round(sum(_loss_trades), 2)),
        "Start date": str(df.index[0].date()),
        "End date": str(df.index[-1].date()),
        "Trading day": _trading_day,
        "Total of trades": len(_return),
        "#winning trades": len(_win_trades),
        "#losing trades": len(_loss_trades),
        "Max profit": round(max(_win_trades),2),
        "Max loss": round(min(_loss_trades), 2),
        "Percent profitable": round(len(_win_trades) / len(_return) * 100 if _win_trades else 0, 1),
        "Avg. duration": int(np.array(duration_list).mean()) if duration_list else 0,
        "Avg. trade": str(sum(_return) / len(_return))[:4] if _return else 0,
        "Avg. winning trade": str(sum(_win_trades) / len(_win_trades))[:4] if _win_trades else 0,
        "Avg. losing trade": str(abs(sum(_loss_trades) / len(_loss_trades)))[:4] if _loss_trades else 0,
        "Avg. days PnL": round(sum(_return) / _trading_day, 1),
        "Ratio avg.win / avg.loss": round(float(sum(_win_trades) / len(_win_trades)) / abs(float(sum(_loss_trades) / len(_loss_trades))), 2) if _win_trades and _loss_trades else 0,
        "Frequency day": str(len(_return) / _trading_day)[:3],

        "hour_returns_distribution": hour_returns_distribution,  # 时间收益分布,
        "hour_trades_distribution": hour_trades_distribution,  # 时间交易次数分布

        "time_returns_distribution": [[hour, sorted(data.items(), key=lambda x:x[0])] for hour,data in time_returns_distribution.items()],
        "time_trades_distribution": [[hour, sorted(data.items(), key=lambda x:x[0])] for hour,data in time_trades_distribution.items()],

        "days_pnl": [[_d, _pnl] for _d, _pnl in sorted(days_pnl.items(), key=lambda x:x[0])],
        "month_pnl": [[_d, _pnl] for _d, _pnl in sorted(month_pnl.items(), key=lambda x: x[0])],
        "durations_info": durations_info
    }
    return performance


def export_result_to_json(df, cerebro, bt_result):
    grouped_order = list(order_group(cerebro.broker.orders))
    grouped_order.sort(key=lambda x: x[0].executed.dt)

    pnl_map = {k: v for st in bt_result for k, v in st.analyzers.pnl_analysis.id_pnl_map.items()}

    trades_history = cerebro.runningstrats[0].trades_map

    echarts_positions = []
    pnl_list = []

    for trade_id, trade in trades_history.items():
        entry_spread = trade["price_entry_future"] - trade["price_entry_spot"]
        exit_spread = trade["price_exit_future"] - trade["price_exit_spot"]

        entry_time = trade["time_entry_future"]
        exit_time = trade["time_exit_future"]

        pnl = round(entry_spread - exit_spread, 4)
        echarts_positions.append([
            {
                'coord': [entry_time, entry_spread],
                'name': f'Win +{pnl}' if pnl > 0 else f'Lose {pnl}',
                'itemStyle': {
                    'color': '#3ea869' if pnl > 0 else '#f64e56',
                },
            },
            {'coord': [exit_time, exit_spread], 'PnL': pnl}
        ])
        pnl_list.append(pnl)

    performance = get_performance(df, grouped_order, pnl_map)

    data_json = {
        "positions": echarts_positions,
        "curve": [round(i, 3) for i in np.cumsum(pnl_list).tolist()],
        "performance": performance
    }
    # 将数据保存为JSON文件
    with open(REPORT_BACKTEST_SAVE_PATH, "w") as outfile:
        json.dump(data_json, outfile)


def draw_mult_pnl_curve(back, df):
    if len(back) == 1: return
    plt.figure(figsize=(10, 6))
    all_date = df.index.strftime('%Y-%m-%d').drop_duplicates().tolist()
    for st in back:
        pnl_days = st.analyzers.pnl_analysis.pnl_days
        y_list = np.cumsum([pnl_days.get(date, 0) for date in all_date])
        plt.plot(all_date, y_list, label=st.name)
    plt.legend()
    plt.show()


class PnlAnalysis(bt.Analyzer):
    def __init__(self):
        self.pnl_list = []
        self.pnl_days = defaultdict(float)
        self.id_pnl_map = defaultdict(float)

    def get_analysis(self):
        _pnl_format_list = list(self.id_pnl_map.values())

        _win_trades = [i for i in _pnl_format_list if i > 0]
        _loss_trades = [i for i in _pnl_format_list if i <= 0]

        return {
            "Pnl_list": _pnl_format_list,
            "Total_net_profit": int(sum(_pnl_format_list)),
            "Total_of_trades": len(_pnl_format_list),
            "Percent_profitable": round(len(_win_trades) / len(_pnl_format_list) * 100 if _win_trades else 0, 1),
            "Avg_trade": sum(_pnl_format_list) / len(_pnl_format_list) if _pnl_format_list else 0,
            "Ratio_win_loss": round(float(sum(_win_trades) / len(_win_trades)) / abs(float(sum(_loss_trades) / len(_loss_trades))),2) if _win_trades and _loss_trades else 0,
        }

    def notify_trade(self, trade):
        if trade.isclosed:
            self.pnl_list.append(trade.pnl)
            self.pnl_days[str(trade.data.datetime.datetime().date())] += trade.pnl
            self.id_pnl_map[trade.tradeid] += trade.pnl


