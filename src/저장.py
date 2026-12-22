"""SPEC-003 / DB-001 — 주문·정산 저장."""
import sqlite3
from contextlib import closing
from datetime import datetime

# wiki/2_설계/DB-001.sql과 같은 구조
SCHEMA = """
CREATE TABLE TB_ORDER (
    order_id     TEXT    NOT NULL PRIMARY KEY CHECK (length(order_id) BETWEEN 1 AND 30),
    order_date   TEXT    NOT NULL CHECK (date(order_date) IS order_date),
    amount       INTEGER NOT NULL CHECK (typeof(amount) = 'integer' AND amount >= 0),
    discount_bps INTEGER NOT NULL CHECK (typeof(discount_bps) = 'integer'),
    status       TEXT    NOT NULL CHECK (status IN ('COMPLETED', 'CANCELLED')),
    received_at  TEXT    NOT NULL
);
CREATE TABLE TB_SETTLEMENT (
    order_id          TEXT    NOT NULL PRIMARY KEY REFERENCES TB_ORDER (order_id),
    discount_amount   INTEGER NOT NULL CHECK (typeof(discount_amount) = 'integer' AND discount_amount >= 0),
    settlement_amount INTEGER NOT NULL CHECK (typeof(settlement_amount) = 'integer' AND settlement_amount >= 0),
    settled_at        TEXT    NOT NULL
);
"""


def init_db(path):
    """SPEC-003 / DB-001 — 빈 DB 파일에 두 테이블을 만든다."""
    with closing(sqlite3.connect(path)) as con:
        con.executescript(SCHEMA)


def save_order(path, order, result):
    """DB-001·PGM-001 / M-03 안건 2 — SPEC-003: 주문과 정산 결과를 하나의 트랜잭션으로 저장한다.

    result는 settle()의 (할인액, 정산액). 중복 주문번호나 제약 위반이면 sqlite3.IntegrityError를 내고
    두 테이블 모두 저장 전 상태로 둔다. 수신·정산 시각은 ERP가 생성한다.
    """
    discount, settlement = result
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    with closing(sqlite3.connect(path)) as con:
        con.execute("PRAGMA foreign_keys = ON")
        with con:  # 성공하면 commit, 예외면 rollback
            con.execute(
                "INSERT INTO TB_ORDER (order_id, order_date, amount, discount_bps, status, received_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (order["order_id"], order["order_date"], order["amount"],
                 order["discount_bps"], order["status"], now))
            con.execute(
                "INSERT INTO TB_SETTLEMENT (order_id, discount_amount, settlement_amount, settled_at)"
                " VALUES (?, ?, ?, ?)",
                (order["order_id"], discount, settlement, now))
