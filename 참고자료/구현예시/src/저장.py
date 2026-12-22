"""SPEC-003 / DB-001 참고 구현 (근거 M-03). 두 테이블을 하나의 트랜잭션으로 저장한다."""
import sqlite3, datetime
from src.정산 import 정산

DDL = """
CREATE TABLE IF NOT EXISTS TB_ORDER(
  order_id VARCHAR(30) PRIMARY KEY NOT NULL CHECK(length(order_id) BETWEEN 1 AND 30),
  order_date TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount >= 0),
  discount_bps INTEGER NOT NULL CHECK(discount_bps BETWEEN 0 AND 10000),
  status TEXT NOT NULL CHECK(status IN ('COMPLETED','CANCELLED')),
  received_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS TB_SETTLEMENT(
  order_id VARCHAR(30) PRIMARY KEY NOT NULL REFERENCES TB_ORDER(order_id),
  discount_amount INTEGER NOT NULL, net_amount INTEGER NOT NULL, calculated_at TEXT NOT NULL);
"""

class 중복주문(Exception): pass

def 연결(db_path: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(DDL)
    return con

def 저장(con: sqlite3.Connection, order: dict, _정산저장_실패=False) -> None:
    """DB-001·PGM-001 / M-03 안건 2 — 정상이면 두 행을 함께 커밋, 실패하면 둘 다 남기지 않는다. 중복이면 중복주문."""
    now = datetime.datetime.now().isoformat(timespec="seconds")
    if con.execute("SELECT 1 FROM TB_ORDER WHERE order_id=?", (order["order_id"],)).fetchone():
        raise 중복주문(order["order_id"])
    try:
        con.execute("BEGIN")
        con.execute("INSERT INTO TB_ORDER VALUES(?,?,?,?,?,?)",
                    (order["order_id"], order["order_date"], order["amount"], order["discount_bps"], order["status"], now))
        if _정산저장_실패:
            raise RuntimeError("정산 저장 실패(시험용)")
        d, n = 정산(order["amount"], order["discount_bps"], order["status"])
        con.execute("INSERT INTO TB_SETTLEMENT VALUES(?,?,?,?)", (order["order_id"], d, n, now))
        con.commit()
    except Exception:
        con.rollback()
        raise
