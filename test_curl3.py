"""测试多种方式调用 curl.exe"""
import subprocess
import json
import sys

url = "https://push2his.eastmoney.com/api/qt/stock/kline/get?fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116&ut=7eea3edcaed734bea9cbfc24409ed989&klt=101&fqt=1&secid=0.159611&beg=20260215&end=20260516"

# 方法1: 直接调用 curl.exe，不经过 shell
print("=" * 60)
print("方法1: subprocess.run 直接调用 curl.exe")
try:
    result = subprocess.run(
        ["curl.exe", "--noproxy", "*", "-s", url],
        capture_output=True,
        text=True,
        timeout=30
    )
    print(f"  返回码: {result.returncode}")
    print(f"  stdout长度: {len(result.stdout)}")
    if result.stdout:
        data = json.loads(result.stdout)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"  失败: {e}")

# 方法2: 用 cmd.exe /c，URL 用 ^ 转义 &
print("=" * 60)
print("方法2: cmd.exe /c 带 ^ 转义")
try:
    escaped_url = url.replace("&", "^&")
    cmd = f'cmd.exe /c curl.exe --noproxy * -s "{escaped_url}"'
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
        shell=True
    )
    print(f"  返回码: {result.returncode}")
    print(f"  stdout长度: {len(result.stdout)}")
    if result.stdout:
        data = json.loads(result.stdout)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"  失败: {e}")

# 方法3: 用 Popen 直接启动 cmd.exe
print("=" * 60)
print("方法3: Popen 直接启动 cmd.exe")
try:
    escaped_url = url.replace("&", "^&")
    proc = subprocess.Popen(
        ["cmd.exe", "/c", "curl.exe", "--noproxy", "*", "-s", escaped_url],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    stdout, stderr = proc.communicate(timeout=30)
    print(f"  返回码: {proc.returncode}")
    print(f"  stdout长度: {len(stdout)}")
    if stdout:
        data = json.loads(stdout)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"  失败: {e}")

# 方法4: 用 Popen 直接启动 curl.exe
print("=" * 60)
print("方法4: Popen 直接启动 curl.exe")
try:
    proc = subprocess.Popen(
        ["curl.exe", "--noproxy", "*", "-s", url],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    stdout, stderr = proc.communicate(timeout=30)
    print(f"  返回码: {proc.returncode}")
    print(f"  stdout长度: {len(stdout)}")
    if stdout:
        data = json.loads(stdout)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"  失败: {e}")
