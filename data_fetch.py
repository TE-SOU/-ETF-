"""
数据获取模块
使用 akshare 获取 ETF 历史 K 线数据
"""

import os
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

# 临时清除代理设置，避免代理干扰
for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
    os.environ.pop(key, None)

# 强制 requests 不使用代理
os.environ["no_proxy"] = "*"
import requests
requests.packages.urllib3.disable_warnings()
# 为 requests 设置直接连接，绕过代理
session = requests.Session()
session.trust_env = False
requests.adapters.DEFAULT_RETRIES = 3


def get_etf_kline(symbol: str = "159611", 
                  name: str = "电力ETF广发",
                  period: str = "daily",
                  start_date: str = None,
                  end_date: str = None) -> pd.DataFrame:
    """
    获取 ETF 历史 K 线数据
    
    参数:
        symbol: ETF 代码，默认 159611（电力ETF广发）
        name: ETF 名称，仅用于显示
        period: K线周期，daily/weekly/monthly
        start_date: 开始日期，默认一年前
        end_date: 结束日期，默认今天
    
    返回:
        包含 K 线数据的 DataFrame
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")
    if start_date is None:
        start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
    
    print(f"正在获取 {symbol}（{name}）的 {period} K线数据...")
    print(f"时间范围: {start_date} ~ {end_date}")
    
    try:
        # 使用 akshare 获取 ETF 历史行情
        df = ak.fund_etf_hist_em(
            symbol=symbol,
            period=period,
            start_date=start_date,
            end_date=end_date,
            adjust="qfq"  # 前复权
        )
        
        # 重命名列名为中文
        df.columns = [
            '日期', '开盘', '收盘', '最高', '最低', 
            '成交量', '成交额', '振幅', '涨跌幅', 
            '涨跌额', '换手率'
        ]
        
        print(f"成功获取 {len(df)} 条K线数据")
        print(f"日期范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        return df
        
    except Exception as e:
        print(f"获取数据失败: {e}")
        return pd.DataFrame()


def display_kline_summary(df: pd.DataFrame, name: str = "电力ETF广发"):
    """显示 K 线数据摘要"""
    if df.empty:
        print("没有数据可显示")
        return
    
    print("\n" + "=" * 60)
    print(f"{name} - K线数据摘要")
    print("=" * 60)
    print(f"数据条数: {len(df)}")
    print(f"起始日期: {df['日期'].iloc[0]}")
    print(f"结束日期: {df['日期'].iloc[-1]}")
    print(f"开盘范围: {df['开盘'].min():.4f} ~ {df['开盘'].max():.4f}")
    print(f"收盘范围: {df['收盘'].min():.4f} ~ {df['收盘'].max():.4f}")
    print(f"最高范围: {df['最高'].min():.4f} ~ {df['最高'].max():.4f}")
    print(f"最低范围: {df['最低'].min():.4f} ~ {df['最低'].max():.4f}")
    print(f"总成交量: {df['成交量'].sum():,.0f}")
    print(f"总成交额: {df['成交额'].sum():,.0f}")
    print("=" * 60)


if __name__ == "__main__":
    # 获取 159611（电力ETF广发）过去一年的日K线数据
    df = get_etf_kline(
        symbol="159611",
        name="电力ETF广发",
        period="daily"
    )
    
    if not df.empty:
        # 显示前10条数据
        print("\n前10条数据:")
        print(df.head(10).to_string(index=False))
        
        # 显示后5条数据
        print("\n后5条数据:")
        print(df.tail(5).to_string(index=False))
        
        # 显示摘要
        display_kline_summary(df)
        
        # 保存到 CSV 文件
        csv_file = "159611_电力ETF广发_K线数据.csv"
        df.to_csv(csv_file, index=False, encoding="utf-8-sig")
        print(f"\n数据已保存到: {csv_file}")
