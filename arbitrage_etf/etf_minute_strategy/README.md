# 50ETF与IH期货期现套利策略

## 项目概述
本项目实现了基于50ETF与IH股指期货的期现套利策略，包含完整的数据处理、策略实现、风险控制和可视化分析功能。

## 核心文件说明

### 策略核心文件
- `etf_minute_strategy.py`: 原始分钟级套利策略实现
- `etf_optimized_strategy.py`: 优化版策略，包含增强的风险控制和双向套利机制

### 数据处理
- `etf_minute_data_loader.py`: 数据加载和预处理模块
- `etf_minute_config.py`: 配置参数文件

### 可视化分析
- `etf_visualization.py`: 原始可视化模块
- `etf_optimized_visualization.py`: 优化版专业可视化模块

### 运行和测试
- `etf_minute_run.py`: 原始策略运行脚本
- `etf_optimized_run.py`: 优化版策略运行脚本
- `full_backtest.py`: 完整回测流程脚本

### 参数优化
- `etf_minute_optimization.py`: 原始参数优化模块
- `etf_optimized_optimization.py`: 优化版参数优化模块

## 策略特点
1. **双向套利**: 支持正向和反向套利机会捕捉
2. **动态风控**: 多维度风险控制机制
3. **专业可视化**: 提供适合向领导汇报的图表展示
4. **参数可调**: 关键参数均可配置，适应不同风险偏好

## 使用方法
```bash
# 运行完整回测
python full_backtest.py

# 参数优化
python etf_optimized_optimization.py
```

## 关键参数
- 基差窗口: 120分钟
- 开仓阈值: 2.0标准差
- 平仓阈值: 0.5标准差
- 最大持仓: 10手
- 止损比例: 2%