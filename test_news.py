"""临时测试：查看新闻数据和DeepSeek API"""
import akshare as ak
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.llm_analyzer import analyze_news_sentiment

# 1. 获取新闻
print("=" * 60)
print("获取159611相关新闻...")
df = ak.stock_news_em(symbol='159611')
print(f"共获取 {len(df)} 条新闻")
print()

for i, row in df.iterrows():
    print(f"[{row['发布时间']}] {row['新闻标题']}")
    print(f"    内容预览: {str(row['新闻内容'])[:100]}")
    print()

# 2. 测试DeepSeek API
print("=" * 60)
print("测试DeepSeek API分析新闻情绪...")
test_news = df.iloc[0]['新闻标题']
print(f"新闻: {test_news}")
score = analyze_news_sentiment(test_news)
print(f"情绪得分: {score}")
