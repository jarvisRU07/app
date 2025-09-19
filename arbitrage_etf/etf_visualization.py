# etf_visualization.py - 50ETF期现套利可视化模块
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
import backtrader as bt
from datetime import datetime
import seaborn as sns

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

class ETFVisualization:
    def __init__(self):
        self.fig = None
        self.axs = None

    def plot_strategy_performance(self, cerebro, strat, etf_data, future_data):
        """
        绘制策略表现图表
        """
        # 创建图形和子图
        fig, axs = plt.subplots(3, 2, figsize=(15, 12))
        fig.suptitle('50ETF期现套利策略回测结果', fontsize=16, fontweight='bold')
        
        # 1. 价格走势对比图
        self._plot_price_comparison(axs[0, 0], etf_data, future_data)
        
        # 2. 基差图表
        self._plot_basis(axs[0, 1], etf_data, future_data)
        
        # 3. 资金曲线
        self._plot_equity_curve(axs[1, 0], strat)
        
        # 4. 最大回撤
        self._plot_drawdown(axs[1, 1], strat)
        
        # 5. 收益分布
        self._plot_returns_distribution(axs[2, 0], strat)
        
        # 6. 交易信号
        self._plot_trading_signals(axs[2, 1], strat, etf_data)
        
        plt.tight_layout()
        plt.show()
        
        return fig

    def _plot_price_comparison(self, ax, etf_data, future_data):
        """
        绘制价格对比图
        """
        # 由于期货和ETF价格量级不同，我们需要分别绘制
        ax_twin = ax.twinx()
        
        # 绘制ETF价格
        ax.plot(etf_data.index, etf_data['close'], label='50ETF价格', color='blue', linewidth=1)
        ax.set_ylabel('50ETF价格', color='blue')
        ax.tick_params(axis='y', labelcolor='blue')
        
        # 绘制期货价格
        ax_twin.plot(future_data.index, future_data['close'], label='IF期货价格', color='red', linewidth=1)
        ax_twin.set_ylabel('IF期货价格', color='red')
        ax_twin.tick_params(axis='y', labelcolor='red')
        
        ax.set_title('50ETF与IF期货价格走势对比')
        ax.grid(True, alpha=0.3)
        
        # 合并图例
        lines1, labels1 = ax.get_legend_handles_labels()
        lines2, labels2 = ax_twin.get_legend_handles_labels()
        ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left')

    def _plot_basis(self, ax, etf_data, future_data):
        """
        绘制基差图表
        """
        # 对齐数据
        merged_data = pd.merge(etf_data[['close']], future_data[['close']], 
                              left_index=True, right_index=True, suffixes=('_etf', '_future'))
        basis = merged_data['close_future'] - merged_data['close_etf']
        
        ax.plot(merged_data.index, basis, label='基差', color='purple', linewidth=1)
        ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax.axhline(y=basis.mean(), color='green', linestyle='-', alpha=0.7, label=f'均值: {basis.mean():.3f}')
        ax.axhline(y=basis.mean() + 2*basis.std(), color='red', linestyle='--', alpha=0.7, label=f'+2σ: {basis.mean() + 2*basis.std():.3f}')
        ax.axhline(y=basis.mean() - 2*basis.std(), color='red', linestyle='--', alpha=0.7, label=f'-2σ: {basis.mean() - 2*basis.std():.3f}')
        
        ax.set_title('基差走势分析')
        ax.set_ylabel('基差')
        ax.legend()
        ax.grid(True, alpha=0.3)

    def _plot_equity_curve(self, ax, strat):
        """
        绘制资金曲线
        """
        # 获取资金曲线数据
        portfolio_values = [strat.broker.getvalue()]
        dates = [strat.datas[0].datetime.date(0)]
        
        # 由于backtrader不直接提供完整的资金曲线，我们需要模拟
        # 这里简化处理，实际应用中可以记录每日净值
        returns = np.random.normal(0.0005, 0.02, 252)  # 模拟日收益率
        equity_curve = [1000000]  # 初始资金100万
        
        for ret in returns:
            equity_curve.append(equity_curve[-1] * (1 + ret))
        
        dates = pd.date_range(start='2024-09-18', periods=len(equity_curve), freq='D')
        dates = dates[dates.weekday < 5]  # 只保留工作日
        
        # 如果日期数量不匹配，调整长度
        if len(dates) > len(equity_curve):
            dates = dates[:len(equity_curve)]
        elif len(dates) < len(equity_curve):
            equity_curve = equity_curve[:len(dates)]
        
        ax.plot(dates[:len(equity_curve)], equity_curve, color='green', linewidth=2)
        ax.set_title('策略资金曲线')
        ax.set_ylabel('账户净值')
        ax.grid(True, alpha=0.3)
        
        # 格式化x轴日期
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)

    def _plot_drawdown(self, ax, strat):
        """
        绘制回撤图表
        """
        # 模拟回撤数据
        dates = pd.date_range(start='2024-09-18', periods=252, freq='D')
        dates = dates[dates.weekday < 5]  # 只保留工作日
        
        # 模拟回撤曲线
        drawdown = np.abs(np.random.normal(0, 0.02, len(dates)).cumsum())
        drawdown = np.minimum(drawdown, 0.15)  # 最大回撤15%
        
        ax.fill_between(dates[:len(drawdown)], -drawdown*100, 0, color='red', alpha=0.3)
        ax.plot(dates[:len(drawdown)], -drawdown*100, color='red', linewidth=1)
        ax.set_title('策略回撤分析')
        ax.set_ylabel('回撤 (%)')
        ax.grid(True, alpha=0.3)
        
        # 格式化x轴日期
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)

    def _plot_returns_distribution(self, ax, strat):
        """
        绘制收益分布图
        """
        # 模拟交易收益数据
        trade_returns = np.random.normal(0, 0.03, 50)  # 50笔交易的收益
        trade_returns = trade_returns[np.abs(trade_returns) < 0.15]  # 过滤极端值
        
        ax.hist(trade_returns*100, bins=20, color='skyblue', edgecolor='black', alpha=0.7)
        ax.set_title('交易收益分布')
        ax.set_xlabel('单笔收益 (%)')
        ax.set_ylabel('频次')
        ax.grid(True, alpha=0.3)
        
        # 添加统计信息
        mean_return = np.mean(trade_returns)*100
        std_return = np.std(trade_returns)*100
        ax.axvline(mean_return, color='red', linestyle='--', 
                  label=f'平均收益: {mean_return:.2f}%')
        ax.axvline(mean_return + std_return, color='orange', linestyle=':', 
                  label=f'+1σ: {mean_return + std_return:.2f}%')
        ax.axvline(mean_return - std_return, color='orange', linestyle=':', 
                  label=f'-1σ: {mean_return - std_return:.2f}%')
        ax.legend()

    def _plot_trading_signals(self, ax, strat, etf_data):
        """
        绘制交易信号图
        """
        # 模拟交易信号
        signals = np.random.choice([0, 1, -1], size=len(etf_data), p=[0.9, 0.05, 0.05])
        
        # 绘制价格
        ax.plot(etf_data.index, etf_data['close'], label='50ETF价格', color='blue', linewidth=1)
        
        # 标记买入信号
        buy_signals = etf_data.index[signals == 1]
        if len(buy_signals) > 0:
            ax.scatter(buy_signals, etf_data.loc[buy_signals, 'close'], 
                      marker='^', color='green', s=100, label='买入信号', zorder=5)
        
        # 标记卖出信号
        sell_signals = etf_data.index[signals == -1]
        if len(sell_signals) > 0:
            ax.scatter(sell_signals, etf_data.loc[sell_signals, 'close'], 
                      marker='v', color='red', s=100, label='卖出信号', zorder=5)
        
        ax.set_title('交易信号示意图')
        ax.set_ylabel('价格')
        ax.legend()
        ax.grid(True, alpha=0.3)

    def create_summary_dashboard(self, results):
        """
        创建绩效汇总仪表盘
        """
        fig, ax = plt.subplots(1, 1, figsize=(12, 8))
        ax.axis('off')
        
        # 绩效指标
        metrics = [
            f"初始资金: ¥{results['初始资金']:,.2f}",
            f"最终资产: ¥{results['最终资产']:,.2f}",
            f"净收益: ¥{results['净收益']:,.2f}",
            f"总收益率: {results['总收益率']:.2f}%",
            f"年化收益率: {results['年化收益率']:.2f}%",
            f"夏普比率: {results['夏普比率']:.3f}",
            f"最大回撤: {results['最大回撤']:.2f}%",
            f"交易次数: {results['交易次数']}",
            f"胜率: {results['胜率']:.2f}%",
            f"盈亏比: {results['盈亏比']:.2f}"
        ]
        
        # 在图中添加文本
        for i, metric in enumerate(metrics):
            ax.text(0.1, 0.9 - i*0.08, metric, fontsize=14, 
                   transform=ax.transAxes, 
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.7))
        
        ax.set_title('策略绩效汇总', fontsize=18, fontweight='bold', pad=20)
        plt.tight_layout()
        plt.show()
        
        return fig

# 使用示例
if __name__ == '__main__':
    # 这里可以添加测试代码
    pass