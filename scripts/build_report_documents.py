from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


REPO_DIR = Path(__file__).resolve().parents[1]
SOURCE_MD = REPO_DIR / "docs" / "DeltaAirlineOps_完整数据分析报告.md"
TARGET_DOCX = REPO_DIR / "docs" / "DeltaAirlineOps_完整数据分析报告.docx"

NAVY = "071D49"
BLUE = "003B70"
RED = "C8102E"
MUTED = "66758A"
LIGHT = "E7EDF4"
PALE_BLUE = "EEF4FA"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_text(cell, text: str, *, bold: bool = False, color: str = "17253A", size: float = 8.5) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)


def apply_fonts(run, font: str = "Microsoft YaHei", size: float | None = None, color: str | None = None) -> None:
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def configure_styles(document: Document) -> None:
    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor.from_string("17253A")
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.15
    for name, size, color in (
        ("Title", 27, NAVY),
        ("Heading 1", 19, NAVY),
        ("Heading 2", 15, NAVY),
        ("Heading 3", 12, BLUE),
        ("Heading 4", 11, BLUE),
    ):
        style = styles[name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(9)
        style.paragraph_format.space_after = Pt(5)
    styles["List Bullet"].font.name = "Microsoft YaHei"
    styles["List Number"].font.name = "Microsoft YaHei"


def add_header_footer(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Cm(1.6)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run("DELTA AIR LINES | OPERATIONS ANALYTICS")
    apply_fonts(run, size=7.5, color=MUTED)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Delta Air Lines 航空运营韧性分析 | ")
    apply_fonts(run, size=7.5, color=MUTED)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)


def add_cover(document: Document) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(25)
    run = paragraph.add_run("DELTA AIR LINES")
    apply_fonts(run, size=12, color=RED)
    run.bold = True
    title = document.add_paragraph()
    title.paragraph_format.space_after = Pt(4)
    run = title.add_run("航空运营韧性分析报告")
    apply_fonts(run, size=27, color=NAVY)
    run.bold = True
    subtitle = document.add_paragraph()
    run = subtitle.add_run("真实公开数据驱动的 SQL Server 与 Tableau 综合项目")
    apply_fonts(run, size=13, color=BLUE)
    subtitle.paragraph_format.space_after = Pt(13)

    meta = [
        ("分析对象", "Delta Air Lines（DL）"),
        ("分析周期", "2023-01-01 至 2025-12-31"),
        ("技术栈", "Python · SQL Server · T-SQL · DBeaver · Tableau · Git"),
        ("报告日期", "2026-06-01"),
        ("作者", "github.com/lshike029-cyber"),
    ]
    table = document.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    for label, value in meta:
        row = table.add_row().cells
        row[0].width = Cm(2.8)
        row[1].width = Cm(14.2)
        set_cell_text(row[0], label, bold=True, color=NAVY, size=9)
        set_cell_text(row[1], value, color="17253A", size=9)
        set_cell_shading(row[0], PALE_BLUE)
    document.add_paragraph()
    preview = REPO_DIR / "assets" / "dashboards" / "00_五张仪表盘联系表.png"
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(preview), width=Inches(6.6))
    note = document.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run("基于 BTS、NOAA、FAA 与 SEC 官方公开数据构建")
    apply_fonts(run, size=8.5, color=MUTED)
    document.add_page_break()


def add_inline_runs(paragraph, text: str) -> None:
    parts = re.split(r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            apply_fonts(run, font="Consolas", size=9, color=BLUE)
        elif part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            apply_fonts(run, size=10)
            run.bold = True
        elif part.startswith("[") and "](" in part:
            label = part[1 : part.index("](")]
            url = part[part.index("](") + 2 : -1]
            run = paragraph.add_run(f"{label} ({url})")
            apply_fonts(run, size=9, color=BLUE)
        else:
            run = paragraph.add_run(part)
            apply_fonts(run, size=10)


def add_code_block(document: Document, lines: list[str]) -> None:
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F4F7FA")
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(3)
    for index, line in enumerate(lines):
        run = paragraph.add_run(line + ("\n" if index < len(lines) - 1 else ""))
        apply_fonts(run, font="Consolas", size=7.6, color="243B53")
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def add_markdown_table(document: Document, markdown_lines: list[str]) -> None:
    rows = []
    for line in markdown_lines:
        values = [value.strip() for value in line.strip().strip("|").split("|")]
        rows.append(values)
    if len(rows) < 2:
        return
    rows = [rows[0]] + rows[2:]
    table = document.add_table(rows=len(rows), cols=len(rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for row_index, values in enumerate(rows):
        for column_index, value in enumerate(values):
            value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
            cell = table.cell(row_index, column_index)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_text(cell, value, bold=row_index == 0, color="FFFFFF" if row_index == 0 else "17253A", size=8)
            set_cell_shading(cell, NAVY if row_index == 0 else (PALE_BLUE if row_index % 2 == 0 else "FFFFFF"))
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def add_body(document: Document) -> None:
    lines = SOURCE_MD.read_text(encoding="utf-8").splitlines()
    skip_prefix = True
    in_code = False
    code_lines: list[str] = []
    table_lines: list[str] = []
    for line in lines:
        if skip_prefix:
            if line.startswith("## 1."):
                skip_prefix = False
            else:
                continue
        if line.startswith("```"):
            if in_code:
                add_code_block(document, code_lines)
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if line.startswith("|"):
            table_lines.append(line)
            continue
        if table_lines:
            add_markdown_table(document, table_lines)
            table_lines = []
        if not line.strip() or line.strip() == "---":
            continue
        image = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line)
        if image:
            image_path = (SOURCE_MD.parent / image.group(2)).resolve()
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.add_run().add_picture(str(image_path), width=Inches(6.72))
            caption = document.add_paragraph()
            caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = caption.add_run(image.group(1))
            apply_fonts(run, size=8, color=MUTED)
            continue
        heading = re.match(r"^(#{2,4})\s+(.+)$", line)
        if heading:
            level = len(heading.group(1)) - 1
            if level == 1 and not heading.group(2).startswith("1."):
                document.add_page_break()
            document.add_heading(heading.group(2), level=level)
            continue
        if line.startswith("- "):
            paragraph = document.add_paragraph(style="List Bullet")
            add_inline_runs(paragraph, line[2:])
            continue
        numbered = re.match(r"^\d+\.\s+(.+)$", line)
        if numbered:
            paragraph = document.add_paragraph(style="List Number")
            add_inline_runs(paragraph, numbered.group(1))
            continue
        paragraph = document.add_paragraph()
        add_inline_runs(paragraph, line)
    if table_lines:
        add_markdown_table(document, table_lines)


def main() -> None:
    document = Document()
    configure_styles(document)
    add_header_footer(document)
    add_cover(document)
    add_body(document)
    document.save(TARGET_DOCX)
    print(TARGET_DOCX)


if __name__ == "__main__":
    main()
