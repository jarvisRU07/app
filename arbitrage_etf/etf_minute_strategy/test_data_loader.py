# test_data_loader.py - 测试数据加载器
import sys
import os

# 添加项目路径
sys.path.append('/Users/lijiawei/Documents/鱼猴/套利/app/arbitrage_etf/etf_minute_strategy')

from etf_minute_data_loader import ETFMinuteDataLoader

def test_data_loader():
    print("开始测试数据加载器...")
    
    # 创建数据加载器实例
    data_loader = ETFMinuteDataLoader()
    
    try:
        # 测试加载ETF数据
        print("\n=== 测试加载50ETF数据 ===")
        etf_data = data_loader.load_etf_data()
        print(f"ETF数据加载成功，数据量: {len(etf_data)}")
        print("ETF数据前5行:")
        print(etf_data.head())
        
        # 测试加载期货数据
        print("\n=== 测试加载IH期货数据 ===")
        future_data = data_loader.load_future_data()
        print(f"IH期货数据加载成功，数据量: {len(future_data)}")
        print("IH期货数据前5行:")
        print(future_data.head())
        
        # 测试合并数据
        print("\n=== 测试合并数据 ===")
        etf_data, future_data, merged_data = data_loader.load_and_merge_data()
        print(f"合并数据成功，数据量: {len(merged_data)}")
        print("合并数据前5行:")
        print(merged_data.head())
        
        print("\n数据加载器测试完成!")
        return True
        
    except Exception as e:
        print(f"数据加载器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    test_data_loader()