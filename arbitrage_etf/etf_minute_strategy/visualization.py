#!/usr/bin/env python3
"""
可视化模块
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import logging
from datetime import datetime

# 添加项目路径
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config_loader import ArbitrageConfig
from etf_optimized_visualization import ETFOptimizedVisualization, enable_interactive_features

logger = logging.getLogger(__name__)
config = ArbitrageConfig()


