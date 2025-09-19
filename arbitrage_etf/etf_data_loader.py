# etf_data_loader.py - 50ETF数据加载模块
import pandas as pd
import numpy as np
import akshare as ak
import datetime
from etf_config import ETFConfig


class ETFDataLoader:
    def __init__(self):
        self.column_mapping = {
            # 期货数据列名映射
            'future_columns': {
                '日期': 'date',
                '开盘价': 'open',
                '最高价': 'high',
                '最低价': 'low',
                '收盘价': 'close',
                '成交量': 'volume'
            },
            # ETF数据列名映射
            'etf_columns': {
                'date': 'date',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            }
        }

    def load_etf_data(self, start_date, end_date):
        """加载50ETF数据"""
        try:
            # 使用akshare获取50ETF数据 (使用真实数据)
            df = ak.fund_etf_hist_sina(symbol="sh510050")
            df['date'] = pd.to_datetime(df['date'])
            df = df[(df['date'] >= pd.to_datetime(start_date)) & 
                    (df['date'] <= pd.to_datetime(end_date))]
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
            df.columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']
            df.set_index('datetime', inplace=True)
            return df
        except Exception as e:
            print(f"获取50ETF数据失败: {e}")
            # 如果获取真实数据失败，则生成示例数据
            return self._create_sample_etf_data(start_date, end_date)

    def load_future_data(self, start_date, end_date):
        """加载IF主力合约数据"""
        try:
            # 使用akshare获取IF主力合约数据 (使用真实数据)
            df = ak.futures_main_sina(symbol="IF0")
            df = self._rename_columns(df, self.column_mapping['future_columns'])
            
            df['date'] = pd.to_datetime(df['date'])
            df = df[(df['date'] >= pd.to_datetime(start_date)) & 
                    (df['date'] <= pd.to_datetime(end_date))]
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
            df.columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']
            df.set_index('datetime', inplace=True)
            return df
        except Exception as e:
            print(f"获取IF期货数据失败: {e}")
            # 如果获取真实数据失败，则生成示例数据
            return self._create_sample_future_data(start_date, end_date)

    def _rename_columns(self, df: pd.DataFrame, column_mapping: dict) -> pd.DataFrame:
        """统一列名重命名方法"""
        # 只重命名存在的列
        existing_columns = {k: v for k, v in column_mapping.items() if k in df.columns}
        return df.rename(columns=existing_columns)

    def _create_sample_etf_data(self, start_date, end_date):
        """创建50ETF示例数据"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        dates = dates[dates.weekday < 5]  # 只保留工作日
        
        # 生成更真实的股价走势
        np.random.seed(42)
        spot_prices = [3.0]  # 50ETF价格通常在3元左右
        for i in range(1, len(dates)):
            # 模拟真实股价波动，年化波动率约20%
            change = np.random.normal(0.0002, 0.012)  
            spot_prices.append(max(2.0, spot_prices[-1] * (1 + change)))  # 保证价格不为负
        
        spot_df = pd.DataFrame({
            'datetime': dates,
            'open': [p * (1 + np.random.normal(0, 0.005)) for p in spot_prices],
            'high': [max(p, p * (1 + abs(np.random.normal(0.01, 0.005)))) for p in spot_prices],
            'low': [min(p, p * (1 - abs(np.random.normal(0.01, 0.005)))) for p in spot_prices],
            'close': spot_prices,
            'volume': [np.random.randint(5000000, 20000000) for _ in range(len(dates))]
        })
        spot_df.set_index('datetime', inplace=True)
        return spot_df

    def _create_sample_future_data(self, start_date, end_date):
        """创建IF期货示例数据"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        dates = dates[dates.weekday < 5]  # 只保留工作日
        
        # 获取ETF数据作为基础
        etf_df = self._create_sample_etf_data(start_date, end_date)
        etf_prices = etf_df['close'].values
        
        # IF期货价格应该与50ETF现货价格有基差关系
        # 基差通常为正，且有一定波动
        np.random.seed(24)
        basis = [np.random.normal(0.05, 0.02)]  # 初始基差约5%
        future_prices = [etf_prices[0] * (1 + basis[0])]
        
        for i in range(1, len(etf_prices)):
            # 基差随时间变化
            basis_change = np.random.normal(0, 0.005)
            basis.append(max(0.01, min(0.15, basis[-1] + basis_change)))  # 基差在1%-15%之间
            future_prices.append(etf_prices[i] * (1 + basis[i]))
        
        future_df = pd.DataFrame({
            'datetime': dates,
            'open': [p * (1 + np.random.normal(0, 0.005)) for p in future_prices],
            'high': [max(p, p * (1 + abs(np.random.normal(0.01, 0.005)))) for p in future_prices],
            'low': [min(p, p * (1 - abs(np.random.normal(0.01, 0.005)))) for p in future_prices],
            'close': future_prices,
            'volume': [np.random.randint(50000, 300000) for _ in range(len(dates))]
        })
        future_df.set_index('datetime', inplace=True)
        return future_df


if __name__ == '__main__':
    # 测试数据加载
    data_loader = ETFDataLoader()
    start_date = ETFConfig.START_DATE
    end_date = ETFConfig.END_DATE
    
    print(f"加载{start_date}到{end_date}的数据...")
    
    try:
        etf_data = data_loader.load_etf_data(start_date, end_date)
        print("50ETF数据加载成功:")
        print(etf_data.head())
    except Exception as e:
        print(f"50ETF数据加载失败: {e}")
    
    try:
        future_data = data_loader.load_future_data(start_date, end_date)
        print("IF期货数据加载成功:")
        print(future_data.head())
    except Exception as e:
        print(f"IF期货数据加载失败: {e}")