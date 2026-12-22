"""SPEC-003 / IF-001 수신 + UI-001 화면 (근거 M-03). 표준 라이브러리만 사용. 실행: python -m src.서버 [포트] [DB경로]"""
import json, sys, html, datetime, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from src.저장 import 연결, 저장, 중복주문
from src.조회 import 조회, 합계

DB = os.environ.get("ERP_DB", "실행/주문.sqlite3")
LOG = os.environ.get("ERP_LOG", "실행/연계오류.log")
상태표기 = {"COMPLETED": "완료", "CANCELLED": "취소"}   # CR-001 반영 시 "취소(정산 제외)"

def 검증(body: bytes) -> dict:
    try:
        o = json.loads(body.decode("utf-8"))
    except Exception:
        raise ValueError("잘못된 JSON")
    if not isinstance(o, dict): raise ValueError("객체가 아님")
    for k in ("order_id", "order_date", "amount", "discount_bps", "status"):
        if k not in o: raise ValueError(f"필드 누락 {k}")
    oid = o["order_id"]
    if not isinstance(oid, str) or " " in oid or not (1 <= len(oid) <= 30): raise ValueError("주문번호 형식/길이")
    try: datetime.date.fromisoformat(o["order_date"])
    except Exception: raise ValueError("날짜 형식")
    if not isinstance(o["amount"], int) or isinstance(o["amount"], bool) or o["amount"] < 0: raise ValueError("금액 음수/형식")
    if not isinstance(o["discount_bps"], int) or not (0 <= o["discount_bps"] <= 10000): raise ValueError("할인율 범위")
    if o["status"] not in ("COMPLETED", "CANCELLED"): raise ValueError("상태 값")
    return o

def 오류기록(msg: str):
    os.makedirs(os.path.dirname(LOG) or ".", exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')}\t{msg}\n")

class H(BaseHTTPRequestHandler):
    def _send(self, code, obj=None, body=None, ctype="application/json"):
        data = body if body is not None else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *a): pass

    def do_POST(self):
        if urlparse(self.path).path != "/api/orders": return self._send(404, {"error": "not found"})
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            o = 검증(body)
        except ValueError as e:
            오류기록(f"400\t{e}\t{body[:200]!r}"); return self._send(400, {"error": str(e)})
        con = 연결(DB)
        try:
            저장(con, o)
        except 중복주문:
            오류기록(f"409\t중복 {o['order_id']}"); return self._send(409, {"error": "duplicate", "order_id": o["order_id"]})
        finally:
            con.close()
        self._send(201, {"order_id": o["order_id"], "result": "created"})

    def do_GET(self):
        u = urlparse(self.path)
        if u.path != "/": return self._send(404, {"error": "not found"})
        q = parse_qs(u.query)
        시작 = q.get("from", [""])[0] or None; 종료 = q.get("to", [""])[0] or None; 상태 = q.get("status", ["전체"])[0]
        try:
            con = 연결(DB); rows = 조회(con, 시작, 종료, 상태); con.close(); err = None
        except Exception as e:
            rows, err = [], str(e)
        t = 합계(rows)
        def td(v): return f"<td>{html.escape(str(v))}</td>"
        trs = "".join("<tr>" + td(r["주문번호"]) + td(상태표기.get(r["주문상태"], r["주문상태"])) + td(f"{r['주문금액']:,}")
                      + td(f"{r['할인율']//100}%") + td(f"{r['할인금액']:,}") + td(f"{r['정산금액']:,}") + "</tr>" for r in rows)
        if err: 본문 = "<p class=err>주문 정보를 불러오지 못했습니다.</p>"
        elif not rows: 본문 = "<p class=empty>조회할 주문이 없습니다.</p>"
        else: 본문 = (f"<table><tr><th>주문번호</th><th>주문상태</th><th>주문금액</th><th>할인율</th><th>할인금액</th><th>정산금액</th></tr>{trs}"
                     f"<tr class=sum><td>합계</td><td>{t['건수']}건</td><td>{t['주문금액']:,}</td><td>—</td><td>{t['할인금액']:,}</td><td>{t['정산금액']:,}</td></tr></table>")
        sel = "".join(f"<option {'selected' if 상태==s else ''}>{s}</option>" for s in ("전체", "완료", "취소"))
        page = f"""<!doctype html><html lang=ko><meta charset=utf-8><title>주문정산관리</title>
<style>body{{font-family:sans-serif;margin:2rem}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:.4rem .8rem;text-align:right}}th{{background:#112E43;color:#fff}}td:first-child,td:nth-child(2){{text-align:left}}.sum td{{font-weight:bold;background:#EFF4F7}}</style>
<h1>주문정산관리</h1>
<form method=get>주문일 <input type=date name=from value="{시작 or ''}"> ~ <input type=date name=to value="{종료 or ''}">
 주문상태 <select name=status>{sel}</select> <button>조회</button></form>{본문}</html>"""
        self._send(200, body=page.encode("utf-8"), ctype="text/html")

def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    global DB
    if len(sys.argv) > 2: DB = sys.argv[2]
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    연결(DB).close()
    print(f"ERP 서버 http://127.0.0.1:{port}/  DB={DB}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()

if __name__ == "__main__":
    main()
