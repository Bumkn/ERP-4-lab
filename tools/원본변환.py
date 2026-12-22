# -*- coding: utf-8 -*-
"""원본변환.py — raw/원본/ 을 processed/ Markdown으로 변환 (규칙: 문서/문서변환명세.md)

실행:  .venv\\Scripts\\python.exe tools\\원본변환.py
raw/ 는 읽기만 한다. processed/ 의 변환본과 원문위치표.csv 는 다시 만든다.
"""
import csv, datetime, hashlib, pathlib, re, sys, zipfile

import docx
import openpyxl
import pymupdf

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "raw" / "원본"
OUT = ROOT / "processed"
ID_LINE = re.compile(r"^(RFP-\d+|P-\d+|업무 \d+)")


class Doc:
    """변환본의 줄을 모으면서 원문 위치 → 변환본 줄 번호를 기록한다."""

    def __init__(self, src):
        self.src = src.relative_to(ROOT).as_posix()
        self.dst = OUT / src.relative_to(SRC).with_suffix(".md")
        self.lines, self.rows = [], []

    def add(self, text="", pos=None, oid="없음"):
        if pos:
            target = self.dst.relative_to(ROOT).as_posix()
            self.rows.append([self.src, pos, oid, f"{target}:L{len(self.lines) + 1}"])
        self.lines.append(text)


def stop(path, why):
    sys.exit(f"중단: {path.name} — {why} (명세에 없는 구조)")


def pdf(path, d):
    with pymupdf.open(path) as book:
        for n, page in enumerate(book, 1):
            text = page.get_text()
            if page.get_images() or page.find_tables().tables:
                stop(path, f"p{n}에 이미지 또는 표")
            if not text.strip():
                stop(path, f"p{n}에서 글자가 추출되지 않음")
            d.add(f"## p{n}")
            d.add()
            oid = "없음"
            for line in text.rstrip("\n").split("\n"):
                m = ID_LINE.match(line)
                if m:
                    oid = m.group(1)
                    d.add()
                    d.add(f"### {line}", f"p{n}", oid)
                    continue
                if line.startswith("ERP    /"):  # 머리말·꼬리말
                    d.add(line, f"p{n}", "없음")
                else:
                    d.add(line, f"p{n}" if line.strip() else None, oid)


def cell_text(v):
    return str(v).replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>")


def xlsx(path, d):
    formulas = openpyxl.load_workbook(path)
    values = openpyxl.load_workbook(path, data_only=True)
    for ws in formulas.worksheets:
        hidden = (ws.sheet_state != "visible"
                  or any(x.hidden for x in ws.row_dimensions.values())
                  or any(x.hidden for x in ws.column_dimensions.values()))
        if hidden or ws.merged_cells.ranges or any(c.comment for r in ws.iter_rows() for c in r):
            stop(path, f"{ws.title}에 병합·숨김·메모")
        d.add(f"## {ws.title}")
        d.add()
        d.add("| 셀 | 열 머리글 | 값 |")
        d.add("|---|---|---|")
        for row in ws.iter_rows():
            first = str(row[0].value or "")
            oid = first if ID_LINE.match(first) else "없음"
            for c in row:
                if c.value is None:
                    continue
                value = cell_text(c.value)
                if c.data_type == "f":
                    value += f" (저장된 값: {cell_text(values[ws.title][c.coordinate].value)})"
                head = cell_text(ws.cell(1, c.column).value or "")
                d.add(f"| {c.coordinate} | {head} | {value} |", f"{ws.title}!{c.coordinate}", oid)


def word(path, d):
    with zipfile.ZipFile(path) as z:
        extra = [n for n in z.namelist() if re.search(r"header|footer|comments|footnotes|endnotes|media", n)]
        xml = z.read("word/document.xml").decode("utf-8")
    if extra or re.search(r"<w:(ins|del)\b|<w:numPr>|txbxContent", xml):
        stop(path, "변경 추적·메모·머리글·각주·글상자·그림·자동 번호")
    book = docx.Document(str(path))
    mid = path.name.split("_")[0]
    section, p, t = "머리", 0, 0
    for el in book.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            p += 1
            para = docx.text.paragraph.Paragraph(el, book)
            text, style = para.text, para.style.name
            agenda = re.match(r"안건\s*(\d+)", text) if style == "Heading 2" else None
            if agenda:
                section = f"안건{agenda.group(1)}"
            elif text.startswith("※"):
                section = "말미"
            if not text.strip():
                continue
            mark = {"Heading 1": "# ", "Heading 2": "## "}.get(style, "")
            for i, line in enumerate(text.split("\n")):
                d.add((mark if i == 0 else "") + line, f"{mid}/{section}/P{p}", mid)
            d.add()
        elif tag == "tbl":
            t += 1
            d.add("| 위치 | 값 |")
            d.add("|---|---|")
            for r, row in enumerate(docx.table.Table(el, book).rows, 1):
                for c, cell in enumerate(row.cells, 1):
                    d.add(f"| T{t}-R{r}-C{c} | {cell_text(cell.text)} |", f"{mid}/{section}/T{t}-R{r}-C{c}", mid)
            d.add()
        elif tag != "sectPr":
            stop(path, f"본문 요소 {tag}")


def markdown(path, d):
    oid, section = path.stem, "머리"
    text = path.read_bytes().decode("utf-8-sig")
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            section = line[3:].strip()
        is_text = line.strip() and not re.fullmatch(r"[|\-: ]+", line)
        d.add(line, f"{oid}/{section}/L{n}" if is_text else None, oid)


CONVERT = {".pdf": pdf, ".xlsx": xlsx, ".docx": word, ".md": markdown}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sources = sorted(p for p in SRC.rglob("*") if p.is_file() and not p.name.startswith("~$"))
    unknown = [p.name for p in sources if p.suffix.lower() not in CONVERT]
    if unknown:
        sys.exit(f"중단: 명세에 없는 형식 {unknown}")
    before = {p: digest(p) for p in sources}
    now = datetime.datetime.now().isoformat(sep=" ", timespec="seconds")

    docs = []
    for path in sources:  # 전부 변환에 성공한 뒤에 쓴다
        d = Doc(path)
        for line in ("---", f"원본: {d.src}", f"형식: {path.suffix[1:].lower()}",
                     f"원본SHA256: {before[path]}", f"변환시각: {now}", "---", ""):
            d.add(line)
        CONVERT[path.suffix.lower()](path, d)
        docs.append(d)

    for d in docs:
        d.dst.parent.mkdir(parents=True, exist_ok=True)
        d.dst.write_text("\n".join(d.lines) + "\n", encoding="utf-8", newline="\n")
    with open(OUT / "원문위치표.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["파일", "위치", "원문 ID", "변환 위치"])
        for d in docs:
            w.writerows(d.rows)

    changed = [p.name for p in sources if digest(p) != before[p]]
    if changed:
        sys.exit(f"실패: 원본이 변경됨 {changed}")
    for d in docs:
        print(f"{d.src} -> {d.dst.relative_to(ROOT).as_posix()}  위치 {len(d.rows)}건")
    print(f"합계 {len(docs)}개 파일, 위치 {sum(len(d.rows) for d in docs)}건, 원본 SHA-256 동일")


if __name__ == "__main__":
    main()
