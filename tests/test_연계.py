"""SPEC-003 · IF-001 / M-03 안건1·2 — IT-01 · IT-02 · IT-03 (wiki/2_설계/IT-001.md, 검사기준)."""
import json
import pathlib
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import closing
from datetime import datetime

from src.서버 import make_server
from src.저장 import init_db

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "실행"
ORDERS = json.loads((ROOT / "raw" / "연계" / "주문4건.json").read_text(encoding="utf-8"))
ERROR_ORDER = json.loads((ROOT / "raw" / "연계" / "오류주문.json").read_text(encoding="utf-8"))

# 제안요청서.pdf p1 RFP-01의 여섯 항목 (질의대장 Q-005의 근거 원문, Q-005는 OPEN)
HEADERS = ["주문번호", "주문상태", "주문금액", "할인율", "할인금액", "정산금액"]

# 주문번호 + UI-001 「표본 기대 표시」의 다섯 열, order_id 오름차순
EXPECTED_ROWS = [
    ["O1001", "완료", "100,000", "0%", "0", "100,000"],
    ["O1002", "완료", "150,000", "10%", "15,000", "135,000"],
    ["O1003", "취소(정산 제외)", "90,000", "5%", "0", "0"],
    ["O1004", "완료", "1,005", "10%", "101", "904"],
]


def cells(row_html):
    """IT-01 — 한 행의 <th>·<td> 내용을 차례로 뽑는다."""
    return [c.strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row_html, re.S)]


class 연계시험(unittest.TestCase):
    """IT-01~03 — 시험마다 실행/ 아래 새 빈 DB와 새 서버를 쓴다 (IT-001.md 공통 전제)."""

    def setUp(self):
        """IT-001 공통 전제 — 격리된 빈 DB. 기존 DB 파일은 건드리지 않는다 (수행기준 4~5교시)."""
        RUN_DIR.mkdir(exist_ok=True)
        self.db = RUN_DIR / f"연계_{datetime.now():%Y%m%d_%H%M%S_%f}.sqlite3"
        self.assertFalse(self.db.exists(), f"시험 DB가 이미 있다: {self.db}")
        init_db(self.db)
        self.server = make_server(self.db, 0)  # 0 = 빈 포트를 OS가 고른다
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def post_body(self, body):
        """IF-001 — 본문을 그대로 POST /api/orders로 보내고 응답 코드를 돌려준다."""
        request = urllib.request.Request(
            f"{self.base}/api/orders", method="POST", data=body,
            headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status
        except urllib.error.HTTPError as error:
            error.close()
            return error.code

    def post_order(self, order):
        """IF-001 — 주문 한 건을 JSON으로 보내고 응답 코드를 돌려준다."""
        return self.post_body(json.dumps(order, ensure_ascii=False).encode("utf-8"))

    def counts(self):
        """IT-001 확인 질의 — (TB_ORDER, TB_SETTLEMENT) 행 수."""
        with closing(sqlite3.connect(self.db)) as con:
            return tuple(con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                         for t in ("TB_ORDER", "TB_SETTLEMENT"))

    def order_row(self, order_id):
        """IT-02 확인 질의 — 한 주문의 (원금, 정산액)."""
        with closing(sqlite3.connect(self.db)) as con:
            return con.execute(
                "SELECT o.amount, s.settlement_amount FROM TB_ORDER o"
                " JOIN TB_SETTLEMENT s USING (order_id) WHERE o.order_id = ?", (order_id,)).fetchone()

    def send_four(self):
        """IT-02·IT-03 전제 — IT-01과 같이 주문4건을 한 건씩 보내 4행을 만든다."""
        self.assertEqual([self.post_order(o) for o in ORDERS], [201, 201, 201, 201])
        self.assertEqual(self.counts(), (4, 4))

    def test_it01_four_orders_then_six_columns(self):
        """SPEC-003 · IF-001 / M-03 안건2 — IT-01: 201 4회, 두 테이블 4행, 화면 여섯 열."""
        self.send_four()
        with urllib.request.urlopen(f"{self.base}/", timeout=5) as response:
            self.assertEqual(response.status, 200)
            page = response.read().decode("utf-8")
        rows = [cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S)]
        self.assertEqual(rows[0], HEADERS)
        self.assertEqual(rows[1:5], EXPECTED_ROWS)

    def test_it02_duplicate_keeps_amounts(self):
        """SPEC-003 · IF-001 / M-03 안건2 — IT-02: O1004 재전송은 409, 1005·904와 행 수 유지."""
        self.send_four()
        self.assertEqual(self.post_order(ORDERS[3]), 409)  # O1004
        self.assertEqual(self.order_row("O1004"), (1005, 904))
        self.assertEqual(self.counts(), (4, 4))

    def test_it03_invalid_requests_rejected(self):
        """SPEC-003 · IF-001 / M-03 안건1·2 — IT-03: 음수·필드 누락·잘못된 JSON은 400, 4행 유지."""
        self.send_four()
        missing_field = {k: v for k, v in ERROR_ORDER.items() if k != "status"} | {"order_id": "O1006", "amount": 1000}
        self.assertEqual(self.post_order(ERROR_ORDER), 400)              # amount -1 (오류주문.json)
        self.assertEqual(self.post_order(missing_field), 400)            # status 없음
        self.assertEqual(self.post_body(b'{"order_id": "O1007",'), 400)  # 잘못된 JSON
        self.assertEqual(self.counts(), (4, 4))

    def test_it03_order_id_length_boundary(self):
        """SPEC-003 · IF-001 / M-03 안건1 — IT-03 경계: 별도 빈 DB에서 30자는 201, 31자는 400."""
        base_order = {**ORDERS[0], "order_date": "2026-11-05"}
        self.assertEqual(self.post_order({**base_order, "order_id": "O" * 30}), 201)
        self.assertEqual(self.post_order({**base_order, "order_id": "O" * 31}), 400)
        self.assertEqual(self.counts(), (1, 1))


if __name__ == "__main__":
    unittest.main()
