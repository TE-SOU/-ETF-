"""
临时脚本：获取最近电力新闻并运行完整预测流水线
"""
import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.news_fetcher import fetch_power_news
from src.main import run_pipeline

# ===== 第一步：获取最近电力新闻 =====
print("=" * 60)
print("     获取最近电力ETF相关新闻")
print("=" * 60)

df = fetch_power_news(symbol="159611", days=7)
if not df.empty:
    print(f"\n最近 {len(df)} 条电力新闻：")
    print("-" * 60)
    for i, row in df.iterrows():
        date_str = row['日期'].strftime('%m-%d %H:%M') if hasattr(row['日期'], 'strftime') else row['日期']
        print(f"  {date_str} | {row['标题']}")
    print("-" * 60)
else:
    print("未获取到新闻数据")

# ===== 第二步：运行完整预测流水线 =====
# 注意：run_pipeline 内部的 create_features() 会再次调用 get_daily_news_sentiment
# 这会导致重复获取新闻和重复调用 DeepSeek API
# 如果希望避免重复，可以设 skip_fetch=True 跳过数据获取流程中的新闻分析
print("\n\n")
print("提示：pipeline 内部会再次获取新闻并调用 DeepSeek API 分析情绪，可能需要较长时间...")
print("     如需跳过可修改 run_pipeline(skip_fetch=True, skip_sentiment=True)")
time.sleep(1)

# 使用 skip_fetch=False 获取完整流程
# 注意：skip_sentiment=True 跳过 DeepSeek API 调用（避免卡死在API请求上）
# 如需包含 DeepSeek 情绪分析，改为 skip_sentiment=False
run_pipeline(skip_fetch=False, skip_sentiment=True)
