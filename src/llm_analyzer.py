"""
LLM 情感分析模块
使用 DeepSeek API 分析新闻标题对电力板块的情绪影响
"""
import json
import os
import requests
from dotenv import load_dotenv

# 加载 .env 配置文件（保护 API Key 安全）
load_dotenv()

# 临时清除代理设置，避免代理干扰
for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
    os.environ.pop(key, None)
os.environ["no_proxy"] = "*"

# 强制 requests 不使用代理
requests.packages.urllib3.disable_warnings()
_session = requests.Session()
_session.trust_env = False

# ================== 1. 基础配置 ==================
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")



def analyze_news_sentiment(news_title: str) -> float:
    """
    轻量化核心：输入一条电力新闻，直接让 DeepSeek 返回一个情绪得分（数字）
    
    参数:
        news_title: 新闻标题文本
    返回:
        float: [-1.0, 1.0] 之间的情绪得分，-1 极端利空，0 中性，1 极端利好
    """
    if not DEEPSEEK_API_KEY:
        print("警告：未配置 DEEPSEEK_API_KEY，返回默认值 0.0")
        return 0.0

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    
    # 设定严格的系统提示词，强迫大模型只输出数字，方便我们后续做特征工程
    system_prompt = (
        "你是一个深耕中国 A 股电力板块的量化分析师。请分析用户提供的新闻，"
        "判断其对电力 ETF (159611) 短期走势的影响。"
        "严格要求：只能输出一个 [-1.0 到 1.0] 之间的浮点数，"
        "其中 -1.0 代表极端利空，0.0 代表中性，1.0 代表极端利好。不要带有任何解释或标点。"
    )
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": news_title}
        ],
        "temperature": 0.0,  # 设为 0，确保大模型的输出高度稳定
    }
    
    try:
        response = _session.post(
            f"{DEEPSEEK_BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
            timeout=15
        )

        response.raise_for_status()
        result = response.json()
        
        # 拿到 AI 返回的字符串，强转成浮点数
        score_str = result["choices"][0]["message"]["content"].strip()
        score = float(score_str)
        # 确保得分在 [-1, 1] 范围内
        score = max(-1.0, min(1.0, score))
        return score
    except (ValueError, TypeError, KeyError) as e:
        # AI 返回了非数字内容或 JSON 解析错误
        print(f"API 返回格式异常 ({e})，返回 0.0")
        return 0.0
    except Exception as e:
        # 如果调用失败，默认返回中性分 0.0，保证程序不崩溃
        print(f"API 调用异常 ({e})，默认返回 0.0")
        return 0.0


# ================== 2. 本地轻量化测试 ==================
if __name__ == "__main__":
    # 测试案例 1：明显的利好新闻
    test_news_1 = "国家能源局：拟加快新型电力系统建设，全面推进算电协同与虚拟电厂并网"
    score_1 = analyze_news_sentiment(test_news_1)
    print(f"新闻 1: {test_news_1}\n★ 情感得分: {score_1}\n")
    
    # 测试案例 2：明显的利空新闻
    test_news_2 = "某电力龙头企业一季度遭遇极枯水期，发电量同比大幅下滑 20%"
    score_2 = analyze_news_sentiment(test_news_2)
    print(f"新闻 2: {test_news_2}\n★ 情感得分: {score_2}\n")
