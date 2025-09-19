# etf_optimized_optimization.py - 50ETF分钟级期现套利优化参数优化模块
import backtrader as bt
import pandas as pd
import numpy as np
from etf_minute_config import ETFMinuteConfig
from etf_minute_data_loader import ETFMinuteDataLoader
from etf_optimized_strategy import ETFOptimizedArbitrageStrategy
from etf_minute_commission import ETFCommission, FutureCommission

class ETFOptimizedOptimization:
    def __init__(self):
        self.data_loader = ETFMinuteDataLoader()
        
    def load_data(self):
        \"\"\"加载数据\"\"\"
        try:
            # 加载并合并数据
            etf_data, future_data, merged_data = self.data_loader.load_and_merge_data()
            print("使用真实分钟级数据进行参数优化")
            
            # 由于数据量很大，我们只取最近一段时间的数据进行测试
            # 取最近14天的数据进行回测
            end_date = merged_data.index.max()
            start_date = end_date - pd.Timedelta(days=14)
            
            # 过滤数据
            merged_data = merged_data[start_date:end_date]
            
            # 分离数据
            etf_columns = [col for col in merged_data.columns if col.endswith('_etf')]
            future_columns = [col for col in merged_data.columns if col.endswith('_future')]
            
            etf_data = merged_data[etf_columns]
            future_data = merged_data[future_columns]
            
            # 重命名列（去掉后缀）
            etf_data.columns = [col.replace('_etf', '') for col in etf_data.columns]
            future_data.columns = [col.replace('_future', '') for col in future_data.columns]
            
            print(f"使用数据时间范围: {start_date} 到 {end_date}")
            print(f"ETF数据量: {len(etf_data)}, 期货数据量: {len(future_data)}")
            
            return etf_data, future_data
        except Exception as e:
            print(f"数据加载失败: {e}")
            raise e
    
    def optimize_parameters(self, etf_data, future_data):
        \"\"\"参数优化\"\"\"
        # 定义参数范围
        param_ranges = {
            'basis_window': [60, 120, 180],  # 基差窗口
            'open_threshold': [1.5, 2.0, 2.5],  # 开仓阈值
            'close_threshold': [0.3, 0.5, 0.8],  # 平仓阈值
            'max_position': [3, 5, 7],  # 最大持仓手数
            'stop_loss': [0.015, 0.02, 0.025],  # 止损比例
            'profit_take_ratio': [0.02, 0.03, 0.04]  # 止盈比例
        }
        
        # 存储结果
        results = []
        
        total_combinations = (
            len(param_ranges['basis_window']) *
            len(param_ranges['open_threshold']) *
            len(param_ranges['close_threshold']) *
            len(param_ranges['max_position']) *
            len(param_ranges['stop_loss']) *
            len(param_ranges['profit_take_ratio'])
        )
        
        print(f"开始参数优化，共 {total_combinations} 种参数组合")
        
        count = 0
        best_return = -np.inf
        best_params = None
        best_sharpe = -np.inf
        
        # 网格搜索
        for basis_window in param_ranges['basis_window']:
            for open_threshold in param_ranges['open_threshold']:
                for close_threshold in param_ranges['close_threshold']:
                    for max_position in param_ranges['max_position']:
                        for stop_loss in param_ranges['stop_loss']:
                            for profit_take_ratio in param_ranges['profit_take_ratio']:
                                count += 1
                                if count % 10 == 0:  # 每10次打印一次进度
                                    print(f"测试参数组合 {count}/{total_combinations}")
                                
                                # 创建回测引擎
                                cerebro = bt.Cerebro()
                                cerebro.broker.setcash(ETFMinuteConfig.INIT_CASH)
                                
                                # 添加数据
                                etf_feed = bt.feeds.PandasData(dataname=etf_data)
                                future_feed = bt.feeds.PandasData(dataname=future_data)
                                cerebro.adddata(etf_feed, name='50ETF')
                                cerebro.adddata(future_feed, name='IF')
                                
                                # 添加佣金
                                etf_comm = ETFCommission()
                                future_comm = FutureCommission()
                                cerebro.broker.addcommissioninfo(etf_comm, name='50ETF')
                                cerebro.broker.addcommissioninfo(future_comm, name='IF')
                                
                                # 添加策略
                                cerebro.addstrategy(
                                    ETFOptimizedArbitrageStrategy,
                                    basis_window=basis_window,
                                    open_threshold=open_threshold,
                                    close_threshold=close_threshold,
                                    max_position=max_position,
                                    stop_loss=stop_loss,
                                    profit_take_ratio=profit_take_ratio
                                )
                                
                                # 添加分析器
                                cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
                                cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
                                cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
                                cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
                                
                                # 运行回测
                                try:
                                    results_list = cerebro.run()
                                    strat = results_list[0]
                                    
                                    # 计算收益率
                                    final_value = cerebro.broker.getvalue()
                                    total_return = (final_value / ETFMinuteConfig.INIT_CASH - 1) * 100
                                    
                                    # 获取夏普比率
                                    try:
                                        sharpe_ratio = strat.analyzers.sharpe.get_analysis().get('sharperatio', 0)
                                    except:
                                        sharpe_ratio = 0
                                    
                                    # 获取最大回撤
                                    try:
                                        max_drawdown = strat.analyzers.drawdown.get_analysis().max.drawdown
                                    except:
                                        max_drawdown = 0
                                    
                                    # 获取交易次数
                                    try:
                                        trades = strat.analyzers.trades.get_analysis()
                                        trade_count = trades.total.total
                                    except:
                                        trade_count = 0
                                    
                                    # 保存结果
                                    result = {
                                        'basis_window': basis_window,
                                        'open_threshold': open_threshold,
                                        'close_threshold': close_threshold,
                                        'max_position': max_position,
                                        'stop_loss': stop_loss,
                                        'profit_take_ratio': profit_take_ratio,
                                        'total_return': total_return,
                                        'sharpe_ratio': sharpe_ratio,
                                        'max_drawdown': max_drawdown,
                                        'final_value': final_value,
                                        'trade_count': trade_count
                                    }
                                    results.append(result)
                                    
                                    # 更新最佳参数 (以夏普比率为主，收益率为辅)
                                    if sharpe_ratio > best_sharpe or (sharpe_ratio == best_sharpe and total_return > best_return):
                                        best_return = total_return
                                        best_sharpe = sharpe_ratio
                                        best_params = result.copy()
                                        
                                    # print(f"参数: {result}, 收益率: {total_return:.2f}%")
                                    
                                except Exception as e:
                                    print(f"参数组合测试失败: {e}")
                                    continue
        
        # 排序结果
        results.sort(key=lambda x: x['sharpe_ratio'], reverse=True)
        
        return results, best_params
    
    def print_optimization_results(self, results, best_params):
        \"\"\"打印优化结果\"\"\"
        print("\n==================== 参数优化结果 ====================")
        print("最佳参数组合:")
        for param, value in best_params.items():
            print(f"  {param}: {value}")
            
        print(f"\n前10个最佳参数组合:")
        for i, result in enumerate(results[:10]):
            print(f"{i+1:2d}. 夏普比率: {result['sharpe_ratio']:6.3f}, "
                  f"收益率: {result['total_return']:6.2f}%, "
                  f"最大回撤: {result['max_drawdown']:5.2f}%, "
                  f"交易次数: {result['trade_count']:3d}, "
                  f"参数: basis_window={result['basis_window']}, "
                  f"open_threshold={result['open_threshold']}, "
                  f"close_threshold={result['close_threshold']}, "
                  f"max_position={result['max_position']}, "
                  f"stop_loss={result['stop_loss']}, "
                  f"profit_take_ratio={result['profit_take_ratio']}")
    
    def run_optimization(self):
        \"\"\"运行完整的参数优化流程\"\"\"
        print("开始50ETF分钟级期现套利策略参数优化...")
        
        # 加载数据
        etf_data, future_data = self.load_data()
        
        # 参数优化
        results, best_params = self.optimize_parameters(etf_data, future_data)
        
        # 打印结果
        self.print_optimization_results(results, best_params)
        
        return results, best_params

# 使用示例
if __name__ == '__main__':
    optimizer = ETFOptimizedOptimization()
    results, best_params = optimizer.run_optimization()