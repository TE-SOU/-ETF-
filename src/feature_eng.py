"""
特征工程核心模块（增强版）
读取历史 K 线，计算丰富的技术指标并生成标签
使用 DeepSeek API 分析新闻情绪作为真实情绪特征
"""
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def create_features(csv_path="159611_电力ETF广发_K线数据.csv",
                    use_real_sentiment=True):
    """
    增强版特征工程：计算更多有预测力的技术指标
    
    参数:
        csv_path: 原始K线数据CSV文件路径
        use_real_sentiment: 是否使用DeepSeek真实情绪得分（否则用模拟值）
    返回:
        DataFrame: 包含特征和标签的训练数据
    """
    print(f"正在读取 {csv_path} 进行特征工程计算...")
    
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"读取 CSV 失败，请检查文件名是否正确：{e}")
        return None
    
    # 确保日期升序排列
    df['日期'] = pd.to_datetime(df['日期'])
    df = df.sort_values('日期').reset_index(drop=True)
    
    # ================== 1. 基础价格特征 ==================
    df['当日涨跌幅'] = df['收盘'].pct_change()
    df['当日涨跌额'] = df['收盘'] - df['收盘'].shift(1)
    
    # ================== 2. 移动平均线特征 ==================
    for window in [3, 5, 10, 20]:
        df[f'MA{window}'] = df['收盘'].rolling(window=window).mean()
        # 价格与均线的偏离度（重要特征！）
        df[f'偏离度_{window}'] = (df['收盘'] - df[f'MA{window}']) / df[f'MA{window}']
    
    # ================== 3. 动量特征 ==================
    for period in [3, 5, 10]:
        df[f'{period}日动量'] = df['收盘'] - df['收盘'].shift(period)
        df[f'{period}日涨跌幅'] = df['收盘'].pct_change(period)
    
    # ================== 4. 波动率特征 ==================
    df['5日波动率'] = df['当日涨跌幅'].rolling(window=5).std()
    df['10日波动率'] = df['当日涨跌幅'].rolling(window=10).std()
    
    # ================== 5. 成交量特征 ==================
    df['成交量变化率'] = df['成交量'].pct_change()
    df['成交量MA5'] = df['成交量'].rolling(window=5).mean()
    df['量价比'] = df['成交量变化率'] / (df['当日涨跌幅'].abs() + 1e-10)
    
    # ================== 6. 价格位置特征 ==================
    df['当日振幅'] = (df['最高'] - df['最低']) / df['开盘']
    df['价格位置'] = (df['收盘'] - df['最低']) / (df['最高'] - df['最低'] + 1e-10)
    df['上影线'] = (df['最高'] - df['收盘']) / (df['最高'] - df['最低'] + 1e-10)
    df['下影线'] = (df['收盘'] - df['最低']) / (df['最高'] - df['最低'] + 1e-10)
    
    # ================== 7. RSI 相对强弱指标 ==================
    delta = df['收盘'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / (loss + 1e-10)
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # ================== 8. MACD 指标 ==================
    ema12 = df['收盘'].ewm(span=12).mean()
    ema26 = df['收盘'].ewm(span=26).mean()
    df['MACD_DIF'] = ema12 - ema26
    df['MACD_DEA'] = df['MACD_DIF'].ewm(span=9).mean()
    df['MACD柱'] = 2 * (df['MACD_DIF'] - df['MACD_DEA'])
    
    # ================== 9. 布林带特征 ==================
    df['BB_MA'] = df['收盘'].rolling(window=20).mean()
    bb_std = df['收盘'].rolling(window=20).std()
    df['BB_上轨'] = df['BB_MA'] + 2 * bb_std
    df['BB_下轨'] = df['BB_MA'] - 2 * bb_std
    df['BB_宽度'] = (df['BB_上轨'] - df['BB_下轨']) / df['BB_MA']
    df['BB_位置'] = (df['收盘'] - df['BB_下轨']) / (df['BB_上轨'] - df['BB_下轨'] + 1e-10)
    
    # ================== 10. 煤炭价格特征（电力成本代理） ==================
    try:
        from src.coal_data import add_coal_features
        print("\n正在获取煤炭指数数据作为电力成本代理...")
        df = add_coal_features(df)
    except Exception as e:
        print(f"煤炭数据获取失败 ({e})，跳过")
        df['煤炭收盘'] = 0
        df['煤炭涨跌幅'] = 0
        df['煤炭_电力比价'] = 0
        df['煤炭5日涨跌幅'] = 0
        df['煤炭10日涨跌幅'] = 0
    
    # ================== 11. LLM情绪得分（真实 DeepSeek API） ==================
    if use_real_sentiment:
        try:
            # 先检查是否有缓存的情绪数据
            sentiment_csv = "news_sentiment.csv"
            if os.path.exists(sentiment_csv):
                print(f"\n发现缓存的情绪数据文件 {sentiment_csv}，尝试直接加载...")
                cached_sentiment = pd.read_csv(sentiment_csv)
                cached_sentiment['日期'] = pd.to_datetime(cached_sentiment['日期'])
                # 检查缓存是否及时（最近7天内有数据）
                latest_cache_date = cached_sentiment['日期'].max()
                days_since_cache = (datetime.now() - latest_cache_date).days
                if days_since_cache <= 7:
                    print(f"情绪数据缓存有效（最近更新: {latest_cache_date.date()}），直接复用")
                    sentiment_df = cached_sentiment
                else:
                    print(f"情绪数据缓存已过期（{days_since_cache}天前），重新获取...")
                    from src.news_fetcher import get_daily_news_sentiment
                    sentiment_df = get_daily_news_sentiment(symbol="159611", days=90)
            else:
                from src.news_fetcher import get_daily_news_sentiment
                print("\n正在通过 DeepSeek API 获取真实新闻情绪数据...")
                sentiment_df = get_daily_news_sentiment(symbol="159611", days=90)
            
            if not sentiment_df.empty:
                # 将情绪得分合并到K线数据中（按日期匹配）
                df = df.merge(sentiment_df[['日期', '情绪得分', '新闻条数']], 
                             on='日期', how='left')
                
                # 没有新闻的交易日，用前一天的新闻情绪填充（最多前推3天）
                df['情绪得分'] = df['情绪得分'].ffill(limit=3)
                df['新闻条数'] = df['新闻条数'].fillna(0).astype(int)
                
                # 仍然有缺失的日期（连续多日无新闻），用中性值0填充
                df['情绪得分'] = df['情绪得分'].fillna(0.0)
                
                print(f"情绪得分统计: 均值={df['情绪得分'].mean():.4f}, "
                      f"标准差={df['情绪得分'].std():.4f}")
                print(f"有新闻的交易日: {(df['新闻条数'] > 0).sum()}/{len(df)}")
            else:
                print("未获取到新闻情绪数据，使用模拟值作为备用")
                df = _add_simulated_sentiment(df)
        except Exception as e:
            print(f"获取真实情绪数据失败 ({e})，使用模拟值作为备用")
            df = _add_simulated_sentiment(df)
    else:
        df = _add_simulated_sentiment(df)
    
    # ================== 11. 标签：预测未来N日涨跌 ==================
    # 主要标签：明日涨跌
    df['未来1日涨跌'] = (df['收盘'].shift(-1) > df['收盘']).astype(int)
    # 辅助标签：未来3日涨跌（更稳定，相关性更高）
    df['未来3日涨跌'] = (df['收盘'].shift(-3) > df['收盘']).astype(int)
    # 未来5日涨跌（中期趋势）
    df['未来5日涨跌'] = (df['收盘'].shift(-5) > df['收盘']).astype(int)

    
    # 清洗 NaN
    df = df.dropna().reset_index(drop=True)
    
    # 保存特征矩阵供训练使用
    df.to_csv("features_for_train.csv", index=False)
    
    return df


def _add_simulated_sentiment(df):
    """备用方案：使用模拟情绪得分（当真实API不可用时）"""
    print("  使用模拟情绪得分（备用方案）...")
    np.random.seed(42)
    df['情绪得分'] = df['当日涨跌幅'].shift(1).apply(
        lambda x: 0.3 if (x is not None and x > 0) else (-0.3 if (x is not None and x < 0) else 0)
    )
    df['情绪得分'] += np.random.uniform(-0.15, 0.15, size=len(df))
    df['情绪得分'] = df['情绪得分'].clip(-1.0, 1.0)
    df['新闻条数'] = 0
    return df



def get_feature_columns():
    """返回用于训练的特征列名列表"""
    return [
        # 价格与均线
        '收盘', 'MA3', 'MA5', 'MA10', 'MA20',
        '偏离度_3', '偏离度_5', '偏离度_10', '偏离度_20',
        # 动量
        '3日动量', '5日动量', '10日动量',
        '3日涨跌幅', '5日涨跌幅', '10日涨跌幅',
        # 波动率
        '5日波动率', '10日波动率',
        # 成交量
        '成交量变化率', '量价比',
        # 价格形态
        '当日振幅', '价格位置', '上影线', '下影线',
        # 技术指标
        'RSI', 'MACD_DIF', 'MACD柱', 'BB_位置', 'BB_宽度',
        # LLM情绪（来自DeepSeek API分析新闻）
        '情绪得分', '新闻条数',
        # 煤炭价格特征（电力成本代理）
        '煤炭收盘', '煤炭涨跌幅', '煤炭_电力比价',
        '煤炭5日涨跌幅', '煤炭10日涨跌幅',
    ]


if __name__ == "__main__":
    processed_df = create_features()
    
    if processed_df is not None:
        print("\n--- 特征工程处理成功！---")
        feature_cols = get_feature_columns()
        # 只保留存在的特征列
        feature_cols = [col for col in feature_cols if col in processed_df.columns]
        
        show_cols = ['日期', '收盘', 'RSI', 'MACD_DIF', 'BB_位置', '情绪得分', '未来1日涨跌']

        print(processed_df[show_cols].head(10))
        print(f"\n最终生成的训练矩阵形状: {processed_df.shape} (行, 列)")
        print(f"特征数量: {len(feature_cols)}")
        
        # 保存
        processed_df.to_csv("features_for_train.csv", index=False)
        print("超级特征矩阵已成功导出至：features_for_train.csv")
