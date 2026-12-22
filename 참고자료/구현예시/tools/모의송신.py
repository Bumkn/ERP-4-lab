"""OMS 역할. 주문4건.json을 한 건씩 POST한다. 실행: python tools/모의송신.py [URL] [JSON경로]"""
import json, sys, urllib.request, urllib.error

def 전송(url: str, order: dict) -> tuple[int, str]:
    req = urllib.request.Request(url, data=json.dumps(order).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req) as r: return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e: return e.code, e.read().decode("utf-8")

if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/api/orders"
    path = sys.argv[2] if len(sys.argv) > 2 else "raw/연계/주문4건.json"
    with open(path, encoding="utf-8") as f: orders = json.load(f)
    if isinstance(orders, dict): orders = [orders]
    for o in orders:
        code, body = 전송(url, o); print(o["order_id"], code, body)
