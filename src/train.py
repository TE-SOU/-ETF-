"""
模型训练模块（滚动预测版）
使用滚动窗口验证（Walk-Forward Validation）替代固定分割
优势：
  1. 每次用历史数据预测未来，更贴近真实交易场景
  2. 评估结果更稳定（多次预测取平均）
  3. 充分利用有限的数据
"""
import torch
import torch.nn as nn
import pandas as pd
import numpy as np
import pickle
import sys
import os
import warnings
warnings.filterwarnings("ignore")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sklearn.preprocessing import StandardScaler
from src.feature_eng import get_feature_columns


# ================== 1. 神经网络结构（增强版） ==================
class MarketPredictor(nn.Module):
    """增强版4层网络：更宽、带BatchNorm、残差连接"""
    def __init__(self, input_dim):
        super(MarketPredictor, self).__init__()
        
        # 主网络
        self.fc1 = nn.Linear(input_dim, 128)
        self.bn1 = nn.BatchNorm1d(128)
        self.drop1 = nn.Dropout(0.2)
        
        self.fc2 = nn.Linear(128, 64)
        self.bn2 = nn.BatchNorm1d(64)
        self.drop2 = nn.Dropout(0.2)
        
        self.fc3 = nn.Linear(64, 32)
        self.bn3 = nn.BatchNorm1d(32)
        self.drop3 = nn.Dropout(0.15)
        
        self.fc4 = nn.Linear(32, 16)
        self.drop4 = nn.Dropout(0.1)
        
        self.fc_out = nn.Linear(16, 1)
        
        # 残差连接（当输入输出维度不同时用投影）
        if input_dim != 16:
            self.residual_proj = nn.Linear(input_dim, 16)
        else:
            self.residual_proj = nn.Identity()
        
    def forward(self, x):
        # 保存残差
        residual = self.residual_proj(x)
        
        # 主路径
        x = self.fc1(x)
        x = self.bn1(x)
        x = torch.relu(x)
        x = self.drop1(x)
        
        x = self.fc2(x)
        x = self.bn2(x)
        x = torch.relu(x)
        x = self.drop2(x)
        
        x = self.fc3(x)
        x = self.bn3(x)
        x = torch.relu(x)
        x = self.drop3(x)
        
        x = self.fc4(x)
        x = torch.relu(x)
        x = self.drop4(x)
        
        # 残差连接
        x = x + residual
        
        x = self.fc_out(x)
        return torch.sigmoid(x)



def train_one_model(X_train, y_train, input_dim, epochs=200, training_type="walk_forward"):
    """训练单个模型（带早停和类别权重），返回训练好的模型"""
    model = MarketPredictor(input_dim=input_dim)
    
    # 类别权重：处理涨跌不平衡
    n_pos = y_train.sum()
    n_neg = len(y_train) - n_pos
    pos_weight = n_neg / (n_pos + 1e-10)
    criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([pos_weight]))
    
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=5e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode='min', factor=0.5, patience=15
    )

    
    X_t = torch.FloatTensor(X_train)
    y_t = torch.FloatTensor(y_train).reshape(-1, 1)
    
    best_loss = float('inf')
    patience_counter = 0
    # walk_forward 时减少epoch和早停耐心值，加快速度
    if training_type == "walk_forward":
        max_patience = 25
    else:
        max_patience = 50
    
    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        
        # 获取logits（去掉最后的Sigmoid）
        # 前向传播到fc_out（不含sigmoid）
        residual = model.residual_proj(X_t)
        h = model.drop1(torch.relu(model.bn1(model.fc1(X_t))))
        h = model.drop2(torch.relu(model.bn2(model.fc2(h))))
        h = model.drop3(torch.relu(model.bn3(model.fc3(h))))
        h = model.drop4(torch.relu(model.fc4(h)))
        h = h + residual
        logits = model.fc_out(h)
        
        loss = criterion(logits, y_t)
        
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        
        scheduler.step(loss)
        
        # 早停
        if loss.item() < best_loss - 1e-6:
            best_loss = loss.item()
            torch.save(model.state_dict(), "power_market_model_best.pth")
            patience_counter = 0
        else:
            patience_counter += 1
        
        if patience_counter >= max_patience and epoch > (50 if training_type == "walk_forward" else 100):
            break
    
    model.load_state_dict(torch.load("power_market_model_best.pth", weights_only=True))
    return model




# ================== 2. 滚动预测验证 ==================
def walk_forward_validation(X, y, min_train=120, step=10):
    """
    滚动窗口验证
    每次用前 min_train 条数据训练，预测接下来 step 条数据
    然后窗口向前滑动 step 条，重复
    """
    n = len(X)
    all_predictions = []
    all_actuals = []
    all_probs = []
    
    print(f"\n开始滚动预测验证（共 {n} 条数据）...")
    print(f"初始训练集: {min_train} 条, 每次预测 {step} 条")
    
    rounds = 0
    start = min_train
    
    while start + step <= n:
        # 训练集：从开头到 start
        X_train = X[:start]
        y_train = y[:start]
        
        # 测试集：接下来 step 条
        X_test = X[start:start + step]
        y_test = y[start:start + step]
        
        # 标准化
        scaler = StandardScaler()
        X_train_s = scaler.fit_transform(X_train)
        X_test_s = scaler.transform(X_test)
        
        # 训练
        model = train_one_model(X_train_s, y_train, input_dim=X.shape[1])
        
        # 预测
        model.eval()
        with torch.no_grad():
            X_test_t = torch.FloatTensor(X_test_s)
            probs = model(X_test_t).numpy().ravel()
            preds = (probs >= 0.5).astype(int)
        
        all_predictions.extend(preds.tolist())
        all_actuals.extend(y_test.tolist())
        all_probs.extend(probs.tolist())
        
        rounds += 1
        start += step
    
    return np.array(all_predictions), np.array(all_actuals), np.array(all_probs), rounds


# ================== 3. 核心训练逻辑 ==================
def train_model():
    # 读取特征数据
    df = pd.read_csv("features_for_train.csv")
    
    # 获取特征列
    feature_cols = get_feature_columns()
    feature_cols = [col for col in feature_cols if col in df.columns]
    
    X = df[feature_cols].values
    # 使用未来3日涨跌作为标签（相关性更高）
    y = df['未来3日涨跌'].values.ravel()
    
    print(f"特征列数: {len(feature_cols)}")
    print(f"总样本数: {len(X)}")
    print(f"涨跌分布: 涨={y.sum():.0f}, 跌={len(y)-y.sum():.0f}")
    
    # ===== 滚动预测验证 =====
    y_pred, y_true, y_prob, rounds = walk_forward_validation(X, y, min_train=120, step=10)
    
    # 评估
    correct = (y_pred == y_true).sum()
    accuracy = correct / len(y_true)
    
    tp = ((y_pred == 1) & (y_true == 1)).sum()
    fp = ((y_pred == 1) & (y_true == 0)).sum()
    fn = ((y_pred == 0) & (y_true == 1)).sum()
    tn = ((y_pred == 0) & (y_true == 0)).sum()
    
    precision = tp / (tp + fp + 1e-10)
    recall = tp / (tp + fn + 1e-10)
    f1 = 2 * precision * recall / (precision + recall + 1e-10)
    
    print(f"\n{'='*50}")
    print(f"滚动预测验证结果（共 {rounds} 轮，{len(y_true)} 次预测）")
    print(f"{'='*50}")
    print(f"★ 预测胜率 (Accuracy):  {accuracy * 100:.2f}%")
    print(f"★ 精确率 (Precision):   {precision * 100:.2f}%")
    print(f"★ 召回率 (Recall):      {recall * 100:.2f}%")
    print(f"★ F1分数:               {f1:.4f}")
    print(f"★ 混淆矩阵:             [[{tn} {fp}] [{fn} {tp}]]")
    print(f"{'='*50}")
    
    # ===== 用全部数据训练最终模型 =====
    print("\n用全部数据训练最终模型...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    final_model = train_one_model(X_scaled, y, input_dim=X.shape[1], epochs=300)
    
    # 保存
    torch.save(final_model.state_dict(), "power_market_model.pth")
    with open("scaler.pkl", "wb") as f:
        pickle.dump(scaler, f)
    with open("feature_cols.pkl", "wb") as f:
        pickle.dump(feature_cols, f)
    
    print("模型权重已保存至：power_market_model.pth")
    print("标准化器已保存至：scaler.pkl")
    print("特征列名已保存至：feature_cols.pkl")
    
    return final_model, scaler, feature_cols


# ================== 4. 预测函数 ==================
def predict_today(model_path="power_market_model.pth", 
                  scaler_path="scaler.pkl",
                  feature_cols_path="feature_cols.pkl",
                  latest_data_path="features_for_train.csv"):
    """使用训练好的模型对最新数据进行预测"""
    with open(scaler_path, "rb") as f:
        scaler = pickle.load(f)
    with open(feature_cols_path, "rb") as f:
        feature_cols = pickle.load(f)
    
    df = pd.read_csv(latest_data_path)
    latest = df[feature_cols].iloc[-1:].values
    latest_scaled = scaler.transform(latest)
    
    model = MarketPredictor(input_dim=len(feature_cols))
    model.load_state_dict(torch.load(model_path, weights_only=True))
    model.eval()
    
    with torch.no_grad():
        X_tensor = torch.FloatTensor(latest_scaled)
        prob = model(X_tensor).item()
    
    return prob


if __name__ == "__main__":
    train_model()
    
    print("\n--- 实时预测 ---")
    prob = predict_today()
    direction = "上涨 📈" if prob >= 0.5 else "下跌 📉"
    print(f"模型预测明日电力ETF走势: {direction} (概率: {prob*100:.1f}%)")
