"""
电力ETF量化预测系统 - 主入口
串联整个流程：数据获取 → 特征工程 → 模型训练 → 预测
"""
import os
import sys

# 确保能导入 src 包
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import torch

from src.data_fetch import get_etf_kline, display_kline_summary
from src.feature_eng import create_features
from src.train import train_model, predict_today



def run_pipeline(skip_fetch=False, skip_sentiment=False):
    """
    运行完整的量化预测流水线
    
    参数:
        skip_fetch: 是否跳过数据获取步骤（如果已有CSV文件可设为True）
        skip_sentiment: 是否跳过DeepSeek新闻情绪分析（避免卡在API调用上）
    """
    print("=" * 60)
    print("     电力ETF (159611) 量化预测系统 v3.0")
    print("     (集成 DeepSeek 新闻情绪分析)")
    print("=" * 60)
    
    # ================== 第一步：获取数据 ==================
    csv_path = "159611_电力ETF广发_K线数据.csv"
    if not skip_fetch:
        print("\n【第一步】获取历史K线数据（近1年）...")
        df = get_etf_kline(
            symbol="159611",
            name="电力ETF广发",
            period="daily"
        )
        if df.empty:
            print("数据获取失败，终止运行")
            return
        display_kline_summary(df)
        # 保存到 CSV 供后续步骤使用
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"K线数据已保存至: {csv_path}")
    else:
        print("\n【第一步】跳过数据获取，使用已有CSV文件")

    
    # ================== 第二步：特征工程 ==================
    print("\n【第二步】执行特征工程...")
    processed_df = create_features(use_real_sentiment=(not skip_sentiment))
    if processed_df is None:
        print("特征工程失败，终止运行")
        return
    print(f"特征矩阵已生成: {processed_df.shape}")
    
    # ================== 第三步：模型训练 ==================
    print("\n【第三步】训练预测模型...")
    model, scaler, feature_cols = train_model()
    
    # ================== 第四步：预测未来走势 ==================
    print("\n【第四步】预测未来走势...")
    prob = predict_today()
    
    # 预测未来3日涨跌
    direction_3d = "上涨 📈" if prob >= 0.5 else "下跌 📉"
    
    # 也预测明日涨跌（使用未来1日涨跌标签）
    df = pd.read_csv("features_for_train.csv")
    if '未来1日涨跌' in df.columns:
        y_tomorrow = df['未来1日涨跌'].values.ravel()
        # 用最新特征预测明日
        from sklearn.preprocessing import StandardScaler
        import pickle
        with open("scaler.pkl", "rb") as f:
            scaler = pickle.load(f)
        with open("feature_cols.pkl", "rb") as f:
            feature_cols = pickle.load(f)
        latest = df[feature_cols].iloc[-1:].values
        latest_scaled = scaler.transform(latest)
        from src.train import MarketPredictor
        model_tomorrow = MarketPredictor(input_dim=len(feature_cols))
        model_tomorrow.load_state_dict(torch.load("power_market_model.pth", weights_only=True))
        model_tomorrow.eval()
        with torch.no_grad():
            prob_tomorrow = model_tomorrow(torch.FloatTensor(latest_scaled)).item()
        direction_1d = "上涨 📈" if prob_tomorrow >= 0.5 else "下跌 📉"
    else:
        prob_tomorrow = prob
        direction_1d = direction_3d
    
    print(f"\n{'='*60}")
    print(f"   ★ 未来3日电力ETF (159611) 预测: {direction_3d}")
    print(f"   上涨概率: {prob*100:.1f}%")
    print(f"   ★ 明日电力ETF (159611) 预测: {direction_1d}")
    print(f"   上涨概率: {prob_tomorrow*100:.1f}%")
    print(f"{'='*60}")

    
    print("\n✅ 量化预测流水线运行完毕！")


if __name__ == "__main__":
    # 检查是否有K线数据文件，没有则尝试获取
    csv_path = "159611_电力ETF广发_K线数据.csv"
    if not os.path.exists(csv_path):
        print(f"K线数据文件不存在，尝试获取数据...")
        run_pipeline(skip_fetch=False, skip_sentiment=True)
    else:
        run_pipeline(skip_fetch=True, skip_sentiment=True)


