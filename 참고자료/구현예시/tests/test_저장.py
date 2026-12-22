import unittest, tempfile, os
from src.저장 import 연결, 저장, 중복주문

O = {"order_id": "O1004", "order_date": "2026-11-04", "amount": 1005, "discount_bps": 1000, "status": "COMPLETED"}

class UT저장(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.con = 연결(os.path.join(self.tmp, "t.sqlite3"))
    def 행수(self):
        return tuple(self.con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("TB_ORDER", "TB_SETTLEMENT"))
    def test_UT03_중복은_기존값_유지(self):
        저장(self.con, O)
        with self.assertRaises(중복주문): 저장(self.con, dict(O, amount=999))
        self.assertEqual(self.행수(), (1, 1))
        self.assertEqual(self.con.execute("SELECT amount FROM TB_ORDER").fetchone()[0], 1005)
    def test_UT03_정산저장_실패시_주문도_남지_않음(self):
        with self.assertRaises(RuntimeError): 저장(self.con, dict(O, order_id="O9999"), _정산저장_실패=True)
        self.assertEqual(self.행수(), (0, 0))
