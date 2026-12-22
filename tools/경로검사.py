# -*- coding: utf-8 -*-
"""6교시 Hook 판정기 — Edit·Write 대상이 raw/원본/ 아래면 거부한다 (문서/도구실습.md 6-01).

입력: Claude Code PreToolUse Hook이 표준입력으로 주는 JSON. 출력: 종료코드 0 통과, 2 거부(사유는 stderr).
교육·보조 스크립트이며 운영 이관 대상이 아니다 (CLAUDE.md 7항).
"""
import json
import pathlib
import sys

# Windows 기본 인코딩(cp949)으로 읽으면 한글 경로가 깨져 원본 수정이 통과한다 (문서/도구실습.md)
for stream in (sys.stdin, sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROTECTED = ROOT / "raw" / "원본"
WATCHED_TOOLS = ("Edit", "Write")


def is_protected(file_path, cwd=None):
    """대상 경로가 raw/원본/ 아래인지 본다. 상대·절대 경로와 역슬래시를 같은 형태로 맞춘다."""
    path = pathlib.Path(file_path)
    if not path.is_absolute():
        path = pathlib.Path(cwd) / path if cwd else ROOT / path
    try:
        path.resolve().relative_to(PROTECTED.resolve())
    except ValueError:
        return False
    return True


def main():
    """Hook 입력을 읽어 종료코드를 정한다. 형식을 못 읽으면 막는 쪽(2)으로 둔다."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"경로검사: 입력을 JSON으로 읽지 못해 막습니다 ({error})", file=sys.stderr)
        return 2
    tool = payload.get("tool_name", "")
    file_path = (payload.get("tool_input") or {}).get("file_path", "")
    if tool not in WATCHED_TOOLS or not file_path:
        return 0
    if is_protected(file_path, payload.get("cwd")):
        print(f"거부: {file_path} 는 지급물 raw/원본/ 아래입니다. 지급물 원본은 읽기 전용입니다"
              f" (CLAUDE.md 1·7항). 우회하지 말고 processed/ 또는 wiki/ 에 쓰세요.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
