"""测试用 .bat 文件方式调用 curl"""
import subprocess
import json
import os

url = "https://push2his.eastmoney.com/api/qt/stock/kline/get?fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116&ut=7eea3edcaed734bea9cbfc24409ed989&klt=101&fqt=1&secid=0.159611&beg=20260215&end=20260516"

# 方法5: 用 os.system
print("=" * 60)
print("方法5: os.system")
try:
    escaped_url = url.replace("&", "^&")
    rc = os.system(f'cmd.exe /c curl.exe --noproxy * -s "{escaped_url}" > test_os.txt')
    print(f"  返回码: {rc}")
    with open("test_os.txt", "r", encoding="utf-8") as f:
        content = f.read()
    print(f"  文件长度: {len(content)}")
    if content:
        data = json.loads(content)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"  失败: {e}")

# 方法6: 写 .bat 文件执行
print("=" * 60)
print("方法6: .bat 文件")
try:
    bat_content = f'@echo off\ncurl.exe --noproxy * -s "{url}" > test_bat.txt\n'
    with open("test_curl.bat", "w") as f:
        f.write(bat_content)
    result = subprocess.run(
        ["cmd.exe", "/c", "test_curl.bat"],
        capture_output=True,
        text=True,
        timeout=30
    )
    print(f"  返回码: {result.returncode}")
    with open("test_bat.txt", "r", encoding="utf-8") as f:
        content = f.read()
    print(f"  文件长度: {len(content)}")
    if content:
        data = json.loads(content)
        print(f"  rc: {data.get('rc')}")
        if data.get('data') and data['data'].get('klines'):
            print(f"  K线条数: {len(data['data']['klines'])}")
        else:
            print(f"  data: {str(data.get('data', {}))[:200]}")
except Exception as e:
    print(f"  失败: {e}")
finally:
    if os.path.exists("test_curl.bat"):
        os.remove("test_curl.bat")
