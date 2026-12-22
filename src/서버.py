"""UI-001·MAP-001 / SPEC-001·SPEC-002 — 로컬 조회 화면 서버. SPEC-003 / IF-001 / M-03 안건 2 — 주문 수신. 실행: python -m src.서버"""
import argparse
import datetime
import json
import pathlib
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from src.저장 import init_db, save_order
from src.정산 import settle
from src.조회 import STATUS_LABEL, query_orders, render_page

ORDER_PATH = "/api/orders"
REQUIRED_FIELDS = ("order_id", "order_date", "amount", "discount_bps", "status")

DEFAULT_DB = pathlib.Path(__file__).resolve().parents[1] / "실행" / "erp.sqlite3"


def handle_get(db_path, query_string):
    """UI-001·MAP-001 / SPEC-001·SPEC-002 — 조회 조건을 확인해 (HTTP 상태, HTML)를 돌려준다."""
    query = parse_qs(query_string)
    date_from, date_to, status = (query.get(k, [""])[0] for k in ("from", "to", "status"))
    try:
        for value in (date_from, date_to):
            if value:
                datetime.date.fromisoformat(value)
        if status and status not in STATUS_LABEL:
            raise ValueError(status)
    except ValueError:
        return 400, render_page(None, None)
    try:
        rows, totals = query_orders(db_path, date_from, date_to, status)
    except sqlite3.Error as e:
        print(f"조회 실패: {e}")
        return 500, render_page(None, None, date_from, date_to, status)
    return 200, render_page(rows, totals, date_from, date_to, status)


def _is_int(value):
    """SPEC-003 / IF-001 / M-03 안건 2 — JSON 정수인지 본다 (참/거짓은 정수로 보지 않는다)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _reject(reasons):
    """SPEC-003 / IF-001 / M-03 안건 2 — 400과 사유 목록.

    IF-001 「오류 기록」의 기록 위치는 미결이라 서버 로그에만 남긴다. 응답 본문은 IF-001의 제안 형태다.
    """
    print("수신 거부: " + " / ".join(reasons), flush=True)
    return 400, {"errors": reasons}


def _check_order(order):
    """SPEC-003 / IF-001 / M-03 안건 2 — IF-001 처리 순서 1·2. 사유 목록을 돌려준다(비면 통과).

    1 형식 검증(필수·형식·날짜·상태·음수) 뒤에 2 길이 검증을 한다. discount_bps의 허용 범위는 IF-001 미결이라 보지 않는다.
    """
    missing = [f"{field}: 필수 항목입니다" for field in REQUIRED_FIELDS if field not in order]
    if missing:
        return missing
    reasons = []
    if not isinstance(order["order_id"], str):
        reasons.append("order_id: 문자열이어야 합니다")
    try:
        datetime.datetime.strptime(order["order_date"], "%Y-%m-%d")
    except (TypeError, ValueError):
        reasons.append("order_date: YYYY-MM-DD 형식의 실제 날짜여야 합니다")
    for field in ("amount", "discount_bps"):
        if not _is_int(order[field]):
            reasons.append(f"{field}: 정수여야 합니다")
    if _is_int(order["amount"]) and order["amount"] < 0:
        reasons.append("amount: 0 이상이어야 합니다")
    if order["status"] not in STATUS_LABEL:
        reasons.append("status: COMPLETED 또는 CANCELLED여야 합니다")
    if reasons:
        return reasons
    if not 1 <= len(order["order_id"]) <= 30:
        reasons.append("order_id: 1~30자여야 합니다")
    return reasons


def _exists(db_path, order_id):
    """SPEC-003 / IF-001 / M-03 안건 2 — IF-001 처리 순서 3. 같은 주문번호가 있는지 읽기 전용으로 본다."""
    uri = pathlib.Path(db_path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as con:
        return con.execute("SELECT 1 FROM TB_ORDER WHERE order_id = ?", (order_id,)).fetchone() is not None


def handle_post(db_path, body):
    """SPEC-003 / IF-001 / M-03 안건 2 — 주문 1건을 받아 (HTTP 상태, 응답 본문)을 돌려준다.

    IF-001 처리 순서대로 형식 → 길이 → 중복 → 저장 → 응답이며 앞 단계에서 걸리면 뒤 단계를 하지 않는다.
    201·409의 응답 본문과 저장 중 실패의 응답 코드는 IF-001 미결이라 본문을 비우고 500을 임시로 쓴다.
    """
    try:
        order = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return _reject([f"body: JSON으로 읽을 수 없습니다 ({e})"])
    if not isinstance(order, dict):
        return _reject(["body: 주문 객체 1개여야 합니다"])
    reasons = _check_order(order)
    if reasons:
        return _reject(reasons)
    try:
        if _exists(db_path, order["order_id"]):
            return 409, None
        save_order(db_path, order, settle(order["amount"], order["discount_bps"], order["status"]))
    except sqlite3.Error as e:
        print(f"수신 저장 실패: {e}", flush=True)
        return 500, None
    return 201, None


class Server(ThreadingHTTPServer):
    """UI-001·MAP-001 — 포트가 사용 중이면 시작하지 않는다(PGM-001)."""
    allow_reuse_address = False


def make_server(db_path, port):
    """UI-001·MAP-001 / IF-001 — 127.0.0.1에만 여는 서버를 만든다 (GET / 과 POST /api/orders)."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            """UI-001·MAP-001 — GET / 만 화면을 돌려준다 (수신은 do_POST)."""
            url = urlsplit(self.path)
            if url.path != "/":
                self.send_error(404)
                return
            code, page = handle_get(db_path, url.query)
            data = page.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            """SPEC-003 / IF-001 / M-03 안건 2 — POST /api/orders로 주문 1건을 받는다."""
            if urlsplit(self.path).path != ORDER_PATH:
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length") or 0)
            code, payload = handle_post(db_path, self.rfile.read(length))
            data = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            if data:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return Server(("127.0.0.1", port), Handler)


def main(argv=None):
    """UI-001·MAP-001 — 포트·DB 파일 인수를 받아 기동한다. DB가 없으면 빈 DB를 만든다."""
    parser = argparse.ArgumentParser(prog="python -m src.서버")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", type=pathlib.Path, default=DEFAULT_DB)
    args = parser.parse_args(argv)
    if not args.db.exists():
        args.db.parent.mkdir(parents=True, exist_ok=True)
        init_db(args.db)
    with make_server(args.db, args.port) as server:
        print(f"http://127.0.0.1:{args.port}/  (DB: {args.db}, 종료: Ctrl+C)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
