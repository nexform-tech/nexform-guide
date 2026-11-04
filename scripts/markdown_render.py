"""Render Feishu docx blocks as Markdown.

The renderer is pure: it takes the block list returned by the docx API and two
callbacks that supply link targets for images and files, and returns Markdown
text. Keeping it free of network access lets the publish step reuse the same
mapping in reverse and lets the tests run offline.

Heading levels shift by one: Feishu's heading1 becomes `##`, because the page
title is written as `# <title>` from the front matter. The publisher shifts the
other way, so a round trip is stable.
"""

import re
import urllib.parse

# docx block types
PAGE = 1
TEXT = 2
HEADING1 = 3
HEADING2 = 4
HEADING3 = 5
HEADING4 = 6
BULLET = 12
ORDERED = 13
CODE = 14
QUOTE = 15
CALLOUT = 19
DIVIDER = 22
FILE = 23
GRID = 24
GRID_COLUMN = 25
IMAGE = 27
TABLE = 31
TABLE_CELL = 32
FILE_VIEW = 33

HEADING_LEVELS = {HEADING1: 2, HEADING2: 3, HEADING3: 4, HEADING4: 5}

# Feishu's code-language enum. Only the values we actually find are listed; an
# unknown value renders as a plain fence and is recorded in the block map.
CODE_LANGUAGES = {
    1: "",
    7: "bash",
    29: "json",
    30: "java",
    32: "javascript",
    40: "markdown",
    49: "python",
    63: "typescript",
    66: "xml",
    67: "yaml",
}
LANGUAGE_IDS = {v: k for k, v in CODE_LANGUAGES.items() if v}

TEXT_KEYS = {
    TEXT: "text",
    HEADING1: "heading1",
    HEADING2: "heading2",
    HEADING3: "heading3",
    HEADING4: "heading4",
    BULLET: "bullet",
    ORDERED: "ordered",
    QUOTE: "quote",
    CALLOUT: "callout",
}


def _markdown_link(text, target):
    """Link whose destination may contain spaces or non-ASCII characters."""
    if any(char.isspace() for char in target):
        return "[%s](<%s>)" % (text, target)
    return "[%s](%s)" % (text, target)


def _style(text, style):
    if not text.strip():
        return text
    # Emphasis and links must hug the text: `** x **` is not valid Markdown, and
    # `[ x](y)` trips the spaces-inside-links rule. Keep the padding outside.
    core = text.strip()
    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()):]
    if style.get("inline_code"):
        core = "`%s`" % core
    if style.get("bold"):
        core = "**%s**" % core
    if style.get("italic"):
        core = "*%s*" % core
    if style.get("strikethrough"):
        core = "~~%s~~" % core
    link = style.get("link") or {}
    url = link.get("url") if isinstance(link, dict) else None
    if url:
        # Feishu stores link URLs percent-encoded in full, slashes included.
        core = _markdown_link(core, urllib.parse.unquote(url))
    return lead + core + trail


def inline_text(elements):
    """Join a block's elements into one inline Markdown string."""
    out = []
    for element in elements or []:
        if "text_run" in element:
            run = element["text_run"]
            out.append(_style(run.get("content", ""), run.get("text_element_style") or {}))
        elif "mention_doc" in element:
            mention = element["mention_doc"]
            out.append("[%s](%s)" % (mention.get("title", ""), mention.get("url", "")))
        elif "equation" in element:
            out.append("$%s$" % element["equation"].get("content", ""))
    return "".join(out)


def _cell_markup(text):
    return text.replace("|", "\\|").replace("\n", "<br>")


class Renderer:
    def __init__(self, blocks, image_target, file_target, heading_shift=0):
        """image_target(block) -> link, file_target(block) -> (name, link)."""
        self.by_id = {block["block_id"]: block for block in blocks}
        self.image_target = image_target
        self.file_target = file_target
        self.heading_shift = heading_shift
        self.blocks = []  # (block_id, block_type) in document order

    # -- block level -------------------------------------------------------

    def render(self, root_id):
        root = self.by_id[root_id]
        text = self._render_children(root.get("children", [])).strip("\n")
        return _strip_trailing_space(text)

    def _render_children(self, children, depth=0):
        parts = []
        previous_kind = None
        for child_id in children:
            block = self.by_id.get(child_id)
            if block is None:
                continue
            kind = block["block_type"]
            text = self._render_block(block, depth)
            if not text:
                continue
            # Consecutive list items form one tight list; everything else is a
            # paragraph of its own and gets a blank line.
            if previous_kind in (BULLET, ORDERED) and kind in (BULLET, ORDERED):
                parts[-1] += "\n" + text
            else:
                parts.append(text)
            previous_kind = kind
        return "\n\n".join(parts) + "\n" if parts else ""

    def _render_block(self, block, depth):
        kind = block["block_type"]
        self.blocks.append((block["block_id"], kind))

        if kind in HEADING_LEVELS:
            key = TEXT_KEYS[kind]
            level = max(1, HEADING_LEVELS[kind] + self.heading_shift)
            return "#" * level + " " + inline_text(block[key].get("elements"))
        if kind == TEXT:
            return inline_text(block["text"].get("elements"))
        if kind == BULLET:
            return self._list_item(block, depth, "- ")
        if kind == ORDERED:
            return self._list_item(block, depth, "1. ")
        if kind == CODE:
            language = CODE_LANGUAGES.get(
                (block["code"].get("style") or {}).get("language"), ""
            )
            body = inline_text(block["code"].get("elements")).rstrip("\n")
            return "```%s\n%s\n```" % (language, body)
        if kind == QUOTE:
            body = inline_text(block["quote"].get("elements"))
            return _quote(body)
        if kind == CALLOUT:
            body = inline_text(block["callout"].get("elements"))
            if not body.strip():
                body = self._render_children(block.get("children", []), depth).strip("\n")
            return _quote(body) if body.strip() else ""
        if kind == DIVIDER:
            return "---"
        if kind == IMAGE:
            return "![image](%s)" % self.image_target(block)
        if kind == FILE_VIEW:
            return self._file_line(block)
        if kind == FILE:
            # A file block normally hangs under a file view block, which already
            # rendered it. Rendering again would duplicate the attachment.
            return ""
        if kind == TABLE:
            return self._render_table(block)
        if kind in (GRID, GRID_COLUMN):
            return self._render_children(block.get("children", []), depth)
        return ""

    def _list_item(self, block, depth, marker):
        key = TEXT_KEYS[block["block_type"]]
        body = inline_text(block[key].get("elements"))
        indent = "  " * depth
        lines = [indent + marker + body]
        nested = self._render_children(block.get("children", []), depth + 1)
        if nested:
            lines.append(nested.rstrip("\n"))
        return "\n".join(lines)

    def _file_line(self, block):
        inner_id = (block.get("children") or [None])[0]
        inner = self.by_id.get(inner_id, {})
        info = inner.get("file") or block.get("file") or {}
        name = info.get("name", "")
        return "📎 " + _markdown_link(name, self.file_target(block, name))

    def _render_table(self, block):
        table = block["table"]
        cells = table.get("cells") or []
        column_size = (table.get("property") or {}).get("column_size") or 0
        if not column_size or len(cells) < column_size:
            return ""
        rows = [cells[i:i + column_size] for i in range(0, len(cells), column_size)]
        rendered = [[self._render_cell(cell_id) for cell_id in row] for row in rows]
        header, body = rendered[0], rendered[1:]
        lines = ["| " + " | ".join(header) + " |"]
        lines.append("|" + "|".join([" --- "] * column_size) + "|")
        for row in body:
            lines.append("| " + " | ".join(row) + " |")
        return "\n".join(lines)

    def _render_cell(self, cell_id):
        cell = self.by_id.get(cell_id)
        if cell is None:
            return ""
        pieces = []
        for child_id in cell.get("children", []):
            child = self.by_id.get(child_id)
            if child is None:
                continue
            self.blocks.append((child["block_id"], child["block_type"]))
            kind = child["block_type"]
            if kind == FILE_VIEW:
                pieces.append(self._file_line(child))
            elif kind == IMAGE:
                pieces.append("![image](%s)" % self.image_target(child))
            elif kind in TEXT_KEYS:
                pieces.append(inline_text(child[TEXT_KEYS[kind]].get("elements")))
            elif kind == CODE:
                pieces.append(inline_text(child["code"].get("elements")))
        text = "<br>".join(p.strip() for p in pieces if p.strip())
        return _cell_markup(text)


def _strip_trailing_space(text):
    """Drop trailing spaces outside code fences.

    Feishu text runs often end in a space; left in place they would become
    trailing whitespace in the Markdown. Code block contents are left untouched.
    """
    out = []
    in_fence = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        out.append(line if in_fence else line.rstrip())
    return "\n".join(out)


def _quote(body):
    # A blank line inside a quote is a bare `>`; `> ` would be a trailing space.
    return "\n".join("> " + line if line.strip() else ">" for line in body.split("\n"))


def heading_title(title):
    return "# " + title


def slugify(title):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug
