"""UI-001·MAP-001 / SPEC-001·SPEC-002 — 로컬 조회 화면 서버 (GET / 만). 실행: python -m src.서버"""
import argparse
import datetime
import pathlib
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from src.저장 import init_db
from src.조회 import STATUS_LABEL, query_orders, render_page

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


class Server(ThreadingHTTPServer):
    """UI-001·MAP-001 — 포트가 사용 중이면 시작하지 않는다(PGM-001)."""
    allow_reuse_address = False


def make_server(db_path, port):
    """UI-001·MAP-001 — 127.0.0.1에만 여는 서버를 만든다."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            """UI-001·MAP-001 — GET / 만 화면을 돌려준다."""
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
