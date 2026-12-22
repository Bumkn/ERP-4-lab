"""UI-001·MAP-001 / SPEC-001·SPEC-002 — 주문 조회와 화면 HTML."""
import html
import pathlib
import sqlite3
from contextlib import closing

STATUS_LABEL = {"COMPLETED": "완료", "CANCELLED": "취소"}

PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>주문정산관리</title>
<style>
  body {{ font-family: "Malgun Gothic", sans-serif; margin: 32px; color: #1f2328; background: #fff; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  p.note {{ color: #656d76; margin: 0 0 20px; font-size: 13px; }}
  form {{ display: flex; flex-wrap: wrap; gap: 16px; align-items: end; margin-bottom: 16px; }}
  label {{ font-size: 13px; display: grid; gap: 4px; }}
  input, select, button {{ font: inherit; padding: 6px 8px; }}
  table {{ border-collapse: collapse; width: 100%; max-width: 760px; }}
  th, td {{ border: 1px solid #d0d7de; padding: 8px 12px; text-align: right; }}
  th {{ background: #f6f8fa; text-align: center; }}
  td:first-child {{ text-align: center; }}
  tr.cancelled td {{ color: #8c3b3b; }}
  tfoot td {{ font-weight: bold; background: #f6f8fa; }}
</style>
</head>
<body>
  <h1>주문정산관리</h1>
  <p class="note">단위: 원</p>
  <form method="get" action="/">
    <label>주문일 시작<input type="date" name="from" value="{date_from}"></label>
    <label>주문일 종료<input type="date" name="to" value="{date_to}"></label>
    <label>주문상태<select name="status">{options}</select></label>
    <button type="submit">조회</button>
  </form>
  {body}
</body>
</html>
"""


def query_orders(path, date_from=None, date_to=None, status=None):
    """UI-001·MAP-001 / SPEC-001·SPEC-002 — 기간(양끝 포함)과 상태로 두 테이블을 읽어 (행 목록, 합계)를 돌려준다.

    조건이 비어 있으면 전체. 저장된 할인액·정산액을 그대로 읽고, DB는 읽기 전용으로 연다.
    """
    sql = ("SELECT o.status, o.amount, o.discount_bps, s.discount_amount, s.settlement_amount"
           " FROM TB_ORDER o JOIN TB_SETTLEMENT s USING (order_id)")
    where, params = [], []
    for clause, value in (("o.order_date >= ?", date_from), ("o.order_date <= ?", date_to), ("o.status = ?", status)):
        if value:
            where.append(clause)
            params.append(value)
    if where:
        sql += " WHERE " + " AND ".join(where)
    uri = pathlib.Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as con:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute(sql + " ORDER BY o.order_id", params)]
    totals = {k: sum(r[k] for r in rows) for k in ("amount", "discount_amount", "settlement_amount")}
    return rows, totals


def render_page(rows, totals, date_from="", date_to="", status=""):
    """UI-001·MAP-001 / SPEC-001·SPEC-002 — 화면 HTML. rows가 None이면 조회 실패 안내."""
    options = "".join(
        f'<option value="{value}"{" selected" if value == status else ""}>{label}</option>'
        for value, label in (("", "전체"), *STATUS_LABEL.items()))
    if rows is None:
        body = "<p>조회하지 못했습니다.</p>"
    elif not rows:
        body = "<p>조회 결과가 없습니다.</p>"
    else:
        body = _table(rows, totals)
    return PAGE.format(date_from=html.escape(date_from), date_to=html.escape(date_to), options=options, body=body)


def _table(rows, totals):
    """UI-001·MAP-001 / SPEC-001·SPEC-002 — 다섯 열과 합계 행. CR-001: 취소 행의 상태 칸은 "취소(정산 제외)"(조회 조건 선택지는 "취소"). 할인율은 bps를 소수 없는 백분율로."""
    lines = []
    for r in rows:
        cancelled = r["status"] == "CANCELLED"
        css = ' class="cancelled"' if cancelled else ""
        label = "취소(정산 제외)" if cancelled else STATUS_LABEL[r["status"]]
        lines.append(f'<tr{css}><td>{label}</td><td>{r["amount"]:,}</td>'
                     f'<td>{(r["discount_bps"] + 50) // 100}%</td><td>{r["discount_amount"]:,}</td>'
                     f'<td>{r["settlement_amount"]:,}</td></tr>')
    return ("<table><thead><tr><th>주문상태</th><th>주문금액</th><th>할인율</th><th>할인금액</th><th>정산금액</th></tr></thead>"
            f"<tbody>{''.join(lines)}</tbody>"
            f'<tfoot><tr><td>합계</td><td>{totals["amount"]:,}</td><td></td><td>{totals["discount_amount"]:,}</td>'
            f'<td>{totals["settlement_amount"]:,}</td></tr></tfoot></table>')
