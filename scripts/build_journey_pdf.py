"""Build docs/journey/aap-journey.pdf from docs/journey/aap-journey.md.

Run from the repository root, with no arguments:

    uv run --with reportlab==5.1.3 python scripts/build_journey_pdf.py

reportlab is a one-off tool here (`uv run --with`), not a project dependency.
The output is deterministic: reportlab's invariant mode fixes the creation date
and document ID, so the same Markdown gives the same PDF bytes.

Fonts: DejaVu Sans and DejaVu Sans Mono (TrueType, full Unicode for the
characters used: é è à × − → ≥ ·). The script looks for them in the usual
system font folders and stops with a message if they are missing.

Supported Markdown subset (anything else is printed as plain text):

- `# Title`: the document title, on the title page. Only the first one.
- `## Heading` and `### Heading`: sections, listed in the table of contents
  (levels 1 and 2) and in the PDF outline. `#### Heading`: not listed.
- Paragraphs: consecutive non-blank lines, joined.
- Lists: `- item`, nested with two spaces (`  - item`), and `1. item`.
  An indented line under an item continues it.
- Tables: GitHub pipe tables with a header row and a `|---|` separator line.
  Cells wrap; column widths follow the content and always fit the page.
- Fenced code blocks (three backticks). Long lines are wrapped.
- The fenced block whose info string is `diagram:architecture` is replaced by
  the architecture diagram, drawn as vector graphics by this script. The
  block's text is only there for readers of the Markdown file.
- Inline: `**bold**`, `*italic*` (drawn upright: DejaVu Sans has no italic on
  this machine), `` `code` ``, and `[text](target)`: http(s) targets become
  links, relative targets show the text only.
- `<!-- pagebreak -->` on its own line: a page break (skipped at the top of a page).
- `[TOC]` on its own line: the table of contents, with page numbers.

Everything before the first page break is the title page, which has no footer.
Every other page has a footer with the page number.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from reportlab import rl_config

rl_config.invariant = 1  # fixed dates and IDs: the same input gives the same bytes

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.pdfmetrics import stringWidth  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    BaseDocTemplate,
    Flowable,
    Frame,
    PageBreakIfNotEmpty,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "journey" / "aap-journey.md"
OUTPUT = ROOT / "docs" / "journey" / "aap-journey.pdf"

DOC_TITLE = "Agile Analytics Pipeline: decisions and journey"
DOC_AUTHOR = "Yassine Belhamadia"

FONT_DIRS = [
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/dejavu"),
    Path("/usr/share/fonts/TTF"),
    Path("/Library/Fonts"),
    Path.home() / ".fonts",
    Path.home() / ".local/share/fonts",
]
FONT_FILES = {
    "DejaVuSans": "DejaVuSans.ttf",
    "DejaVuSans-Bold": "DejaVuSans-Bold.ttf",
    "DejaVuSansMono": "DejaVuSansMono.ttf",
    "DejaVuSansMono-Bold": "DejaVuSansMono-Bold.ttf",
}

SANS, SANS_BOLD, MONO = "DejaVuSans", "DejaVuSans-Bold", "DejaVuSansMono"

INK = colors.HexColor("#1F2933")
ACCENT = colors.HexColor("#2F4A6D")
MUTED = colors.HexColor("#5B6770")
RULE = colors.HexColor("#C9D1D9")
HEADER_BG = colors.HexColor("#2F4A6D")
ZEBRA = colors.HexColor("#F3F6F9")
CODE_BG = colors.HexColor("#F2F4F6")

PAGE_W, PAGE_H = A4
MARGIN_X = 20 * mm
MARGIN_TOP = 18 * mm
MARGIN_BOTTOM = 20 * mm
FRAME_W = PAGE_W - 2 * MARGIN_X


# ---------------------------------------------------------------- fonts


def register_fonts() -> None:
    for name, filename in FONT_FILES.items():
        for folder in FONT_DIRS:
            path = folder / filename
            if path.is_file():
                pdfmetrics.registerFont(TTFont(name, str(path)))
                break
        else:
            sys.exit(f"Font {filename} not found in: {', '.join(str(d) for d in FONT_DIRS)}")
    # No DejaVu Sans italic on this machine: italic maps to the upright face.
    pdfmetrics.registerFontFamily(SANS, normal=SANS, bold=SANS_BOLD, italic=SANS, boldItalic=SANS_BOLD)
    pdfmetrics.registerFontFamily(MONO, normal=MONO, bold="DejaVuSansMono-Bold", italic=MONO, boldItalic="DejaVuSansMono-Bold")


# ---------------------------------------------------------------- styles


def make_styles() -> dict[str, ParagraphStyle]:
    body = ParagraphStyle("Body", fontName=SANS, fontSize=9.5, leading=13.6, textColor=INK, spaceAfter=5, alignment=TA_LEFT)
    s = {
        "Body": body,
        "Title": ParagraphStyle("Title", parent=body, fontName=SANS_BOLD, fontSize=25, leading=31, textColor=ACCENT, spaceBefore=90, spaceAfter=22),
        "Front": ParagraphStyle("Front", parent=body, fontSize=11.5, leading=17, spaceAfter=12),
        "H2": ParagraphStyle("H2", parent=body, fontName=SANS_BOLD, fontSize=15, leading=19, textColor=ACCENT, spaceBefore=6, spaceAfter=8, keepWithNext=1),
        "H3": ParagraphStyle("H3", parent=body, fontName=SANS_BOLD, fontSize=11.3, leading=15, textColor=ACCENT, spaceBefore=9, spaceAfter=4, keepWithNext=1),
        "H4": ParagraphStyle("H4", parent=body, fontName=SANS_BOLD, fontSize=10, leading=13.5, spaceBefore=6, spaceAfter=3, keepWithNext=1),
        "TOCHead": ParagraphStyle("TOCHead", parent=body, fontName=SANS_BOLD, fontSize=15, leading=19, textColor=ACCENT, spaceAfter=12),
        "Cell": ParagraphStyle("Cell", parent=body, fontSize=8, leading=10.2, spaceAfter=0),
        "CellHead": ParagraphStyle("CellHead", parent=body, fontName=SANS_BOLD, fontSize=8, leading=10.2, spaceAfter=0, textColor=colors.white),
        "Code": ParagraphStyle("Code", parent=body, fontName=MONO, fontSize=7.8, leading=10, spaceAfter=0),
    }
    for level in (1, 2):
        s[f"Bullet{level}"] = ParagraphStyle(
            f"Bullet{level}", parent=body, leftIndent=14 * level, bulletIndent=14 * level - 10, spaceAfter=3
        )
    return s


# ---------------------------------------------------------------- inline markup

CODE_SPAN = re.compile(r"`([^`]+)`")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
ITALIC = re.compile(r"(?<![\*\w])\*(?![\s\*])(.+?)(?<![\s\*])\*(?![\*\w])")


def escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(text: str) -> str:
    """Markdown inline subset to reportlab paragraph markup."""
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = CODE_SPAN.sub(stash, text)
    text = escape(text)

    def link(m: re.Match) -> str:
        label, target = m.group(1), m.group(2)
        if target.startswith(("http://", "https://")):
            return f'<a href="{target}" color="#2F4A6D"><u>{label}</u></a>'
        return label

    text = LINK.sub(link, text)
    text = BOLD.sub(r"<b>\1</b>", text)
    text = ITALIC.sub(r"<i>\1</i>", text)
    return re.sub(
        "\x00(\\d+)\x00",
        lambda m: f'<font face="{MONO}" color="#33414E">{escape(codes[int(m.group(1))])}</font>',
        text,
    )


def plain(text: str) -> str:
    """The visible text of a Markdown fragment, for measuring."""
    text = LINK.sub(r"\1", text)
    return text.replace("**", "").replace("`", "")


# ---------------------------------------------------------------- the architecture diagram


class ArchitectureDiagram(Flowable):
    """The README's Mermaid flowchart, redrawn as vector graphics."""

    COLS = 5
    GAP = 16
    BOX_H = 46
    ROW_GAP = 30
    BOTTOM_ROW_H = 40

    KINDS = {
        "source": ("#F6EEDC", "#A2804A"),
        "api": ("#DCEAF7", "#4A78A8"),
        "store": ("#E3F1E6", "#4F8A5B"),
        "dbt": ("#FBE6D8", "#BF6E37"),
        "bi": ("#ECE4F5", "#7A5BA6"),
        "check": ("#FFFFFF", "#B04A4A"),
    }

    def __init__(self) -> None:
        super().__init__()
        self.width = FRAME_W
        self.height = 6 + self.BOX_H + self.ROW_GAP + self.BOX_H + self.ROW_GAP + self.BOTTOM_ROW_H + 30

    def wrap(self, avail_w, avail_h):
        self.width = avail_w
        return self.width, self.height

    # geometry ---------------------------------------------------------
    def _col_w(self) -> float:
        return (self.width - (self.COLS - 1) * self.GAP) / self.COLS

    def _x(self, col: int) -> float:
        return col * (self._col_w() + self.GAP)

    def _rows(self) -> tuple[float, float, float]:
        top = self.height - 6
        r1 = top - self.BOX_H
        r2 = r1 - self.ROW_GAP - self.BOX_H
        r3 = r2 - self.ROW_GAP - self.BOTTOM_ROW_H
        return r1, r2, r3

    # drawing helpers --------------------------------------------------
    def _box(self, x, y, w, h, lines, kind, dashed=False):
        c = self.canv
        fill, stroke = (colors.HexColor(v) for v in self.KINDS[kind])
        c.saveState()
        c.setFillColor(fill)
        c.setStrokeColor(stroke)
        c.setLineWidth(1.1)
        if dashed:
            c.setDash(3, 2)
        c.roundRect(x, y, w, h, 5, stroke=1, fill=1)
        c.restoreState()
        # Fit the text: shrink the font until the widest line fits the box.
        size_head, size_rest = 8.2, 7.4
        for _ in range(20):
            widest = max(
                stringWidth(line, SANS_BOLD if i == 0 else SANS, size_head if i == 0 else size_rest)
                for i, line in enumerate(lines)
            )
            if widest <= w - 8:
                break
            size_head -= 0.2
            size_rest -= 0.2
        leading = size_rest + 2.2
        block = size_head + 2.4 + leading * (len(lines) - 1)
        ty = y + h / 2 + block / 2 - size_head + 0.6
        c.saveState()
        c.setFillColor(INK)
        for i, line in enumerate(lines):
            font, size = (SANS_BOLD, size_head) if i == 0 else (SANS, size_rest)
            c.setFont(font, size)
            c.drawCentredString(x + w / 2, ty, line)
            ty -= (size_head + 2.4) if i == 0 else leading
        c.restoreState()

    def _arrow(self, points, dashed=False, color=INK):
        c = self.canv
        c.saveState()
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(1.1)
        if dashed:
            c.setDash(3, 2.5)
        path = c.beginPath()
        path.moveTo(*points[0])
        for p in points[1:]:
            path.lineTo(*p)
        c.drawPath(path, stroke=1, fill=0)
        c.setDash()
        (x1, y1), (x2, y2) = points[-2], points[-1]
        dx, dy = x2 - x1, y2 - y1
        length = (dx * dx + dy * dy) ** 0.5 or 1
        ux, uy = dx / length, dy / length
        head, half = 6.5, 3.2
        bx, by = x2 - ux * head, y2 - uy * head
        tri = c.beginPath()
        tri.moveTo(x2, y2)
        tri.lineTo(bx - uy * half, by + ux * half)
        tri.lineTo(bx + uy * half, by - ux * half)
        tri.close()
        c.drawPath(tri, stroke=0, fill=1)
        c.restoreState()

    def draw(self):
        w, h = self._col_w(), self.BOX_H
        r1, r2, r3 = self._rows()
        x = self._x
        check_red = colors.HexColor("#B04A4A")

        # Row 1, left to right.
        self._box(x(0), r1, w, h, ["Simulator", "SimPy, numpy", "seed 22"], "source")
        self._box(x(1), r1, w, h, ["raw_data/", "ground truth", "7 JSON files"], "source")
        self._box(x(2), r1, w, h, ["Mock Jira API", "FastAPI, uvicorn", "plus /capacity"], "api")
        self._box(x(3), r1, w, h, ["Extraction client", "httpx: auth,", "paging, retries"], "api")
        self._box(x(4), r1, w, h, ["landing/", "raw pages", "+ manifest.json"], "store")
        # Row 2, right to left.
        self._box(x(4), r2, w, h, ["Postgres: staging", "8 typed tables", "one transaction"], "store")
        self._box(x(3), r2, w, h, ["dbt: stg", "8 views", "renames only"], "dbt")
        self._box(x(2), r2, w, h, ["dbt: marts", "star schema", "+ 10 rpt_ tables"], "dbt")
        # The checks span columns 0 and 1 of row 2.
        cw = 2 * w + self.GAP
        self._box(
            x(0), r2, cw, h,
            ["Independent checks", "pytest reconciliation, sprint_report.py", "answer key, scripts/reconcile.py"],
            "check", dashed=True,
        )
        # Row 3: the dashboard under marts.
        self._box(x(2), r3, w, self.BOTTOM_ROW_H, ["Power BI", "dashboard, 5 pages"], "bi")

        mid1, mid2 = r1 + h / 2, r2 + h / 2
        for col in range(4):  # row 1 flow
            self._arrow([(x(col) + w, mid1), (x(col + 1), mid1)])
        self._arrow([(x(4) + w / 2, r1), (x(4) + w / 2, r2 + h)])  # landing -> staging
        self._arrow([(x(4), mid2), (x(3) + w, mid2)])  # staging -> stg
        self._arrow([(x(3), mid2), (x(2) + w, mid2)])  # stg -> marts
        self._arrow([(x(2) + w / 2, r2), (x(2) + w / 2, r3 + self.BOTTOM_ROW_H)])  # marts -> BI

        # Dashed: raw_data -> checks -> marts, staging.
        self._arrow([(x(1) + w / 2, r1), (x(1) + w / 2, r2 + h)], dashed=True, color=check_red)
        self._arrow([(x(0) + cw, mid2), (x(2), mid2)], dashed=True, color=check_red)
        route_y = r3 - 12
        self._arrow(
            [(x(0) + w / 2, r2), (x(0) + w / 2, route_y), (x(4) + w / 2, route_y), (x(4) + w / 2, r2)],
            dashed=True, color=check_red,
        )

        # Legend, right of the dashboard box.
        c = self.canv
        lx, ly = x(3) + 4, r3 + self.BOTTOM_ROW_H - 12
        c.saveState()
        c.setFont(SANS, 7.4)
        c.setFillColor(INK)
        c.setStrokeColor(INK)
        c.setLineWidth(1.1)
        c.line(lx, ly + 2.5, lx + 22, ly + 2.5)
        c.drawString(lx + 28, ly, "data flow")
        c.setStrokeColor(check_red)
        c.setDash(3, 2.5)
        c.line(lx, ly - 11.5, lx + 22, ly - 11.5)
        c.setDash()
        c.drawString(lx + 28, ly - 14, "independent checks")
        c.restoreState()


# ---------------------------------------------------------------- tables


def column_widths(rows: list[list[str]], avail: float) -> list[float]:
    pad = 9.0
    n = len(rows[0])
    natural = [0.0] * n
    minimum = [0.0] * n
    for r, row in enumerate(rows):
        font = SANS_BOLD if r == 0 else SANS
        for i, cell in enumerate(row[:n]):
            text = plain(cell)
            natural[i] = max(natural[i], stringWidth(text, font, 8) + pad)
            longest_word = max((stringWidth(wd, font, 8) for wd in text.split()), default=0)
            minimum[i] = max(minimum[i], min(longest_word + pad, avail * 0.3))
    if sum(natural) <= avail:
        widths = natural[:]
        widths[widths.index(max(widths))] += avail - sum(widths)
        return widths
    if sum(minimum) >= avail:
        return [m * avail / sum(minimum) for m in minimum]
    spare = avail - sum(minimum)
    stretch = [max(nat - m, 0.0) for nat, m in zip(natural, minimum)]
    total = sum(stretch) or 1.0
    return [m + spare * s / total for m, s in zip(minimum, stretch)]


def build_table(rows: list[list[str]], styles) -> Table:
    widths = column_widths(rows, FRAME_W)
    data = [
        [Paragraph(inline(cell), styles["CellHead" if r == 0 else "Cell"]) for cell in row]
        for r, row in enumerate(rows)
    ]
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("BOX", (0, 0), (-1, -1), 0.6, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    for r in range(2, len(rows), 2):
        commands.append(("BACKGROUND", (0, r), (-1, r), ZEBRA))
    table.setStyle(TableStyle(commands))
    return table


def split_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


# ---------------------------------------------------------------- code blocks


def build_code(lines: list[str], styles) -> Table:
    style = styles["Code"]
    max_chars = int((FRAME_W - 16) / stringWidth("M", MONO, style.fontSize))
    wrapped: list[str] = []
    for line in lines:
        while len(line) > max_chars:
            wrapped.append(line[:max_chars])
            line = "  " + line[max_chars:]
        wrapped.append(line)
    box = Table([[Preformatted("\n".join(wrapped), style)]], colWidths=[FRAME_W])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return box


# ---------------------------------------------------------------- Markdown to flowables

LIST_ITEM = re.compile(r"^(\s*)(-|\d+\.)\s+(.*)$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def parse(markdown: str, styles) -> list:
    lines = markdown.splitlines()
    story: list = []
    front = True  # before the first page break: the title page
    seen_title = False
    i = 0
    paragraph: list[str] = []

    def flush_paragraph():
        if paragraph:
            story.append(Paragraph(inline(" ".join(paragraph)), styles["Front" if front else "Body"]))
            paragraph.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush_paragraph()
            i += 1
            continue

        if stripped == "<!-- pagebreak -->":
            flush_paragraph()
            story.append(PageBreakIfNotEmpty())  # no blank page after a full one
            front = False
            i += 1
            continue

        if stripped == "[TOC]":
            flush_paragraph()
            story.append(Paragraph("Contents", styles["TOCHead"]))
            toc = TableOfContents(dotsMinLevel=0)
            toc.levelStyles = [
                ParagraphStyle("TOC1", fontName=SANS_BOLD, fontSize=10, leading=14, leftIndent=0, firstLineIndent=0, spaceBefore=5, textColor=INK),
                ParagraphStyle("TOC2", fontName=SANS, fontSize=9, leading=12.5, leftIndent=16, firstLineIndent=0, textColor=INK),
            ]
            story.append(toc)
            i += 1
            continue

        if stripped.startswith("```"):
            flush_paragraph()
            info = stripped[3:].strip()
            block: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1  # the closing fence
            if info == "diagram:architecture":
                # No spacer before it, so the heading above stays with the diagram.
                story.append(ArchitectureDiagram())
                story.append(Spacer(1, 8))
            else:
                story.append(build_code(block, styles))
                story.append(Spacer(1, 7))
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            level, text = len(heading.group(1)), heading.group(2)
            if level == 1 and not seen_title:
                story.append(Paragraph(inline(text), styles["Title"]))
                seen_title = True
            else:
                story.append(Paragraph(inline(text), styles[{1: "H2", 2: "H2", 3: "H3", 4: "H4"}[level]]))
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and TABLE_SEPARATOR.match(lines[i + 1]):
            flush_paragraph()
            rows = [split_row(line)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            width = len(rows[0])
            rows = [(row + [""] * width)[:width] for row in rows]
            story.append(build_table(rows, styles))
            story.append(Spacer(1, 8))
            continue

        item = LIST_ITEM.match(line)
        if item:
            flush_paragraph()
            indent, marker, text = item.groups()
            parts = [text]
            i += 1
            # Continuation lines: indented, not blank, not a new item.
            while i < len(lines) and lines[i].strip() and lines[i].startswith(" ") and not LIST_ITEM.match(lines[i]):
                parts.append(lines[i].strip())
                i += 1
            level = 2 if len(indent) >= 2 else 1
            bullet = marker if marker != "-" else ("•" if level == 1 else "–")
            story.append(Paragraph(inline(" ".join(parts)), styles[f"Bullet{level}"], bulletText=bullet))
            # A list ends with a little space before the next block.
            if i >= len(lines) or not lines[i].strip():
                story.append(Spacer(1, 3))
            continue

        paragraph.append(stripped)
        i += 1

    flush_paragraph()
    return story


# ---------------------------------------------------------------- document


class JourneyDoc(BaseDocTemplate):
    def __init__(self, filename: str):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=MARGIN_X,
            rightMargin=MARGIN_X,
            topMargin=MARGIN_TOP,
            bottomMargin=MARGIN_BOTTOM,
            title=DOC_TITLE,
            author=DOC_AUTHOR,
            subject="Why the project is built this way, and how it got there",
            creator="scripts/build_journey_pdf.py",
        )
        frame = Frame(MARGIN_X, MARGIN_BOTTOM, FRAME_W, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM, id="body",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=self._footer)])
        self._heading_count = 0

    @staticmethod
    def _footer(canvas, doc):
        if doc.page == 1:
            return
        canvas.saveState()
        y = MARGIN_BOTTOM - 10 * mm
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_X, y + 9, PAGE_W - MARGIN_X, y + 9)
        canvas.setFont(SANS, 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN_X, y, DOC_TITLE)
        canvas.drawRightString(PAGE_W - MARGIN_X, y, f"Page {doc.page}")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        name = flowable.style.name
        if name not in ("H2", "H3"):
            return
        level = 0 if name == "H2" else 1
        text = flowable.getPlainText()
        key = f"h{self._heading_count}"
        self._heading_count += 1
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=level, closed=False)
        self.notify("TOCEntry", (level, text, self.page, key))

    def beforeDocument(self):
        self._heading_count = 0


def main() -> int:
    if not SOURCE.is_file():
        print(f"Missing source: {SOURCE.relative_to(ROOT)}", file=sys.stderr)
        return 1
    register_fonts()
    styles = make_styles()
    story = parse(SOURCE.read_text(encoding="utf-8"), styles)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = JourneyDoc(str(OUTPUT))
    doc.multiBuild(story)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {doc.page} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
