"""
预测本周一(2026-05-18)和本周二(2026-05-19)的上涨概率
使用已训练好的模型，基于每个交易日前一天的特征进行预测
"""
import pandas as pd
import numpy as np
import torch
import pickle
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.train import MarketPredictor

# 加载模型和标准化器
model_path = "power_market_model.pth"
scaler_path = "scaler.pkl"
feature_cols_path = "feature_cols.pkl"
data_path = "features_for_train.csv"

print("=" * 60)
print("     电力ETF (159611) 上涨概率预测")
print("     预测本周一(2026-05-18) 和 本周二(2026-05-19)")
print("=" * 60)

# 加载
with open(scaler_path, "rb") as f:
    scaler = pickle.load(f)
with open(feature_cols_path, "rb") as f:
    feature_cols = pickle.load(f)

df = pd.read_csv(data_path)
df['日期'] = pd.to_datetime(df['日期'])

# 加载模型
model = MarketPredictor(input_dim=len(feature_cols))
model.load_state_dict(torch.load(model_path, weights_only=True))
model.eval()

print(f"\n特征数量: {len(feature_cols)}")
print(f"数据日期范围: {df['日期'].min().date()} ~ {df['日期'].max().date()}")
print(f"总样本数: {len(df)}")

# 要预测的目标日期
target_dates = [
    ("本周一", "2026-05-18"),
    ("本周二", "2026-05-19"),
]

for label, date_str in target_dates:
    target_date = pd.Timestamp(date_str)
    
    # 找到目标日期在数据中的索引
    target_idx = df[df['日期'] == target_date].index
    if len(target_idx) == 0:
        print(f"\n❌ 未找到 {date_str} 的数据")
        continue
    
    target_idx = target_idx[0]
    
    # 预测需要前一个交易日的特征
    # 模型用 t 日的特征预测 t+3 日涨跌（未来3日涨跌标签）
    # 但我们也想看看模型认为当日（或前日）的上涨概率
    # 用目标日期前一天的特征输入模型
    prev_idx = target_idx - 1
    if prev_idx < 0:
        print(f"\n❌ {date_str} 没有前一个交易日的数据")
        continue
    
    prev_date = df.loc[prev_idx, '日期']
    
    # 提取特征
    features = df.loc[prev_idx, feature_cols].values.reshape(1, -1)
    features_scaled = scaler.transform(features)
    
    # 预测
    with torch.no_grad():
        X_tensor = torch.FloatTensor(features_scaled)
        prob = model(X_tensor).item()
    
    # 提取实际涨跌情况
    actual_t1 = df.loc[target_idx, '未来1日涨跌'] if '未来1日涨跌' in df.columns else 'N/A'
    
    # 判断方向
    direction = "上涨 📈" if prob >= 0.5 else "下跌 📉"
    
    print(f"\n{'='*50}")
    print(f"  {label} ({date_str}) 预测结果")
    print(f"{'='*50}")
    print(f"  使用特征日期: {prev_date.date()} (前一个交易日)")
    print(f"  收盘价: {df.loc[prev_idx, '收盘']:.3f} -> {df.loc[target_idx, '收盘']:.3f}")
    print(f"  模型预测:")
    print(f"    ★ 上涨概率: {prob*100:.2f}%")
    print(f"    ★ 预测方向: {direction}")
    print(f"  实际次日涨跌(未来1日涨跌): {'上涨' if actual_t1 == 1 else '下跌'}")

print(f"\n{'='*60}")
print(f"  模型说明: 该模型以 '未来3日涨跌' 为训练标签")
print(f"  预测概率 = P(未来3日内上涨 | 当前特征)")
print(f"{'='*60}")