"""Parse a page Markdown file into the blocks the publisher reconciles against Feishu.

The parser understands exactly the subset `scripts/export.py` writes, plus the
inline styles it renders: headings, paragraphs, bullets, ordered items, fenced
code, blockquotes, dividers, images, file links, and tables. Everything is a pure
function of the text, so the tests run offline.

Paragraphs are one line each. That is what the export writes, and it keeps a CJK
paragraph from gaining a space when two lines are joined.
"""

import re
from dataclasses import dataclass, field

IMAGE_RE = re.compile(r"^!\[[^\]]*\]\(<?([^)>]+)>?\)$")
FILE_RE = re.compile(r"^📎 \[([^\]]+)\]\(<?([^)>]+)>?\)$")
ORDERED_RE = re.compile(r"^\d+\.\s+(.*)$")
BULLET_RE = re.compile(r"^[-*]\s+(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE_RE = re.compile(r"^```([A-Za-z0-9_+-]*)\s*$")
TABLE_ROW_RE = re.compile(r"^\|.*\|$")
TABLE_SEPARATOR_RE = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+$")

LANGUAGE_NAMES = {
    "": "",
    "bash": "bash",
    "json": "json",
    "java": "java",
    "javascript": "javascript",
    "markdown": "markdown",
    "python": "python",
    "typescript": "typescript",
    "text": "",
    "xml": "xml",
    "yaml": "yaml",
}


@dataclass
class Block:
    kind: str          # heading, paragraph, bullet, ordered, code, quote, divider,
                       # image, file, table
    text: str = ""
    level: int = 0     # heading level (2-6)
    language: str = ""  # code fence language
    target: str = ""   # image path or file path
    name: str = ""     # file display name
    rows: list = field(default_factory=list)  # table rows, each a list of cell strings
    column_width: list = field(default_factory=list)  # table column widths in px
    header_row: bool = False  # the table's first row is a header row
    width: int = 0     # image display width in px, 0 for the natural size
    height: int = 0    # image display height in px

    def signature(self):
        """Identity used to align a parsed block with the block already in Feishu."""
        if self.kind == "table":
            return ("table", tuple(tuple(row) for row in self.rows))
        return (self.kind, self.text, self.level, self.target, self.name)


@dataclass
class Page:
    title: str = ""
    doc_id: str = ""
    wiki_node: str = ""
    heading_shift: int = 0
    blocks: list = field(default_factory=list)


def _front_matter(lines):
    meta = {}
    if not lines or lines[0].strip() != "---":
        return meta, 0
    for index in range(1, len(lines)):
        line = lines[index].strip()
        if line == "---":
            return meta, index + 1
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    raise ValueError("front matter is not closed")


def parse_inline(text):
    """Split inline Markdown into Feishu text_run elements.

    Supports the styles the exporter writes: `code`, **bold**, *italic*,
    ~~strike~~, and [text](url). They may nest; the innermost marker wins.
    """
    runs = []
    buffer = []

    def flush():
        if buffer:
            runs.append({"text_run": {"content": "".join(buffer),
                                      "text_element_style": {}}})
            buffer.clear()

    index = 0
    while index < len(text):
        if text.startswith("`", index):
            end = text.find("`", index + 1)
            if end > index:
                flush()
                runs.append({"text_run": {
                    "content": text[index + 1:end],
                    "text_element_style": {"inline_code": True},
                }})
                index = end + 1
                continue
        if text.startswith("**", index):
            end = text.find("**", index + 2)
            if end > index:
                flush()
                inner = parse_inline(text[index + 2:end])
                for run in inner:
                    run["text_run"]["text_element_style"]["bold"] = True
                runs.extend(inner)
                index = end + 2
                continue
        if text.startswith("~~", index):
            end = text.find("~~", index + 2)
            if end > index:
                flush()
                inner = parse_inline(text[index + 2:end])
                for run in inner:
                    run["text_run"]["text_element_style"]["strikethrough"] = True
                runs.extend(inner)
                index = end + 2
                continue
        if text.startswith("*", index):
            end = text.find("*", index + 1)
            if end > index:
                flush()
                inner = parse_inline(text[index + 1:end])
                for run in inner:
                    run["text_run"]["text_element_style"]["italic"] = True
                runs.extend(inner)
                index = end + 1
                continue
        if text.startswith("[", index):
            match = re.match(r"\[([^\]]*)\]\(<?([^)>]+)>?\)", text[index:])
            if match:
                flush()
                runs.append({"text_run": {
                    "content": match.group(1),
                    "text_element_style": {"link": {"url": match.group(2)}},
                }})
                index += match.end()
                continue
        buffer.append(text[index])
        index += 1
    flush()
    if not runs:
        runs.append({"text_run": {"content": "", "text_element_style": {}}})
    return runs


def _split_row(line):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    cells = re.split(r"(?<!\\)\|", body)
    return [cell.strip().replace("\\|", "|") for cell in cells]


def apply_table_layout(page, value):
    """Attach the front matter's table widths to the page's tables, in order.

    The value is one spec per table, separated by `;`. A spec lists the column
    widths in pixels and ends with `header` when the first row is a header row:

        table_layout: 260,260,260; 260,260,260; 240,540,header
    """
    tables = [block for block in page.blocks if block.kind == "table"]
    if not value.strip():
        return
    specs = [spec.strip() for spec in value.split(";") if spec.strip()]
    if len(specs) != len(tables):
        raise ValueError(
            "table_layout has %d entries but the page has %d tables"
            % (len(specs), len(tables)))
    for block, spec in zip(tables, specs):
        parts = [part.strip() for part in spec.split(",") if part.strip()]
        header = bool(parts) and parts[-1].lower() == "header"
        if header:
            parts = parts[:-1]
        widths = [int(part) for part in parts]
        columns = len(block.rows[0]) if block.rows else 0
        if len(widths) != columns:
            raise ValueError(
                "table_layout entry %r has %d widths but the table has %d columns"
                % (spec, len(widths), columns))
        block.column_width = widths
        block.header_row = header


def apply_image_layout(page, value):
    """Attach the front matter's image sizes to the page's images, in order.

    The value is one `WIDTHxHEIGHT` spec per image block, separated by `;`:

        image_layout: 780x234; 354x354

    Without it an image keeps the size it gets from its own pixels, which is
    how a translated page ends up with images a different size than its twin.
    """
    images = [block for block in page.blocks if block.kind == "image"]
    if not value.strip():
        return
    specs = [spec.strip() for spec in value.split(";") if spec.strip()]
    if len(specs) != len(images):
        raise ValueError(
            "image_layout has %d entries but the page has %d images"
            % (len(specs), len(images)))
    for block, spec in zip(images, specs):
        width, _, height = spec.lower().partition("x")
        try:
            block.width, block.height = int(width), int(height)
        except ValueError:
            raise ValueError(
                "image_layout entry %r is not a WIDTHxHEIGHT size" % spec)
        if block.width <= 0 or block.height <= 0:
            raise ValueError(
                "image_layout entry %r is not a WIDTHxHEIGHT size" % spec)


def parse_page(markdown):
    lines = markdown.split("\n")
    meta, start = _front_matter(lines)
    page = Page(
        title=meta.get("title", ""),
        doc_id=meta.get("doc_id", ""),
        wiki_node=meta.get("wiki_node", ""),
        heading_shift=int(meta.get("heading_shift", "0") or 0),
    )

    index = start
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if not stripped:
            index += 1
            continue

        fence = FENCE_RE.match(stripped)
        if fence:
            language = fence.group(1)
            body = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                body.append(lines[index])
                index += 1
            index += 1  # closing fence
            page.blocks.append(Block(kind="code", text="\n".join(body),
                                     language=language))
            continue

        heading = HEADING_RE.match(stripped)
        if heading:
            level = len(heading.group(1))
            text = heading.group(2).strip()
            # The first `# title` repeats the front matter title and has no block
            # of its own in Feishu.
            if level == 1 and not page.blocks:
                index += 1
                continue
            page.blocks.append(Block(kind="heading", text=text, level=level))
            index += 1
            continue

        if stripped == "---":
            page.blocks.append(Block(kind="divider"))
            index += 1
            continue

        image = IMAGE_RE.match(stripped)
        if image:
            page.blocks.append(Block(kind="image", target=image.group(1)))
            index += 1
            continue

        file_match = FILE_RE.match(stripped)
        if file_match:
            page.blocks.append(Block(kind="file", name=file_match.group(1),
                                     target=file_match.group(2)))
            index += 1
            continue

        if stripped.startswith(">"):
            quote_lines = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                raw = lines[index].strip()[1:]
                quote_lines.append(raw[1:] if raw.startswith(" ") else raw)
                index += 1
            text = "\n".join(quote_lines).strip("\n")
            page.blocks.append(Block(kind="quote", text=text))
            continue

        if TABLE_ROW_RE.match(stripped):
            rows = []
            while index < len(lines) and TABLE_ROW_RE.match(lines[index].strip()):
                row = lines[index].strip()
                if not TABLE_SEPARATOR_RE.match(row):
                    rows.append(_split_row(row))
                index += 1
            page.blocks.append(Block(kind="table", rows=rows))
            continue

        bullet = BULLET_RE.match(stripped)
        if bullet:
            page.blocks.append(Block(kind="bullet", text=bullet.group(1).strip()))
            index += 1
            continue

        ordered = ORDERED_RE.match(stripped)
        if ordered:
            page.blocks.append(Block(kind="ordered", text=ordered.group(1).strip()))
            index += 1
            continue

        page.blocks.append(Block(kind="paragraph", text=stripped))
        index += 1

    apply_table_layout(page, meta.get("table_layout", ""))
    apply_image_layout(page, meta.get("image_layout", ""))
    return page
