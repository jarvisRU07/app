# data_loader.py - 数据加载模块
import pandas as pd
import numpy as np
import akshare as ak
import random
from config import Config



class DataLoader:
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
        pass

    def load_etf_data(self, start_date, end_date):
        """加载50ETF数据"""
        # 使用akshare获取50ETF数据
        df = ak.fund_etf_hist_sina(symbol="sh510050")
        df['date'] = pd.to_datetime(df['date'])
        df = df[(df['date'] >= pd.to_datetime(start_date)) &
                (df['date'] <= pd.to_datetime(end_date))]
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        df.columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']
        df.set_index('datetime', inplace=True)
        return df

    def load_future_data(self, start_date, end_date):
        """加载IH主力合约数据"""
        # 使用akshare获取IH主力合约数据
        df = ak.futures_main_sina(symbol="IH0")
        df = self._rename_columns(df, self.column_mapping['future_columns'])

        df['date'] = pd.to_datetime(df['date'])
        df = df[(df['date'] >= pd.to_datetime(start_date)) &
                (df['date'] <= pd.to_datetime(end_date))]
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        df.columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']
        df.set_index('datetime', inplace=True)
        return df

    def _rename_columns(self, df: pd.DataFrame, column_mapping: dict) -> pd.DataFrame:
        """统一列名重命名方法"""
        # 只重命名存在的列
        existing_columns = {k: v for k, v in column_mapping.items() if k in df.columns}
        return df.rename(columns=existing_columns)

    def create_sample_data(self):
        """创建示例数据"""
        dates = pd.date_range(start=Config.START_DATE, end=Config.END_DATE, freq='D')

        # 创建50ETF示例数据
        np.random.seed(42)
        random.seed(42)

        # 生成更真实的股价走势
        spot_prices = [2.5]
        for i in range(1, len(dates)):
            change = np.random.normal(0.0005, 0.015)
            spot_prices.append(spot_prices[-1] * (1 + change))

        spot_df = pd.DataFrame({
            'datetime': dates,
            'open': [p * (1 + np.random.normal(0, 0.005)) for p in spot_prices],
            'high': [p * (1 + abs(np.random.normal(0.01, 0.005))) for p in spot_prices],
            'low': [p * (1 - abs(np.random.normal(0.01, 0.005))) for p in spot_prices],
            'close': spot_prices,
            'volume': [random.randint(1000000, 5000000) for _ in range(len(dates))]
        })
        spot_df.set_index('datetime', inplace=True)

        # 创建IH期货示例数据（包含基差）
        future_prices = [p + np.random.normal(0.005, 0.01) for p in spot_prices]
        future_df = pd.DataFrame({
            'datetime': dates,
            'open': [p * (1 + np.random.normal(0, 0.005)) for p in future_prices],
            'high': [p * (1 + abs(np.random.normal(0.01, 0.005))) for p in future_prices],
            'low': [p * (1 - abs(np.random.normal(0.01, 0.005))) for p in future_prices],
            'close': future_prices,
            'volume': [random.randint(50000, 200000) for _ in range(len(dates))]
        })
        future_df.set_index('datetime', inplace=True)

        return spot_df, future_df



if __name__ == '__main__':
    data_loader = DataLoader()

    data_loader.load_akshare_data()