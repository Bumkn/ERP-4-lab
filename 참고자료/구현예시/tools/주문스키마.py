"""읽기 전용 MCP 서버(stdio). 점검용 DB 두 테이블의 PRAGMA table_info만 돌려준다.
등록 예: claude mcp add --scope project 주문스키마 -- <python경로> tools/주문스키마.py"""
import sqlite3, os
try:                                   # mcp 2.x
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:                    # mcp 1.x
    from mcp.server.fastmcp import FastMCP

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raw", "데이터베이스", "점검용.sqlite3")
mcp = FastMCP("주문스키마")

@mcp.tool(name="table_schema")
def table_schema(table: str) -> list[dict]:
    """TB_ORDER 또는 TB_SETTLEMENT의 열 이름, 자료형, NOT NULL, 기본값, PK를 돌려준다."""
    if table not in ("TB_ORDER", "TB_SETTLEMENT"):
        raise ValueError("허용 테이블: TB_ORDER, TB_SETTLEMENT")
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute(f"PRAGMA table_info({table})").fetchall(); con.close()
    return [dict(cid=r[0], name=r[1], type=r[2], notnull=bool(r[3]), default=r[4], pk=bool(r[5])) for r in rows]

if __name__ == "__main__":
    mcp.run(transport="stdio")
