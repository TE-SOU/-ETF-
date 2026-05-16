"""
煤炭价格数据获取模块
使用腾讯财经 API 获取中证煤炭指数（000820）历史数据
作为电力成本的代理指标
"""
import os
import time
import pandas as pd
from datetime import datetime, timedelta
from curl_cffi import requests


def _fetch_index_segment(market: str, symbol: str, start: str, end: str) -> list:
    """获取单段指数K线数据"""
    url = (
        f"http://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
        f"?param={market}{symbol},day,{start},{end},101,qfq"
    )
    
    for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
        os.environ.pop(key, None)
    
    r = requests.get(url, impersonate="chrome120", timeout=15)
    
    if r.status_code != 200:
        return []
    
    data_json = r.json()
    
    if data_json.get("code") != 0:
        return []
    
    kline_data = data_json.get("data", {}).get(f"{market}{symbol}", {}).get("day", [])
    return kline_data


def get_coal_index(start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """
    获取中证煤炭指数（000820）日K线数据
    
    参数:
        start_date: 开始日期 YYYYMMDD，默认去年4月1日
        end_date: 结束日期 YYYYMMDD，默认今天
    
    返回:
        DataFrame: 包含日期和收盘价的煤炭指数数据
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")
    if start_date is None:
        start_date = (datetime(datetime.now().year - 1, 4, 1)).strftime("%Y%m%d")
    
    print(f"正在获取中证煤炭指数（000820）数据...")
    print(f"时间范围: {start_date} ~ {end_date}")
    
    # 中证煤炭指数是沪市的
    market = "sh"
    symbol = "000820"
    
    all_kline = []
    start_dt = datetime.strptime(start_date, "%Y%m%d")
    end_dt = datetime.strptime(end_date, "%Y%m%d")
    
    chunk_days = 120
    chunk_start = start_dt
    
    while chunk_start < end_dt:
        chunk_end = min(chunk_start + timedelta(days=chunk_days), end_dt)
        
        s = chunk_start.strftime("%Y-%m-%d")
        e = chunk_end.strftime("%Y-%m-%d")
        
        print(f"  请求分段: {s} ~ {e}")
        segment = _fetch_index_segment(market, symbol, s, e)
        
        if segment:
            all_kline.extend(segment)
            print(f"    获取到 {len(segment)} 条")
        
        chunk_start = chunk_end + timedelta(days=1)
        time.sleep(0.3)
    
    if not all_kline:
        print("未获取到煤炭指数数据")
        return pd.DataFrame()
    
    # 去重
    seen_dates = set()
    unique_kline = []
    for row in all_kline:
        if row[0] not in seen_dates:
            seen_dates.add(row[0])
            unique_kline.append(row)
    
    unique_kline.sort(key=lambda x: x[0])
    
    df = pd.DataFrame(unique_kline, columns=["日期", "开盘", "收盘", "最高", "最低", "成交量"])
    
    for col in ["开盘", "收盘", "最高", "最低"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["成交量"] = pd.to_numeric(df["成交量"], errors="coerce")
    
    df['日期'] = pd.to_datetime(df['日期'])
    
    print(f"成功获取 {len(df)} 条煤炭指数数据")
    print(f"日期范围: {df['日期'].iloc[0].strftime('%Y-%m-%d')} ~ {df['日期'].iloc[-1].strftime('%Y-%m-%d')}")
    
    return df


def add_coal_features(df_kline: pd.DataFrame) -> pd.DataFrame:
    """
    将煤炭指数特征添加到K线DataFrame中
    
    参数:
        df_kline: 包含日期列的K线DataFrame
    
    返回:
        添加了煤炭相关特征的DataFrame
    """
    coal_df = get_coal_index()
    
    if coal_df.empty:
        print("⚠️ 煤炭数据获取失败，跳过煤炭特征")
        df_kline['煤炭收盘'] = 0
        df_kline['煤炭涨跌幅'] = 0
        df_kline['煤炭_电力比价'] = 0
        return df_kline
    
    # 只保留日期和收盘价
    coal_df = coal_df[['日期', '收盘']].rename(columns={'收盘': '煤炭收盘'})
    
    # 计算煤炭指数涨跌幅
    coal_df['煤炭涨跌幅'] = coal_df['煤炭收盘'].pct_change()
    
    # 合并到K线数据
    df_kline['日期'] = pd.to_datetime(df_kline['日期'])
    df_kline = df_kline.merge(coal_df, on='日期', how='left')
    
    # 向前填充缺失值（非交易日）
    df_kline['煤炭收盘'] = df_kline['煤炭收盘'].ffill()
    df_kline['煤炭涨跌幅'] = df_kline['煤炭涨跌幅'].ffill()
    
    # 计算电力ETF与煤炭的比价关系（电力利润空间 proxy）
    # 如果电力涨、煤炭跌 → 利润扩大 → 利好
    # 如果电力跌、煤炭涨 → 利润压缩 → 利空
    df_kline['煤炭_电力比价'] = df_kline['收盘'] / (df_kline['煤炭收盘'] + 1e-10)
    
    # 煤炭5日涨跌幅（短期趋势）
    df_kline['煤炭5日涨跌幅'] = df_kline['煤炭收盘'].pct_change(5)
    
    # 煤炭10日涨跌幅（中期趋势）
    df_kline['煤炭10日涨跌幅'] = df_kline['煤炭收盘'].pct_change(10)
    
    print(f"✅ 煤炭特征已添加: 煤炭收盘, 煤炭涨跌幅, 煤炭_电力比价, 煤炭5日涨跌幅, 煤炭10日涨跌幅")
    
    return df_kline


if __name__ == "__main__":
    df = get_coal_index()
    if not df.empty:
        print("\n前5条数据:")
        print(df.head(5).to_string(index=False))
        print("\n后5条数据:")
        print(df.tail(5).to_string(index=False))
