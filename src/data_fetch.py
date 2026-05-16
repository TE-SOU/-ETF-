"""
数据获取模块（src 包内版本）
使用腾讯财经 API 获取 ETF 历史 K 线数据（稳定可靠，无需代理）
支持分段请求以获取超过单次限制（101条）的历史数据
"""
import os
import json
import time
import pandas as pd
from datetime import datetime, timedelta
from curl_cffi import requests


def _fetch_kline_segment(market: str, symbol: str, start: str, end: str) -> list:
    """获取单段 K 线数据（腾讯 API 单次最多返回约 101 条）"""
    url = (
        f"http://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
        f"?param={market}{symbol},day,{start},{end},101,qfq"
    )
    
    # 清除代理环境变量
    for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
        os.environ.pop(key, None)
    
    r = requests.get(url, impersonate="chrome120", timeout=15)
    
    if r.status_code != 200:
        print(f"  API 请求失败 (状态码: {r.status_code})")
        return []
    
    data_json = r.json()
    
    if data_json.get("code") != 0:
        print(f"  API 返回错误: {data_json.get('msg', '未知错误')}")
        return []
    
    kline_data = data_json.get("data", {}).get(f"{market}{symbol}", {}).get("day", [])
    return kline_data


def get_etf_kline(symbol: str = "159611", 
                  name: str = "电力ETF广发",
                  period: str = "daily",
                  start_date: str = None,
                  end_date: str = None) -> pd.DataFrame:
    """
    获取 ETF 历史 K 线数据（使用腾讯财经 API，支持分段请求）
    
    参数:
        symbol: ETF 代码，默认 159611（电力ETF广发）
        name: ETF 名称，仅用于显示
        period: K线周期，daily/weekly/monthly
        start_date: 开始日期，默认近1年
        end_date: 结束日期，默认今天
    
    返回:
        包含 K 线数据的 DataFrame
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")
    if start_date is None:
        # 从去年4月1日开始（约13个月，覆盖完整的一年四季）
        start_date = (datetime(datetime.now().year - 1, 4, 1)).strftime("%Y%m%d")

    print(f"正在获取 {symbol}（{name}）的 {period} K线数据...")
    print(f"时间范围: {start_date} ~ {end_date}")

    # 判断市场：深市=sz，沪市=sh
    symbol_str = str(symbol)
    if symbol_str.startswith(("51", "56", "58")):
        market = "sh"
    else:
        market = "sz"
    
    # 腾讯 API 日期格式：YYYY-MM-DD
    start_fmt = f"{start_date[:4]}-{start_date[4:6]}-{start_date[6:8]}"
    end_fmt = f"{end_date[:4]}-{end_date[4:6]}-{end_date[6:8]}"
    
    # 分段请求：腾讯 API 单次最多返回约 101 条
    # 按季度分段获取，确保覆盖整个时间范围
    all_kline = []
    
    start_dt = datetime.strptime(start_date, "%Y%m%d")
    end_dt = datetime.strptime(end_date, "%Y%m%d")
    
    # 按 4 个月一段来分段（留余量确保覆盖）
    chunk_days = 120
    chunk_start = start_dt
    
    while chunk_start < end_dt:
        chunk_end = min(chunk_start + timedelta(days=chunk_days), end_dt)
        
        s = chunk_start.strftime("%Y-%m-%d")
        e = chunk_end.strftime("%Y-%m-%d")
        
        print(f"  请求分段: {s} ~ {e}")
        segment = _fetch_kline_segment(market, symbol, s, e)
        
        if segment:
            all_kline.extend(segment)
            print(f"    获取到 {len(segment)} 条")
        else:
            print(f"    分段无数据")
        
        # 更新下一段起点（从上一段终点继续）
        chunk_start = chunk_end + timedelta(days=1)
        
        # 避免请求过快
        time.sleep(0.3)
    
    if not all_kline:
        print("API 返回数据为空")
        return pd.DataFrame()
    
    # 去重（按日期）
    seen_dates = set()
    unique_kline = []
    for row in all_kline:
        if row[0] not in seen_dates:
            seen_dates.add(row[0])
            unique_kline.append(row)
    
    # 按日期排序
    unique_kline.sort(key=lambda x: x[0])
    
    # 腾讯 API 返回格式: [日期, 开盘, 收盘, 最高, 最低, 成交量]
    temp_df = pd.DataFrame(unique_kline, columns=["日期", "开盘", "收盘", "最高", "最低", "成交量"])
    
    # 转换数据类型
    for col in ["开盘", "收盘", "最高", "最低"]:
        temp_df[col] = pd.to_numeric(temp_df[col], errors="coerce")
    temp_df["成交量"] = pd.to_numeric(temp_df["成交量"], errors="coerce")
    
    # 计算缺失的字段（成交额、振幅、涨跌幅、涨跌额、换手率）
    temp_df["成交额"] = 0  # 腾讯 API 不提供成交额
    temp_df["涨跌额"] = temp_df["收盘"] - temp_df["收盘"].shift(1)
    temp_df["涨跌幅"] = temp_df["涨跌额"] / temp_df["收盘"].shift(1) * 100
    temp_df["振幅"] = (temp_df["最高"] - temp_df["最低"]) / temp_df["开盘"] * 100
    temp_df["换手率"] = 0  # 腾讯 API 不提供换手率
    
    # 填充第一行的 NaN
    temp_df["涨跌额"] = temp_df["涨跌额"].fillna(0)
    temp_df["涨跌幅"] = temp_df["涨跌幅"].fillna(0)
    temp_df["振幅"] = temp_df["振幅"].fillna(0)
    
    print(f"成功获取 {len(temp_df)} 条K线数据（去重后）")
    print(f"日期范围: {temp_df['日期'].iloc[0]} ~ {temp_df['日期'].iloc[-1]}")
    
    return temp_df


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
    print("=" * 60)


if __name__ == "__main__":
    # 获取 159611（电力ETF广发）近1年的日K线数据
    df = get_etf_kline(
        symbol="159611",
        name="电力ETF广发",
        period="daily"
    )
    
    if not df.empty:
        print("\n前10条数据:")
        print(df.head(10).to_string(index=False))
        print("\n后5条数据:")
        print(df.tail(5).to_string(index=False))
        display_kline_summary(df)
        
        # 保存到 CSV 文件
        csv_file = "159611_电力ETF广发_K线数据.csv"
        df.to_csv(csv_file, index=False, encoding="utf-8-sig")
        print(f"\n数据已保存到: {csv_file}")
