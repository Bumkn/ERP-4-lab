import unittest, threading, tempfile, os, json, sqlite3, urllib.request
from http.server import HTTPServer
import src.서버 as 서버
from tools.모의송신 import 전송

class IT연계(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(); 서버.DB = os.path.join(cls.tmp, "it.sqlite3"); 서버.LOG = os.path.join(cls.tmp, "err.log")
        cls.httpd = HTTPServer(("127.0.0.1", 0), 서버.H); cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.port}/api/orders"
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(here, "raw", "연계", "주문4건.json"), encoding="utf-8") as f: cls.orders = json.load(f)
        with open(os.path.join(here, "raw", "연계", "오류주문.json"), encoding="utf-8") as f: cls.bad = json.load(f)
    @classmethod
    def tearDownClass(cls): cls.httpd.shutdown()
    def 행수(self):
        con = sqlite3.connect(서버.DB)
        r = tuple(con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("TB_ORDER", "TB_SETTLEMENT")); con.close(); return r
    def 화면(self, q=""):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/{q}") as r: return r.read().decode("utf-8")

    def test_IT01_정상_4건_201_화면_여섯열(self):
        for o in self.orders: self.assertEqual(전송(self.url, o)[0], 201)
        self.assertEqual(self.행수(), (4, 4))
        h = self.화면()
        for s in ("O1003", "취소", "90,000", "O1004", "101", "904", "235,904", "4건"): self.assertIn(s, h)
    def test_IT02_중복은_409_기존값_보존(self):
        전송(self.url, self.orders[3])
        code, _ = 전송(self.url, dict(self.orders[3], amount=5000))
        self.assertEqual(code, 409)
        con = sqlite3.connect(서버.DB)
        self.assertEqual(con.execute("SELECT amount FROM TB_ORDER WHERE order_id='O1004'").fetchone()[0], 1005)
        self.assertEqual(con.execute("SELECT net_amount FROM TB_SETTLEMENT WHERE order_id='O1004'").fetchone()[0], 904); con.close()
    def test_IT03_오류는_400_미저장_길이경계(self):
        for o in self.orders: 전송(self.url, o)
        before = self.행수()
        self.assertEqual(전송(self.url, self.bad)[0], 400)                                     # 음수
        self.assertEqual(전송(self.url, {"order_id": "X"})[0], 400)                               # 누락
        req = urllib.request.Request(self.url, data=b"{bad json", headers={"Content-Type": "application/json"}, method="POST")
        try: urllib.request.urlopen(req); code = 200
        except urllib.error.HTTPError as e: code = e.code
        self.assertEqual(code, 400)                                                              # 잘못된 JSON
        self.assertEqual(전송(self.url, dict(self.orders[0], order_id="A" * 31))[0], 400)        # 31자
        self.assertEqual(self.행수(), before)
        self.assertEqual(전송(self.url, dict(self.orders[0], order_id="B" * 30))[0], 201)        # 30자
        self.assertTrue(os.path.exists(서버.LOG))
