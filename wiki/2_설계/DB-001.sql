-- 근거: SPEC-001 · SPEC-002 · SPEC-003 / M-01 안건 1·2, M-02 안건 1, M-03 안건 1·2
-- DB-001 (초안, SQLite). 이 파일은 설계 산출물이며 실행하지 않았다.
-- SQLite의 외래키는 연결마다 PRAGMA foreign_keys = ON 이어야 검사된다.

CREATE TABLE TB_ORDER (
    -- SPEC-003 ④ 최대 30자(M-03 안건1), 중복 불가, 절단 금지. VARCHAR 길이는 강제되지 않아 CHECK로 막는다.
    order_id     TEXT    NOT NULL PRIMARY KEY CHECK (length(order_id) BETWEEN 1 AND 30),
    -- SPEC-001 ④ 주문일. 잘못된 날짜 거부(SPEC-003 ③). YYYY-MM-DD 형식은 OMS규격 기준
    order_date   TEXT    NOT NULL CHECK (date(order_date) IS order_date),
    -- SPEC-001 ④ 원금(원), SPEC-002 ④ 원본 보존, SPEC-003 ③ 음수 거부
    amount       INTEGER NOT NULL CHECK (typeof(amount) = 'integer' AND amount >= 0),
    -- SPEC-001 ④ bps 정수(M-01 안건2). 허용 범위는 미결이라 범위 CHECK를 두지 않는다.
    discount_bps INTEGER NOT NULL CHECK (typeof(discount_bps) = 'integer'),
    -- SPEC-001 ④ 주문상태, SPEC-002 ④ 취소 상태 보존, SPEC-003 ③ 잘못된 상태 거부
    status       TEXT    NOT NULL CHECK (status IN ('COMPLETED', 'CANCELLED')),
    -- SPEC-003 ④ 수신 시각. 기본값 없음 — ERP가 생성해 넣는다(M-03 안건2).
    received_at  TEXT    NOT NULL
);

CREATE TABLE TB_SETTLEMENT (
    -- SPEC-003 ④ 주문당 정산 1행
    order_id          TEXT    NOT NULL PRIMARY KEY REFERENCES TB_ORDER (order_id),
    -- SPEC-001 ④ 할인액(원), SPEC-002 ④ 취소는 0
    discount_amount   INTEGER NOT NULL CHECK (typeof(discount_amount) = 'integer' AND discount_amount >= 0),
    -- SPEC-001 ④ 정산액(원), SPEC-002 ④ 취소는 0
    settlement_amount INTEGER NOT NULL CHECK (typeof(settlement_amount) = 'integer' AND settlement_amount >= 0),
    -- SPEC-003 ④ 정산 시각. 기본값 없음 — ERP가 생성해 넣는다.
    settled_at        TEXT    NOT NULL
);
