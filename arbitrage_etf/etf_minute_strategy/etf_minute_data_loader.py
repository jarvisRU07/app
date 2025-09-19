# etf_minute_data_loader.py - 50ETF分钟级数据加载模块
import pandas as pd
import numpy as np
import os
from etf_minute_config import ETFMinuteConfig


class ETFMinuteDataLoader:
    def __init__(self):
        self.data_path = ETFMinuteConfig.DATA_PATH
        self.etf_file = ETFMinuteConfig.ETF_FILE
        self.future_file = ETFMinuteConfig.FUTURE_FILE

    def load_etf_data(self, start_date=None, end_date=None):
        """加载50ETF分钟级数据"""
        try:
            # 构建文件路径
            etf_file_path = os.path.join(self.data_path, self.etf_file)
            
            # 尝试不同的编码格式读取CSV文件
            encodings = ['utf-8', 'gbk', 'gb2312', 'latin1']
            df = None
            for encoding in encodings:
                try:
                    print(f"尝试使用 {encoding} 编码加载50ETF数据: {etf_file_path}")
                    df = pd.read_csv(etf_file_path, encoding=encoding)
                    print(f"成功使用 {encoding} 编码加载数据")
                    break
                except Exception as e:
                    print(f"使用 {encoding} 编码加载失败: {e}")
                    continue
            
            if df is None:
                raise Exception("无法使用任何编码格式读取文件")
            
            # 查看数据列名
            print("50ETF数据列名:", df.columns.tolist())
            
            # 重命名列（根据实际数据结构调整）
            column_mapping = {
                '时间': 'datetime',
                '开盘价': 'open',
                '最高价': 'high',
                '最低价': 'low',
                '收盘价': 'close',
                '成交量': 'volume'
            }
            
            df = df.rename(columns=column_mapping)
            
            # 处理时间列
            if 'datetime' in df.columns:
                # 尝试解析时间格式
                df['datetime'] = pd.to_datetime(df['datetime'], errors='coerce')
                # 删除无法解析的时间行
                df = df.dropna(subset=['datetime'])
            else:
                # 如果没有时间列，使用索引作为时间
                df['datetime'] = pd.to_datetime(df.index, unit='m')
            
            # 设置索引
            df.set_index('datetime', inplace=True)
            
            # 选择需要的列
            required_columns = ['open', 'high', 'low', 'close', 'volume']
            available_columns = [col for col in required_columns if col in df.columns]
            df = df[available_columns]
            
            # 数据过滤
            if start_date:
                df = df[df.index >= pd.to_datetime(start_date)]
            if end_date:
                df = df[df.index <= pd.to_datetime(end_date)]
                
            print(f"50ETF数据加载成功，数据量: {len(df)}")
            return df
        except Exception as e:
            print(f"加载50ETF数据失败: {e}")
            raise e

    def load_future_data(self, start_date=None, end_date=None):
        """加载IH期货分钟级数据"""
        try:
            # 构建文件路径
            future_file_path = os.path.join(self.data_path, self.future_file)
            
            # 尝试不同的编码格式读取CSV文件
            encodings = ['utf-8', 'gbk', 'gb2312', 'latin1']
            df = None
            for encoding in encodings:
                try:
                    print(f"尝试使用 {encoding} 编码加载IH期货数据: {future_file_path}")
                    df = pd.read_csv(future_file_path, encoding=encoding)
                    print(f"成功使用 {encoding} 编码加载数据")
                    break
                except Exception as e:
                    print(f"使用 {encoding} 编码加载失败: {e}")
                    continue
            
            if df is None:
                raise Exception("无法使用任何编码格式读取文件")
            
            # 查看数据列名
            print("IH期货数据列名:", df.columns.tolist())
            
            # 重命名列（根据实际数据结构调整）
            column_mapping = {
                '时间': 'datetime',
                '开盘价': 'open',
                '最高价': 'high',
                '最低价': 'low',
                '收盘价': 'close',
                '成交量': 'volume'
            }
            
            df = df.rename(columns=column_mapping)
            
            # 处理时间列
            if 'datetime' in df.columns:
                # 尝试解析时间格式
                df['datetime'] = pd.to_datetime(df['datetime'], errors='coerce')
                # 删除无法解析的时间行
                df = df.dropna(subset=['datetime'])
            else:
                # 如果没有时间列，使用索引作为时间
                df['datetime'] = pd.to_datetime(df.index, unit='m')
            
            # 设置索引
            df.set_index('datetime', inplace=True)
            
            # 选择需要的列
            required_columns = ['open', 'high', 'low', 'close', 'volume']
            available_columns = [col for col in required_columns if col in df.columns]
            df = df[available_columns]
            
            # 数据过滤
            if start_date:
                df = df[df.index >= pd.to_datetime(start_date)]
            if end_date:
                df = df[df.index <= pd.to_datetime(end_date)]
                
            print(f"IH期货数据加载成功，数据量: {len(df)}")
            return df
        except Exception as e:
            print(f"加载IH期货数据失败: {e}")
            raise e

    def load_and_merge_data(self, start_date=None, end_date=None):
        """加载并合并ETF和期货数据"""
        try:
            # 加载数据
            etf_data = self.load_etf_data(start_date, end_date)
            future_data = self.load_future_data(start_date, end_date)
            
            # 合并数据
            merged_data = pd.merge(etf_data, future_data, 
                                 left_index=True, right_index=True, 
                                 suffixes=('_etf', '_future'))
            
            print(f"数据合并成功，总数据量: {len(merged_data)}")
            return etf_data, future_data, merged_data
        except Exception as e:
            print(f"数据加载和合并失败: {e}")
            raise e


if __name__ == '__main__':
    # 测试数据加载
    data_loader = ETFMinuteDataLoader()
    
    try:
        etf_data, future_data, merged_data = data_loader.load_and_merge_data()
        print("数据加载测试成功!")
        print("ETF数据时间范围:", etf_data.index.min(), "到", etf_data.index.max())
        print("期货数据时间范围:", future_data.index.min(), "到", future_data.index.max())
        print("ETF数据预览:")
        print(etf_data.head())
        print("期货数据预览:")
        print(future_data.head())
        print("合并数据预览:")
        print(merged_data.head())
    except Exception as e:
        print(f"数据加载测试失败: {e}")