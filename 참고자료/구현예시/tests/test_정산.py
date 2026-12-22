import unittest
from src.정산 import 정산

class UT정산(unittest.TestCase):
    def test_UT01_완료_할인액_우선_반올림(self):
        self.assertEqual(정산(1005, 1000, "COMPLETED"), (101, 904))
    def test_UT02_취소_원금_보존_금액_0(self):
        self.assertEqual(정산(90000, 500, "CANCELLED"), (0, 0))
    def test_표본_합계(self):
        rows = [(100000, 0, "COMPLETED"), (150000, 1000, "COMPLETED"), (90000, 500, "CANCELLED"), (1005, 1000, "COMPLETED")]
        self.assertEqual(sum(정산(*r)[1] for r in rows), 235904)
