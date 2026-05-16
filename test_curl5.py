"""测试用 Python 原生 socket + SSL 发送 HTTPS 请求"""
import ssl
import socket
import json

host = "push2his.eastmoney.com"
path = "/api/qt/stock/kline/get?fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116&ut=7eea3edcaed734bea9cbfc24409ed989&klt=101&fqt=1&secid=0.159611&beg=20260215&end=20260516"

request = (
    f"GET {path} HTTP/1.1\r\n"
    f"Host: {host}\r\n"
    f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36\r\n"
    f"Referer: https://quote.eastmoney.com/\r\n"
    f"Accept: */*\r\n"
    f"Connection: close\r\n"
    f"\r\n"
)

try:
    # 创建 SSL 上下文
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    
    # 连接
    sock = socket.create_connection((host, 443), timeout=15)
    ssock = ctx.wrap_socket(sock, server_hostname=host)
    
    # 发送请求
    ssock.sendall(request.encode())
    
    # 接收响应
    response = b""
    while True:
        data = ssock.recv(4096)
        if not data:
            break
        response += data
    
    ssock.close()
    
    # 解析 HTTP 响应
    response_str = response.decode("utf-8", errors="replace")
    
    # 分离 header 和 body
    if "\r\n\r\n" in response_str:
        headers, body = response_str.split("\r\n\r\n", 1)
        print(f"状态行: {headers.split(chr(13)+chr(10))[0]}")
        print(f"Body长度: {len(body)}")
        print(f"Body前200: {body[:200]}")
        
        if body:
            data = json.loads(body)
            print(f"rc: {data.get('rc')}")
            if data.get('data') and data['data'].get('klines'):
                print(f"K线条数: {len(data['data']['klines'])}")
                print(f"第一条: {data['data']['klines'][0]}")
            else:
                print(f"data: {str(data.get('data', {}))[:300]}")
    else:
        print(f"响应内容: {response_str[:500]}")
        
except Exception as e:
    print(f"错误: {type(e).__name__}: {e}")
