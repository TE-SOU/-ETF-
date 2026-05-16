"""检查代理设置并测试DeepSeek连接"""
import os
import requests

# 查看当前代理设置
print("=== 当前环境变量中的代理设置 ===")
for key in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']:
    val = os.environ.get(key, '(未设置)')
    print(f'{key}={val}')

# 清除代理
for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
    os.environ.pop(key, None)
os.environ["no_proxy"] = "*"

# 强制 requests 不使用代理
session = requests.Session()
session.trust_env = False

print("\n=== 清除代理后测试 DeepSeek API ===")
try:
    r = session.get('https://api.deepseek.com', timeout=10, verify=False)
    print(f'连接成功: {r.status_code}')
except Exception as e:
    print(f'连接失败: {e}')

# 再测试带路径的
print("\n=== 测试 API 端点 ===")
try:
    headers = {
        "Authorization": "Bearer sk-e383cd0315a949758854ad8c4dd21eff",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是一个量化分析师"},
            {"role": "user", "content": "测试连接"}
        ],
        "temperature": 0.0,
    }
    r = session.post(
        'https://api.deepseek.com/chat/completions',
        headers=headers,
        json=payload,
        timeout=15
    )
    print(f'状态码: {r.status_code}')
    print(f'响应: {r.text[:200]}')
except Exception as e:
    print(f'API调用失败: {e}')
