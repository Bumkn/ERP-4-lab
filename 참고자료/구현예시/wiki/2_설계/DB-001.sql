-- DB-001  근거: REQ-003, M-03 (30자), REQ-002 (취소도 정산 1행)
CREATE TABLE TB_ORDER(
  order_id     VARCHAR(30) PRIMARY KEY NOT NULL CHECK(length(order_id) BETWEEN 1 AND 30),
  order_date   TEXT    NOT NULL,
  amount       INTEGER NOT NULL CHECK(amount >= 0),
  discount_bps INTEGER NOT NULL CHECK(discount_bps BETWEEN 0 AND 10000),
  status       TEXT    NOT NULL CHECK(status IN ('COMPLETED','CANCELLED')),
  received_at  TEXT    NOT NULL           -- ERP가 생성
);
CREATE TABLE TB_SETTLEMENT(
  order_id        VARCHAR(30) PRIMARY KEY NOT NULL REFERENCES TB_ORDER(order_id),  -- PK이자 FK → 주문당 최대 1행
  discount_amount INTEGER NOT NULL,
  net_amount      INTEGER NOT NULL,
  calculated_at   TEXT    NOT NULL
);
