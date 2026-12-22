"""SPEC-001 · SPEC-002 / M-01 안건1, M-02 안건1 — UT-01, UT-02 (wiki/2_설계/UT-001.md)."""
import pathlib
import sqlite3
import tempfile
import unittest
from contextlib import closing

from src.정산 import settle

RUN_DIR = pathlib.Path(__file__).resolve().parents[1] / "실행"


class SettlementTest(unittest.TestCase):
    def test_ut01_round_discount_first(self):
        """SPEC-001 / M-01 안건1 — UT-01 (O1004)."""
        discount, settlement = settle(1005, 1000, "COMPLETED")
        self.assertEqual(discount, 101)
        self.assertEqual(settlement, 904)

    def test_ut02_cancelled_keeps_amount(self):
        """SPEC-002 / M-02 안건1 — UT-02 (O1003). 원금·상태 보존은 저장 뒤 조회로 확인."""
        from src.저장 import init_db, save_order  # UT-01이 저장 모듈에 매이지 않게 여기서 가져온다

        order = {"order_id": "O1003", "order_date": "2026-11-03", "amount": 90000,
                 "discount_bps": 500, "status": "CANCELLED"}
        result = settle(order["amount"], order["discount_bps"], order["status"])
        RUN_DIR.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUN_DIR) as tmp:
            db = pathlib.Path(tmp) / "ut02.sqlite3"
            init_db(db)
            save_order(db, order, result)
            with closing(sqlite3.connect(db)) as con:
                row = con.execute(
                    "SELECT o.amount, o.status, s.discount_amount, s.settlement_amount"
                    " FROM TB_ORDER o JOIN TB_SETTLEMENT s USING (order_id)"
                    " WHERE o.order_id = 'O1003'").fetchone()
        self.assertIsNotNone(row)
        amount, status, discount, settlement = row
        self.assertEqual(amount, 90000)
        self.assertEqual(status, "CANCELLED")
        self.assertEqual(discount, 0)
        self.assertEqual(settlement, 0)


if __name__ == "__main__":
    unittest.main()
