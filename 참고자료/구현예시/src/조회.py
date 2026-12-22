"""UI-001 조회. 기간·상태로 두 테이블을 결합한다."""
import sqlite3

def 조회(con: sqlite3.Connection, 시작=None, 종료=None, 상태="전체") -> list[dict]:
    sql = """SELECT o.order_id, o.status, o.amount, o.discount_bps, s.discount_amount, s.net_amount
             FROM TB_ORDER o JOIN TB_SETTLEMENT s ON s.order_id = o.order_id WHERE 1=1"""
    args = []
    if 시작: sql += " AND o.order_date >= ?"; args.append(시작)
    if 종료: sql += " AND o.order_date <= ?"; args.append(종료)
    if 상태 == "완료": sql += " AND o.status='COMPLETED'"
    elif 상태 == "취소": sql += " AND o.status='CANCELLED'"
    sql += " ORDER BY o.order_id"
    rows = con.execute(sql, args).fetchall()
    return [dict(주문번호=r[0], 주문상태=r[1], 주문금액=r[2], 할인율=r[3], 할인금액=r[4], 정산금액=r[5]) for r in rows]

def 합계(rows: list[dict]) -> dict:
    return dict(건수=len(rows), 주문금액=sum(r["주문금액"] for r in rows),
                할인금액=sum(r["할인금액"] for r in rows), 정산금액=sum(r["정산금액"] for r in rows))
