# etf_optimization.py - 50ETF期现套利参数优化模块
import backtrader as bt
import pandas as pd
import numpy as np
from etf_config import ETFConfig
from etf_data_loader import ETFDataLoader
from etf_strategy import ETFArbitrageStrategy
from etf_commission import ETFCommission, FutureCommission

class ETFOptimization:
    def __init__(self):
        self.data_loader = ETFDataLoader()
        
    def load_data(self):
        """加载数据"""
        try:
            etf_data = self.data_loader.load_etf_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
            future_data = self.data_loader.load_future_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
            print("使用真实数据进行参数优化")
        except Exception as e:
            print(f"获取真实数据失败: {e}")
            print("使用示例数据进行参数优化")
            etf_data = self.data_loader._create_sample_etf_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
            future_data = self.data_loader._create_sample_future_data(ETFConfig.START_DATE, ETFConfig.END_DATE)
            
        return etf_data, future_data
    
    def optimize_parameters(self, etf_data, future_data):
        """参数优化"""
        # 定义参数范围
        param_ranges = {
            'basis_window': range(10, 31, 5),  # 10, 15, 20, 25, 30
            'open_threshold': [1.0, 1.5, 2.0, 2.5],  # 开仓阈值
            'close_threshold': [0.2, 0.5, 0.8, 1.0],  # 平仓阈值
            'max_position': range(3, 11, 2)  # 3, 5, 7, 9
        }
        
        # 存储结果
        results = []
        
        total_combinations = (
            len(param_ranges['basis_window']) *
            len(param_ranges['open_threshold']) *
            len(param_ranges['close_threshold']) *
            len(param_ranges['max_position'])
        )
        
        print(f"开始参数优化，共 {total_combinations} 种参数组合")
        
        count = 0
        best_return = -np.inf
        best_params = None
        
        # 网格搜索
        for basis_window in param_ranges['basis_window']:
            for open_threshold in param_ranges['open_threshold']:
                for close_threshold in param_ranges['close_threshold']:
                    for max_position in param_ranges['max_position']:
                        count += 1
                        print(f"测试参数组合 {count}/{total_combinations}")
                        
                        # 创建回测引擎
                        cerebro = bt.Cerebro()
                        cerebro.broker.setcash(ETFConfig.INIT_CASH)
                        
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
                            ETFArbitrageStrategy,
                            basis_window=basis_window,
                            open_threshold=open_threshold,
                            close_threshold=close_threshold,
                            max_position=max_position
                        )
                        
                        # 运行回测
                        try:
                            results_list = cerebro.run()
                            strat = results_list[0]
                            
                            # 计算收益率
                            final_value = cerebro.broker.getvalue()
                            total_return = (final_value / ETFConfig.INIT_CASH - 1) * 100
                            
                            # 保存结果
                            result = {
                                'basis_window': basis_window,
                                'open_threshold': open_threshold,
                                'close_threshold': close_threshold,
                                'max_position': max_position,
                                'total_return': total_return,
                                'final_value': final_value
                            }
                            results.append(result)
                            
                            # 更新最佳参数
                            if total_return > best_return:
                                best_return = total_return
                                best_params = result.copy()
                                
                            print(f"参数: {result}, 收益率: {total_return:.2f}%")
                            
                        except Exception as e:
                            print(f"参数组合测试失败: {e}")
                            continue
        
        # 排序结果
        results.sort(key=lambda x: x['total_return'], reverse=True)
        
        return results, best_params
    
    def print_optimization_results(self, results, best_params):
        """打印优化结果"""
        print("\n==================== 参数优化结果 ====================")
        print("最佳参数组合:")
        for param, value in best_params.items():
            print(f"  {param}: {value}")
            
        print(f"\n前10个最佳参数组合:")
        for i, result in enumerate(results[:10]):
            print(f"{i+1:2d}. 收益率: {result['total_return']:6.2f}%, "
                  f"参数: basis_window={result['basis_window']}, "
                  f"open_threshold={result['open_threshold']}, "
                  f"close_threshold={result['close_threshold']}, "
                  f"max_position={result['max_position']}")
    
    def run_optimization(self):
        """运行完整的参数优化流程"""
        print("开始50ETF期现套利策略参数优化...")
        
        # 加载数据
        etf_data, future_data = self.load_data()
        
        # 参数优化
        results, best_params = self.optimize_parameters(etf_data, future_data)
        
        # 打印结果
        self.print_optimization_results(results, best_params)
        
        return results, best_params

# 使用示例
if __name__ == '__main__':
    optimizer = ETFOptimization()
    results, best_params = optimizer.run_optimization()