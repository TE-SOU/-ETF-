"""
特征诊断脚本：分析特征与标签的相关性
"""
import pandas as pd
import numpy as np
from src.feature_eng import get_feature_columns

df = pd.read_csv('features_for_train.csv')
feature_cols = get_feature_columns()
feature_cols = [c for c in feature_cols if c in df.columns]

# 计算每个特征与标签的相关性
corrs = []
for col in feature_cols:
    corr = df[col].corr(df['未来1日涨跌'])
    corrs.append((col, corr))

corrs.sort(key=lambda x: abs(x[1]), reverse=True)

print("特征与明日涨跌的相关性（绝对值排序）:")
print(f"{'特征':20s} {'相关系数':>10s}")
print("-" * 32)
for col, corr in corrs:
    print(f"{col:20s} {corr:10.4f}")

print(f"\n最大绝对值: {abs(corrs[0][1]):.4f}")
print(f"平均绝对值: {np.mean([abs(c[1]) for c in corrs]):.4f}")
print(f"如果模型有效，应该有多个特征的相关性 > 0.1")

# 检查情绪特征
sentiment_cols = [c for c in feature_cols if '情绪' in c or '新闻' in c]
print(f"\n情绪相关特征:")
for col in sentiment_cols:
    corr = df[col].corr(df['未来1日涨跌'])
    print(f"  {col}: {corr:.4f}")

# 检查标签分布
print(f"\n标签分布:")
print(f"  涨: {(df['未来1日涨跌']==1).sum()}")
print(f"  跌: {(df['未来1日涨跌']==0).sum()}")
