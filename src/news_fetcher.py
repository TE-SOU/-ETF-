"""
新闻采集模块
使用 akshare 获取电力ETF相关新闻，供 DeepSeek 分析情绪
"""
import os
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

# 临时清除代理设置，避免代理干扰
for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
    os.environ.pop(key, None)
os.environ["no_proxy"] = "*"

# 强制 requests 不使用代理
import requests
requests.packages.urllib3.disable_warnings()
session = requests.Session()
session.trust_env = False


def fetch_power_news(symbol: str = "159611", days: int = 90) -> pd.DataFrame:
    """
    获取电力ETF相关新闻
    
    参数:
        symbol: ETF代码，默认159611（电力ETF广发）
        days: 获取最近多少天的新闻
    
    返回:
        DataFrame: 包含日期、新闻标题、新闻内容的新闻数据
    """
    print(f"正在获取 {symbol} 相关新闻（近{days}天）...")
    
    try:
        df = ak.stock_news_em(symbol=symbol)
        
        if df.empty:
            print("未获取到新闻数据")
            return pd.DataFrame()
        
        # 重命名列
        df = df.rename(columns={
            '发布时间': '日期',
            '新闻标题': '标题',
            '新闻内容': '内容',
        })
        
        # 解析日期并筛选时间范围
        df['日期'] = pd.to_datetime(df['日期'])
        cutoff = datetime.now() - timedelta(days=days)
        df = df[df['日期'] >= cutoff].copy()
        
        # 按日期排序
        df = df.sort_values('日期').reset_index(drop=True)
        
        print(f"成功获取 {len(df)} 条新闻")
        print(f"日期范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        return df
        
    except Exception as e:
        print(f"获取新闻失败: {e}")
        return pd.DataFrame()


def get_daily_news_sentiment(symbol: str = "159611", days: int = 90, max_news: int = 20) -> pd.DataFrame:
    """
    获取每日新闻并聚合（按天计算平均情绪得分）
    返回: DataFrame 包含 [日期, 新闻条数, 情绪得分]
    
    参数:
        symbol: ETF代码
        days: 获取最近多少天的新闻
        max_news: 最多分析多少条新闻（避免卡在DeepSeek API调用上）
    """
    from src.llm_analyzer import analyze_news_sentiment
    
    print(f"\n[安全措施] DeepSeek API 调用最多分析 {max_news} 条新闻，每条超时15秒")
    import time
    start_time = time.time()
    
    df = fetch_power_news(symbol=symbol, days=days)
    
    if df.empty:
        return pd.DataFrame()
    
    # 限制新闻条数，避免 DeepSeek API 调用过多导致卡死
    if len(df) > max_news:
        print(f"新闻总数 {len(df)} 条，限制分析最近 {max_news} 条")
        df = df.tail(max_news).copy()
    
    # 对每条新闻调用 DeepSeek 分析情绪
    print("\n正在调用 DeepSeek API 分析新闻情绪...")
    scores = []
    total_elapsed = 0
    for i, row in df.iterrows():
        # 检查总耗时是否超过阈值（5分钟）
        elapsed = time.time() - start_time
        if elapsed > 300:
            print(f"  ⚠️ 总耗时已超过5分钟 ({elapsed:.0f}s)，提前终止剩余分析，使用已分析的 {i}/{len(df)} 条")
            # 用已分析的新闻继续，剩余用中性值填充
            remaining = len(df) - i
            scores.extend([0.0] * remaining)
            break
        
        # 优先用标题，如果标题太短则结合内容
        text = row['标题']
        if len(text) < 10 and pd.notna(row.get('内容')):
            text = str(row['内容'])[:200]
        
        score = analyze_news_sentiment(text)
        scores.append(score)
        
        if (i + 1) % 5 == 0:
            print(f"  已分析 {i+1}/{len(df)} 条新闻...")
    
    df['情绪得分'] = scores
    
    # 按日期聚合：取每日平均情绪得分
    daily = df.groupby(df['日期'].dt.date).agg(
        新闻条数=('情绪得分', 'count'),
        情绪得分=('情绪得分', 'mean')
    ).reset_index()
    daily.columns = ['日期', '新闻条数', '情绪得分']
    daily['日期'] = pd.to_datetime(daily['日期'])
    
    print(f"\n新闻情绪分析完成！共 {len(daily)} 个交易日有新闻数据")
    print(f"平均情绪得分: {daily['情绪得分'].mean():.4f}")
    
    # 保存情绪指数到CSV文件
    csv_file = "news_sentiment.csv"
    daily.to_csv(csv_file, index=False, encoding="utf-8-sig")
    print(f"情绪指数已保存至: {csv_file}")
    
    return daily


if __name__ == "__main__":
    daily_sentiment = get_daily_news_sentiment()
    if not daily_sentiment.empty:
        print("\n每日新闻情绪摘要:")
        print(daily_sentiment.to_string(index=False))
