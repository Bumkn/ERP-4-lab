"""IT-001 공통 전제 / IF-001 — 주문4건.json을 POST /api/orders로 한 건씩 보내는 모의 송신기.

교육·보조 스크립트이며 운영 이관 대상이 아니다 (CLAUDE.md 7항). 지급물 raw/연계/는 읽기만 한다.
"""
import argparse
import json
import pathlib
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_FILE = ROOT / "raw" / "연계" / "주문4건.json"


def send(base, order, timeout=5):
    """IF-001 — 주문 한 건을 POST /api/orders로 보내고 (응답 코드, 본문)을 돌려준다."""
    request = urllib.request.Request(
        f"{base}/api/orders", method="POST",
        data=json.dumps(order, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.read().decode("utf-8")


def main(argv=None):
    """IT-001 공통 전제 — 파일의 주문을 차례로 한 건씩 보내고 응답 코드를 출력한다."""
    parser = argparse.ArgumentParser(prog="python tools/모의송신.py")
    parser.add_argument("--base", default="http://127.0.0.1:8765", help="서버 주소")
    parser.add_argument("--file", type=pathlib.Path, default=DEFAULT_FILE, help="주문 JSON 배열 파일")
    args = parser.parse_args(argv)
    orders = json.loads(args.file.read_text(encoding="utf-8"))
    if isinstance(orders, dict):
        orders = [orders]
    for order in orders:
        code, body = send(args.base, order)
        print(f"{order.get('order_id', '?')}: {code} {body}".rstrip(), flush=True)


if __name__ == "__main__":
    main()
