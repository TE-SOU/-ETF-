"""
一键启动脚本：电力ETF量化预测
- 跳过 DeepSeek API 调用（避免卡死在API请求上）
- 仅使用技术指标 + 模拟情绪得分进行预测
- 如需开启 DeepSeek 情绪分析，可运行 run_news.py（需科学上网）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.main import run_pipeline

if __name__ == "__main__":
    print("=" * 60)
    print("  电力ETF (159611) 量化预测 — 一键启动")
    print("  (跳过 DeepSeek API，使用模拟情绪得分)")
    print("=" * 60)

    csv_path = "159611_电力ETF广发_K线数据.csv"
    if not os.path.exists(csv_path):
        run_pipeline(skip_fetch=False, skip_sentiment=True)
    else:
        run_pipeline(skip_fetch=True, skip_sentiment=True)