"""测试 curl 获取东方财富 K 线数据"""
import subprocess
import json
import sys

# 用列表形式避免 shell 解析问题
url = "https://push2his.eastmoney.com/api/qt/stock/kline/get?fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116&ut=7eea3edcaed734bea9cbfc24409ed989&klt=101&fqt=1&secid=0.159611&beg=20260215&end=20260516"

# 方法1: 用列表参数（不经过 shell）
try:
    result = subprocess.run(
        ["curl.exe", "--noproxy", "*", "-s", url],
        capture_output=True,
        text=True,
        timeout=30
    )
    print(f"方法1 - 列表参数:")
    print(f"  返回码: {result.returncode}")
    print(f"  stdout长度: {len(result.stdout)}")
    print(f"  stderr: {result.stderr[:200] if result.stderr else '无'}")
    if result.stdout:
        data = json.loads(result.stdout)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"方法1 失败: {e}")

# 方法2: 用 shell=True 但用 cmd /c
try:
    cmd = f'cmd.exe /c curl.exe --noproxy * -s "{url}"'
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
        shell=True
    )
    print(f"\n方法2 - cmd /c:")
    print(f"  返回码: {result.returncode}")
    print(f"  stdout长度: {len(result.stdout)}")
    print(f"  stderr: {result.stderr[:200] if result.stderr else '无'}")
    if result.stdout:
        data = json.loads(result.stdout)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"方法2 失败: {e}")
