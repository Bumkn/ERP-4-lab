"""SPEC-003 / M-03 안건2 — UT-03 (wiki/2_설계/UT-001.md)."""
import pathlib
import sqlite3
import tempfile
import unittest
from contextlib import closing

from src.저장 import init_db, save_order

RUN_DIR = pathlib.Path(__file__).resolve().parents[1] / "실행"
ORDER = {"order_id": "O1004", "order_date": "2026-11-04", "amount": 1005,
         "discount_bps": 1000, "status": "COMPLETED"}


class SaveOrderTest(unittest.TestCase):
    def setUp(self):
        RUN_DIR.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=RUN_DIR)
        self.addCleanup(tmp.cleanup)
        self.db = pathlib.Path(tmp.name) / "ut03.sqlite3"
        init_db(self.db)

    def rows(self):
        with closing(sqlite3.connect(self.db)) as con:
            return (con.execute("SELECT order_id, amount FROM TB_ORDER").fetchall(),
                    con.execute("SELECT order_id, settlement_amount FROM TB_SETTLEMENT").fetchall())

    def test_ut03_duplicate_keeps_existing(self):
        """SPEC-003 / M-03 안건2 — UT-03 중복."""
        save_order(self.db, ORDER, (101, 904))
        expected = ([("O1004", 1005)], [("O1004", 904)])
        self.assertEqual(self.rows(), expected)
        with self.assertRaises(sqlite3.IntegrityError):
            save_order(self.db, {**ORDER, "amount": 9999}, (1000, 8999))
        self.assertEqual(self.rows(), expected)

    def test_ut03_settlement_failure_rolls_back_order(self):
        """SPEC-003 / M-03 안건2 — UT-03 롤백. 음수 정산액은 TB_SETTLEMENT의 CHECK에 걸린다."""
        with self.assertRaises(sqlite3.IntegrityError):
            save_order(self.db, ORDER, (0, -1))
        self.assertEqual(self.rows(), ([], []))


if __name__ == "__main__":
    unittest.main()
