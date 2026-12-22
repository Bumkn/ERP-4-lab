# 참고자료 / 구현예시 — 비교용

수강생이 직접 만든 결과와 **비교할 때만** 엽니다. 복사해 넣으면 추적표의 버전·증빙과 맞지 않습니다.

폴더는 수강생 저장소와 같은 기준입니다: raw/(지급물) · wiki/2_설계/(문서) · src/(배포 코드) · tests/(시험) · tools/(보조 스크립트). 명령은 이 폴더(구현예시/)를 현재 폴더로 두고 실행합니다.

| 경로 | 대응 교시 | 내용 |
|---|---|---|
| wiki/2_설계/SPEC-001.md, SPEC-002.md, DB-001.sql, IF-001.md, UI-001.md | 3교시 | 승인 가능한 수준의 명세 예시 |
| src/정산.py, 저장.py, 조회.py, 서버.py | 4~5교시 | 표준 라이브러리만 사용. `python -m src.서버 [포트] [DB경로]` |
| tests/test_정산.py, test_저장.py, test_연계.py | 4~5교시 | `python -m unittest discover -s tests -v` → UT 3 + IT 3 (+보조 1) |
| tools/모의송신.py | 5교시 | `python tools/모의송신.py http://127.0.0.1:8765/api/orders raw/연계/주문4건.json` |
| tools/주문스키마.py | (실습 안 함 — 연습 과제) | 읽기 전용 MCP(stdio). mcp 1.x(FastMCP)·2.x(MCPServer) 모두 동작 |

검증 결과 (작성 시점, Linux·Python 3.13): 자동시험 8건 통과. O1004 → 101/904, 표본 정산 합계 235,904, 중복 409, 음수·누락·JSON 오류·31자 400, 30자 201.
Windows CMD에서는 코드페이지 때문에 한글 모듈 경로 문제가 생기면 `set PYTHONUTF8=1` 후 실행합니다.
