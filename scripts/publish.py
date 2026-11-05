#!/usr/bin/env python3
"""Publish the Markdown in `pages/` back into its Feishu documents, in place.

The script reads the page, describes the blocks that are already in Feishu, and
asks `reconcile.plan()` what has to change. Only the differences are sent: text
is patched, media is re-uploaded when its bytes changed, and blocks are inserted
or deleted where the document differs in length. No block is rebuilt wholesale,
so existing block links, comments and permalinks survive a publish.

After writing it reads the document back and re-plans; a publish that leaves
work behind exits non-zero. That read-back is also how the first
"export -> publish" round trip is proven to be a no-op.

Usage:
    python3 scripts/publish.py [--page KEY ...] [--dry-run] [--no-verify]
"""

import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from feishu_client import FeishuClient  # noqa: E402
from markdown_parse import (  # noqa: E402
    FILE_RE,
    IMAGE_RE,
    Block,
    parse_inline,
    parse_page,
)
from markdown_render import (  # noqa: E402
    BULLET,
    CALLOUT,
    CODE,
    CODE_LANGUAGES,
    DIVIDER,
    FILE,
    FILE_VIEW,
    GRID,
    GRID_COLUMN,
    HEADING_LEVELS,
    IMAGE,
    LANGUAGE_IDS,
    ORDERED,
    QUOTE,
    TABLE,
    TEXT,
    TEXT_KEYS,
    inline_text,
)
from reconcile import plan  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CELL_IMAGE_WIDTH = 240

# The children API creates at most nine rows in one table; the rest are appended
# with insert_table_row, one at a time.
TABLE_CREATE_ROWS = 9

# Table cells and images are centered like the Chinese pages. The docx block
# model carries no vertical alignment, so this is the only one the API sets.
CENTER = 2

KIND_BY_TYPE = {
    TEXT: "paragraph",
    BULLET: "bullet",
    ORDERED: "ordered",
    CODE: "code",
    QUOTE: "quote",
    CALLOUT: "quote",
    DIVIDER: "divider",
}


class PublishError(RuntimeError):
    pass


# -- describing what Feishu already has -------------------------------------


def _markdown_link(text, target):
    if any(char.isspace() for char in target):
        return "[%s](<%s>)" % (text, target)
    return "[%s](%s)" % (text, target)


def _asset_path(page_key, block_id):
    """Local copy of an image block, if the export downloaded one."""
    folder = os.path.join(ROOT, "assets", "images", page_key)
    if not os.path.isdir(folder):
        return ""
    for name in sorted(os.listdir(folder)):
        if name.startswith(block_id + "."):
            return "assets/images/%s/%s" % (page_key, name)
    return ""


def _file_name(block, by_id):
    inner_id = (block.get("children") or [None])[0]
    inner = by_id.get(inner_id) or {}
    info = inner.get("file") or block.get("file") or {}
    return info.get("name", "")


def _file_token(block, by_id):
    inner_id = (block.get("children") or [None])[0]
    inner = by_id.get(inner_id) or {}
    info = inner.get("file") or block.get("file") or {}
    return info.get("token", "")


def _cell_text(by_id, cell_id, page_key, assets=None):
    """Rebuild the Markdown cell markup the exporter would write."""
    cell = by_id.get(cell_id) or {}
    pieces = []
    for child_id in cell.get("children", []):
        child = by_id.get(child_id)
        if child is None:
            continue
        kind = child["block_type"]
        if kind == FILE_VIEW:
            name = _file_name(child, by_id)
            pieces.append("📎 " + _markdown_link(name, "files/%s" % name))
        elif kind == IMAGE:
            target = (assets or {}).get(child["block_id"])
            if not target:
                target = _asset_path(page_key, child["block_id"])
            pieces.append("![image](%s)" % target)
        elif kind in TEXT_KEYS:
            pieces.append(inline_text(child[TEXT_KEYS[kind]].get("elements")))
        elif kind == CODE:
            pieces.append(inline_text(child["code"].get("elements")))
    text = "<br>".join(piece.strip() for piece in pieces if piece.strip())
    return text.replace("|", "\\|").replace("\n", "<br>")


def describe(blocks, root_id, shift, page_key, assets=None):
    """Turn live blocks into the shape `reconcile.plan()` understands.

    `assets` maps a media block created by this publish to its local path; such
    a block has no exported copy yet for `_asset_path` to find.
    """
    by_id = {block["block_id"]: block for block in blocks}
    entries = []

    def entry(block, parent, position, addressable):
        return {
            "block_id": block["block_id"],
            "block": block,
            "parent": parent,
            "position": position,
            "addressable": addressable,
        }

    def walk(parent_id, children, addressable):
        for position, child_id in enumerate(children):
            block = by_id.get(child_id)
            if block is None:
                continue
            if block["block_type"] == FILE:
                # Rendered by the file view block that wraps it.
                continue
            item = entry(block, parent_id, position,
                         addressable and parent_id == root_id)
            kind = block["block_type"]

            if kind in HEADING_LEVELS:
                item.update(kind="heading", level=HEADING_LEVELS[kind] + shift,
                            text=inline_text(block[TEXT_KEYS[kind]].get("elements")))
            elif kind == TEXT:
                item.update(kind="paragraph",
                            text=inline_text(block["text"].get("elements")))
            elif kind in (BULLET, ORDERED):
                item.update(kind=KIND_BY_TYPE[kind],
                            text=inline_text(block[TEXT_KEYS[kind]].get("elements")))
            elif kind == CODE:
                item.update(kind="code",
                            text=inline_text(block["code"].get("elements")).rstrip("\n"),
                            language=CODE_LANGUAGES.get(
                                (block["code"].get("style") or {}).get("language"), ""))
            elif kind == QUOTE:
                item.update(kind="quote",
                            text=inline_text(block["quote"].get("elements")))
            elif kind == CALLOUT:
                parts = [inline_text(by_id[c][TEXT_KEYS[by_id[c]["block_type"]]]
                                     .get("elements"))
                         for c in block.get("children", [])
                         if by_id.get(c, {}).get("block_type") in TEXT_KEYS]
                item.update(kind="quote", text="\n\n".join(parts))
            elif kind == DIVIDER:
                item.update(kind="divider")
            elif kind == IMAGE:
                item.update(kind="image",
                            target=_asset_path(page_key, block["block_id"]),
                            token=block["image"].get("token", ""))
            elif kind == FILE_VIEW:
                name = _file_name(block, by_id)
                item.update(kind="file", name=name, target="files/%s" % name,
                            token=_file_token(block, by_id))
            elif kind == TABLE:
                table = block["table"]
                columns = (table.get("property") or {}).get("column_size") or 0
                cells = table.get("cells") or []
                rows = [cells[i:i + columns] for i in range(0, len(cells), columns)]
                item.update(kind="table",
                            rows=[[_cell_text(by_id, cell, page_key, assets)
                                   for cell in row] for row in rows])
            elif kind in (GRID, GRID_COLUMN):
                walk(block["block_id"], block.get("children", []), False)
                continue
            else:
                continue

            # The exporter drops blocks that render to nothing (empty spacer
            # paragraphs are common), so they have no Markdown counterpart and
            # must not look like deletions.
            if item["kind"] in ("paragraph", "heading", "bullet", "ordered",
                                "quote") and not (item.get("text") or "").strip():
                continue

            entries.append(item)

    root = by_id[root_id]
    walk(root_id, root.get("children", []), True)
    return entries, by_id


def _describe_page(blocks, page, page_key, assets=None):
    root = next((block for block in blocks if block["block_type"] == 1), None)
    if root is None:
        raise PublishError("%s: no page root block" % page_key)
    return describe(blocks, root["block_id"], page.heading_shift, page_key,
                    assets)


# -- executing --------------------------------------------------------------


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _local_bytes(target):
    path = os.path.join(ROOT, target)
    if not os.path.isfile(path):
        raise PublishError("missing local file: %s (commit it before publishing)"
                           % target)
    with open(path, "rb") as handle:
        return handle.read()


def _patch_elements(client, doc_id, block_id, text):
    client.patch_block(doc_id, block_id, {
        "update_text_elements": {"elements": parse_inline(text)},
    })


def _patch_text(client, doc_id, item, parsed, by_id):
    block = item["block"]
    kind = block["block_type"]
    if kind != CALLOUT:
        _patch_elements(client, doc_id, block["block_id"], parsed.text)
        return

    parts = parsed.text.split("\n\n")
    text_ids = [c for c in block.get("children", [])
                if by_id.get(c, {}).get("block_type") == TEXT]
    if len(text_ids) != len(parts) or len(block.get("children", [])) != len(text_ids):
        raise PublishError(
            "callout %s has %d text children but the page has %d paragraphs; "
            "edit it in Feishu and re-run the export"
            % (block["block_id"], len(text_ids), len(parts)))
    for child_id, part in zip(text_ids, parts):
        _patch_elements(client, doc_id, child_id, part)


def _is_media_piece(piece):
    piece = piece.strip()
    return bool(IMAGE_RE.match(piece) or FILE_RE.match(piece))


def _cell_plain_text(block):
    """The plain text a cell's text block holds, empty when it carries nothing."""
    elements = ((block.get("text") or {}).get("elements")) or []
    return "".join((element.get("text_run") or {}).get("content") or ""
                   for element in elements)


def _patch_table(client, doc_id, item, parsed, by_id, row_limit=None):
    columns = (item["block"]["table"].get("property") or {}).get("column_size") or 0
    cells = item["block"]["table"].get("cells") or []
    rows = parsed.rows if row_limit is None else parsed.rows[:row_limit]
    for row_index, row in enumerate(rows):
        if len(row) != columns:
            raise PublishError(
                "table row %d has %d cells but the table has %d columns; "
                "rebuild the table" % (row_index, len(row), columns))
        for column_index, text in enumerate(row):
            cell_id = cells[row_index * columns + column_index]
            cell = by_id.get(cell_id) or {}
            children = cell.get("children") or []
            text_children = [c for c in children
                             if by_id.get(c, {}).get("block_type") == TEXT]
            media_children = [c for c in children if c not in text_children]
            # A cell may hold an image or a file next to its text; those lines
            # have a block of their own and are not text to patch. Feishu also
            # leaves an empty text block after such a block, which is padding
            # rather than a line of the page, so it is not patched either.
            pieces = text.split("<br>")
            media = [piece for piece in pieces if _is_media_piece(piece)]
            text_pieces = [piece for piece in pieces if not _is_media_piece(piece)]
            padding = text_children[len(text_pieces):]
            if (len(media_children) != len(media)
                    or len(text_children) < len(text_pieces)
                    or any(_cell_plain_text(by_id.get(c, {})).strip()
                           for c in padding)):
                raise PublishError(
                    "table cell %s has %d children but the page has %d text "
                    "lines and %d media; edit that cell in Feishu and re-run "
                    "the export" % (cell_id, len(children), len(text_pieces),
                                    len(media)))
            for child_id, piece in zip(text_children, text_pieces):
                _patch_elements(client, doc_id, child_id, piece)


def _table_property_mismatch(block, live_block):
    """True when a matched table's width or header row differs from the page."""
    if not block.column_width:
        return False
    prop = (live_block.get("table") or {}).get("property") or {}
    widths = [int(width) for width in (prop.get("column_width") or [])]
    return (widths != list(block.column_width)
            or bool(prop.get("header_row")) != bool(block.header_row))


def _sync_table_property(client, doc_id, item, block):
    """Patch column widths and the header row of a table already in Feishu."""
    prop = (item["block"].get("table") or {}).get("property") or {}
    if [int(width) for width in (prop.get("column_width") or [])] != list(block.column_width):
        for index, width in enumerate(block.column_width):
            client.patch_block(doc_id, item["block_id"], {
                "update_table_property": {"column_width": width,
                                          "column_index": index}})
    if bool(prop.get("header_row")) != bool(block.header_row):
        client.patch_block(doc_id, item["block_id"], {
            "update_table_property": {"header_row": block.header_row}})


def _image_size_mismatch(block, live_block):
    """True when a matched image is displayed at a size the page does not want."""
    if not block.width or not block.height:
        return False
    image = live_block.get("image") or {}
    return (image.get("width") != block.width
            or image.get("height") != block.height)


def _sync_image_size(client, doc_id, item, block):
    """Give an image already in Feishu the display size the page declares.

    Width and height are all that change: the block keeps its token, so the
    bytes and the block itself are untouched.
    """
    image = item["block"].get("image") or {}
    client.patch_block(doc_id, item["block_id"], {"replace_image": {
        "token": item.get("token") or image.get("token", ""),
        "width": block.width,
        "height": block.height,
        "align": CENTER,
    }})


def _fill_cell(client, doc_id, cell_id, text, by_id):
    """Write one cell of a row Feishu has just added.

    A new row's cells hold one empty paragraph each. Those paragraphs are
    reused for the first text pieces, and media or extra paragraphs are created
    around them, so the cell never loses its last block. Empty paragraphs the
    content does not use are deleted afterwards, else the cell would read back
    with a blank line the page does not have.
    """
    cell = by_id.get(cell_id) or {}
    spare = []
    for child_id in cell.get("children") or []:
        child = by_id.get(child_id) or {}
        if child.get("block_type") != TEXT:
            raise PublishError(
                "new table cell %s already holds %s content; edit it in Feishu "
                "and re-run the export" % (cell_id, child.get("block_type")))
        if inline_text(child["text"].get("elements")).strip():
            raise PublishError(
                "new table cell %s already holds text; edit it in Feishu and "
                "re-run the export" % cell_id)
        spare.append(child_id)

    created = {}
    position = 0
    for piece in (piece.strip() for piece in text.split("<br>")):
        if not piece:
            continue
        image = IMAGE_RE.match(piece)
        file_match = FILE_RE.match(piece)
        if image:
            block = Block("image", target=image.group(1))
        elif file_match:
            block = Block("file", name=file_match.group(1),
                          target=file_match.group(2))
        else:
            block = Block("paragraph", text=piece)
        if block.kind in ("image", "file"):
            block_id = _create_media(client, doc_id, block, cell_id, position,
                                     max_width=CELL_IMAGE_WIDTH)
            created[block_id] = block.target
        elif spare:
            _patch_elements(client, doc_id, spare.pop(0), piece)
        else:
            response = client.create_children(
                doc_id, cell_id, [block_payload(block, 0)], position)
            _created_id(response.get("children") or [])
        position += 1
    if spare:
        # A cell must keep at least one block, so the empty paragraphs a media
        # cell does not need are removed only after its content is in place.
        after = {block["block_id"]: block for block in client.list_blocks(doc_id)}
        children = (after.get(cell_id) or {}).get("children") or []
        for index in range(len(children) - 1, -1, -1):
            if children[index] in spare:
                client.delete_children(doc_id, cell_id, index, index + 1)
    return created


def _extend_table(client, page, action, existing, by_id):
    """Append the rows the page has and the table lacks, then fill the new cells.

    Returns the media blocks it created, by block id, for the read-back check.
    """
    item = existing[action["index"]]
    table_id = item["block_id"]
    parsed = page.blocks[action["parsed"]]
    old_rows = len(item.get("rows") or [])
    _patch_table(client, page.doc_id, item, parsed, by_id, row_limit=old_rows)
    for row_index in range(old_rows, len(parsed.rows)):
        client.insert_table_row(page.doc_id, table_id, row_index)

    after = {block["block_id"]: block for block in client.list_blocks(page.doc_id)}
    table = after.get(table_id) or {}
    cells = (table.get("table") or {}).get("cells") or []
    columns = len(parsed.rows[0])
    if len(cells) < len(parsed.rows) * columns:
        raise PublishError(
            "table %s has %d cells after adding rows, expected %d"
            % (table_id, len(cells), len(parsed.rows) * columns))
    created = {}
    for row_index in range(old_rows, len(parsed.rows)):
        for column_index, text in enumerate(parsed.rows[row_index]):
            cell_id = cells[row_index * columns + column_index]
            created.update(_fill_cell(client, page.doc_id, cell_id, text, after))
    return created


def _replace_image(client, doc_id, item, parsed, dry_run=False):
    """Make the image block hold the local bytes; True when they differ."""
    data = _local_bytes(parsed.target)
    if item.get("token"):
        try:
            if _sha(client.download_media(item["token"])) == _sha(data):
                return False
        except Exception:  # a token we cannot read is treated as changed
            pass
    if dry_run:
        return True
    token = client.upload_media(
        os.path.basename(parsed.target), data,
        parent_type="docx_image", parent_node=item["block_id"])
    client.patch_block(doc_id, item["block_id"],
                       {"replace_image": {"token": token}})
    return True


def _replace_file(client, doc_id, item, parsed, dry_run=False, current_name=None):
    """Make the file block hold the local bytes and name; True when either moved.

    A file block is named after the upload it holds, so renaming a link on the
    page means uploading the same bytes again under the new name.
    """
    data = _local_bytes(parsed.target)
    renamed = current_name is not None and current_name != parsed.name
    if item.get("token") and not renamed:
        try:
            if _sha(client.download_media(item["token"])) == _sha(data):
                return False
        except Exception:
            pass
    inner_id = (item["block"].get("children") or [None])[0]
    if not inner_id:
        raise PublishError("file block %s has no inner block" % item["block_id"])
    if dry_run:
        return True
    token = client.upload_media(
        parsed.name, data,
        parent_type="docx_file", parent_node=inner_id,
        extra={"drive_route_token": doc_id})
    client.patch_block(doc_id, inner_id, {"replace_file": {"token": token}})
    return True


def _image_dimensions(data):
    """Intrinsic (width, height) for PNG, GIF or JPEG data, or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return (int.from_bytes(data[16:20], "big"),
                int.from_bytes(data[20:24], "big"))
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return (int.from_bytes(data[6:8], "little"),
                int.from_bytes(data[8:10], "little"))
    if data[:2] == b"\xff\xd8":
        index = 2
        while index + 9 < len(data):
            if data[index] != 0xFF:
                index += 1
                continue
            marker = data[index + 1]
            if marker in (0xD8, 0xD9):
                index += 2
                continue
            length = int.from_bytes(data[index + 2:index + 4], "big")
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return (int.from_bytes(data[index + 7:index + 9], "big"),
                        int.from_bytes(data[index + 5:index + 7], "big"))
            if length < 2:
                break
            index += 2 + length
    return None


def _image_size(data, max_width=720):
    """Display size for a new image, capped like the images already in the docs."""
    dimensions = _image_dimensions(data)
    if not dimensions:
        return None
    width, height = dimensions
    if width <= 0 or height <= 0:
        return None
    if width > max_width:
        height = max(1, round(height * max_width / width))
        width = max_width
    return width, height


def _created_id(created):
    if not created or not created[0].get("block_id"):
        raise PublishError("Feishu did not return the block it created")
    return created[0]["block_id"]


def _inner_file_id(created, view_id, client, doc_id):
    """The file block inside a newly created file view block."""
    for block in created:
        if block.get("block_type") == FILE and block.get("block_id"):
            return block["block_id"]
    view = next((block for block in created
                 if block.get("block_id") == view_id), None)
    if view and view.get("children"):
        return view["children"][0]
    # Some responses only carry the view block; read the document to find the
    # inner file block the API created with it.
    by_id = {block["block_id"]: block for block in client.list_blocks(doc_id)}
    view = by_id.get(view_id) or {}
    for child_id in view.get("children") or []:
        if by_id.get(child_id, {}).get("block_type") == FILE:
            return child_id
    return ""


def _create_media(client, doc_id, block, parent, position, max_width=720):
    """Create an image or file block at `position`, upload its bytes, bind it.

    Media cannot be created by the children API in one call: the block exists
    first, then the bytes are uploaded against it and bound with replace_*.
    """
    data = _local_bytes(block.target)
    if block.kind == "file":
        response = client.create_children(
            doc_id, parent, [{"block_type": FILE, "file": {}}], position)
        created = response.get("children") or []
        view_id = _created_id(created)
        inner_id = _inner_file_id(created, view_id, client, doc_id)
        if not inner_id:
            raise PublishError(
                "new file block %s has no inner file block" % view_id)
        token = client.upload_media(
            block.name or os.path.basename(block.target), data,
            parent_type="docx_file", parent_node=inner_id,
            extra={"drive_route_token": doc_id})
        client.patch_block(doc_id, inner_id, {"replace_file": {"token": token}})
        return view_id

    response = client.create_children(
        doc_id, parent, [{"block_type": IMAGE, "image": {}}], position)
    created = response.get("children") or []
    image_id = _created_id(created)
    token = client.upload_media(
        os.path.basename(block.target), data,
        parent_type="docx_image", parent_node=image_id,
        extra={"drive_route_token": doc_id})
    patch = {"token": token, "align": CENTER}
    if block.width and block.height:
        patch["width"], patch["height"] = block.width, block.height
    else:
        size = _image_size(data, max_width)
        if size:
            patch["width"], patch["height"] = size
    client.patch_block(doc_id, image_id, {"replace_image": patch})
    return image_id


def _table_property(block):
    """The `table.property` payload for a parsed table.

    Widths and the header row come from the page's `table_layout` front matter,
    so an English page can carry the same column widths as its Chinese twin.
    """
    rows, columns = _table_shape(block)
    prop = {"row_size": min(rows, TABLE_CREATE_ROWS), "column_size": columns}
    if block.column_width:
        prop["column_width"] = list(block.column_width)
    if block.header_row:
        prop["header_row"] = True
    return prop


def _table_shape(block):
    """(row count, column count) of a parsed table, refusing ragged rows."""
    rows = block.rows
    if not rows or not rows[0]:
        raise PublishError("table has no cells")
    columns = len(rows[0])
    for index, row in enumerate(rows):
        if len(row) != columns:
            raise PublishError(
                "table row %d has %d cells but row 0 has %d"
                % (index, len(row), columns))
    return len(rows), columns


def _create_table(client, doc_id, block, parent, position):
    """Create a table block, fill its cells, and return its id.

    The children API builds the table and its empty cells in one call; every
    cell starts with one empty paragraph, which `_fill_cell` reuses. Only nine
    rows fit in that call, so the rest are appended before anything is written.
    """
    rows, columns = _table_shape(block)
    data = client.create_children(doc_id, parent,
                                  [block_payload(block, 0)], position)
    created = data.get("children") or []
    table_id = _created_id(created)
    for row_index in range(min(rows, TABLE_CREATE_ROWS), rows):
        client.insert_table_row(doc_id, table_id, row_index)

    by_id = {item["block_id"]: item for item in client.list_blocks(doc_id)}
    table = by_id.get(table_id) or {}
    cells = (table.get("table") or {}).get("cells") or []
    if len(cells) < rows * columns:
        raise PublishError(
            "table %s has %d cells after creation, expected %d"
            % (table_id, len(cells), rows * columns))
    created_media = {}
    for row_index, row in enumerate(block.rows):
        for column_index, text in enumerate(row):
            cell_id = cells[row_index * columns + column_index]
            created_media.update(_fill_cell(client, doc_id, cell_id, text, by_id))
    return table_id, created_media


def block_payload(block, shift):
    """Feishu children payload for one parsed block.

    Media are not creatable through the children API in one call, so they raise
    instead of producing a half-configured block. A table is created together
    with its empty cells by that same call; `_create_table` fills them after.
    """
    if block.kind == "heading":
        # The page title is `#`, so a Markdown `##` section is Feishu heading1;
        # `describe` maps the block type back the same way.
        level = block.level - shift - 1
        if not 1 <= level <= 6:
            raise PublishError("heading level %s does not fit this page" % block.level)
        return {"block_type": 2 + level,
                "heading%d" % level: {"elements": parse_inline(block.text)}}
    if block.kind == "paragraph":
        return {"block_type": TEXT, "text": {"elements": parse_inline(block.text)}}
    if block.kind == "bullet":
        return {"block_type": BULLET, "bullet": {"elements": parse_inline(block.text)}}
    if block.kind == "ordered":
        return {"block_type": ORDERED, "ordered": {"elements": parse_inline(block.text)}}
    if block.kind == "quote":
        return {"block_type": QUOTE, "quote": {"elements": parse_inline(block.text)}}
    if block.kind == "code":
        language = LANGUAGE_IDS.get(block.language, 1)
        return {"block_type": CODE,
                "code": {"elements": parse_inline(block.text),
                         "style": {"language": language}}}
    if block.kind == "divider":
        return {"block_type": DIVIDER, "divider": {}}
    if block.kind == "table":
        rows, columns = _table_shape(block)
        return {"block_type": TABLE, "table": {"property": _table_property(block)}}
    raise PublishError(
        "cannot insert a %s block; add it in Feishu and re-run the export"
        % block.kind)


def _insert_position(existing, index, state, root_id):
    """Where a block that precedes `existing[index]` belongs now."""
    if index < len(existing):
        anchor = existing[index]
        if not anchor["addressable"]:
            raise PublishError(
                "block %s is nested (grid or cell); insert next to it by hand"
                % anchor["block_id"])
        siblings = state[anchor["parent"]]
        return anchor["parent"], siblings.index(anchor["block_id"])
    return root_id, len(state[root_id])


def _execute(client, page, page_key, actions, existing, by_id, root_id):
    state = {block["block_id"]: list(block.get("children") or [])
             for block in by_id.values()}
    state.setdefault(root_id, [])
    created_media = {}

    for action in actions:
        if action["action"] == "patch_text":
            item = existing[action["index"]]
            _patch_text(client, page.doc_id, item, page.blocks[action["parsed"]],
                        by_id)
        elif action["action"] == "patch_table":
            item = existing[action["index"]]
            _patch_table(client, page.doc_id, item, page.blocks[action["parsed"]],
                         by_id)
        elif action["action"] == "extend_table":
            created_media.update(_extend_table(client, page, action, existing,
                                               by_id))
        elif action["action"] in ("ensure_image", "replace_image"):
            _replace_image(client, page.doc_id, existing[action["index"]],
                           page.blocks[action["parsed"]])
        elif action["action"] in ("ensure_file", "replace_file"):
            _replace_file(client, page.doc_id, existing[action["index"]],
                          page.blocks[action["parsed"]])

    # Inserts go in before the deletes so a replaced block still anchors them.
    groups = {}
    for action in actions:
        if action["action"] == "insert":
            groups.setdefault(action["index"], []).append(action["parsed"])
    for index in sorted(groups, reverse=True):
        previous = None
        for offset, parsed_index in enumerate(groups[index]):
            if previous is None:
                parent, position = _insert_position(existing, index, state, root_id)
            else:
                parent = existing[index]["parent"] if index < len(existing) else root_id
                position = state[parent].index(previous) + 1
            block = page.blocks[parsed_index]
            if block.kind in ("image", "file"):
                created_id = _create_media(client, page.doc_id, block, parent,
                                           position)
            elif block.kind == "table":
                created_id, table_media = _create_table(
                    client, page.doc_id, block, parent, position)
                created_media.update(table_media)
            else:
                payload = block_payload(block, page.heading_shift)
                data = client.create_children(page.doc_id, parent, [payload],
                                              position)
                created = data.get("children") or []
                created_id = created[0]["block_id"] if created else None
            if created_id:
                previous = created_id
                state[parent].insert(position, created_id)

    for action in sorted(
            (a for a in actions if a["action"] == "delete"),
            key=lambda a: a["index"], reverse=True):
        item = existing[action["index"]]
        parent = item["parent"]
        siblings = state.setdefault(parent, [])
        if item["block_id"] not in siblings:
            raise PublishError("cannot locate %s under %s"
                               % (item["block_id"], parent))
        position = siblings.index(item["block_id"])
        client.delete_children(page.doc_id, parent, position, position + 1)
        del siblings[position]

    # Tables created by this publish already carry their widths; the ones that
    # were already in Feishu get their property patched in place, so the cells
    # and their comments survive.
    for action in actions:
        if action["action"] not in ("keep", "patch_table", "extend_table"):
            continue
        block = page.blocks[action["parsed"]]
        if block.kind != "table":
            continue
        item = existing[action["index"]]
        if _table_property_mismatch(block, item["block"]):
            _sync_table_property(client, page.doc_id, item, block)

    # An image replaced in place keeps the size it was first created with, so a
    # page that declares one gets it here, the same way a table gets its widths.
    for action in actions:
        if action["action"] not in ("keep", "ensure_image", "replace_image"):
            continue
        block = page.blocks[action["parsed"]]
        if block.kind != "image":
            continue
        item = existing[action["index"]]
        if _image_size_mismatch(block, item["block"]):
            _sync_image_size(client, page.doc_id, item, block)

    return created_media


def _page_files(page):
    """Every file link on the page, in the order Feishu lists its blocks.

    A link on a line of its own is a file block; one in a table cell is a file
    block inside that cell. Both appear in the flat block list in reading order.
    """
    files = []
    for block in page.blocks:
        if block.kind == "file":
            files.append(block)
        elif block.kind == "table":
            for row in block.rows:
                for cell in row:
                    for piece in cell.split("<br>"):
                        match = FILE_RE.match(piece.strip())
                        if match:
                            files.append(Block("file", name=match.group(1),
                                               target=match.group(2)))
    return files


def sync_media(client, doc_id, blocks, by_id, page_key, skip=(), dry_run=False,
               page_files=None):
    """Re-upload every image and file whose bytes no longer match `files/`.

    Media inside table cells is not a top-level block, so the reconciler cannot
    see it. This pass covers the whole document and keeps those copies current.

    A file block is named after the upload it holds, and the reconciler cannot
    see the ones in cells. Passing the page's file blocks, in document order,
    lets this pass take the name from the page instead, so renaming a link
    re-uploads it under the new name rather than looking for the old copy.
    """
    live_files = [block for block in blocks if block["block_type"] == FILE_VIEW]
    named = {}
    if page_files and len(page_files) == len(live_files):
        named = {block["block_id"]: parsed
                 for block, parsed in zip(live_files, page_files)}
    changed = 0
    for block in blocks:
        if block["block_id"] in skip:
            continue
        kind = block["block_type"]
        if kind == IMAGE:
            target = _asset_path(page_key, block["block_id"])
            if not target:
                continue
            item = {"block_id": block["block_id"], "block": block,
                    "token": block["image"].get("token", "")}
            if _replace_image(client, doc_id, item, Block("image", target=target),
                              dry_run):
                changed += 1
        elif kind == FILE_VIEW:
            name = _file_name(block, by_id)
            parsed = named.get(block["block_id"])
            if parsed is None:
                parsed = Block("file", name=name, target="files/%s" % name)
            if not os.path.isfile(os.path.join(ROOT, parsed.target)):
                raise PublishError(
                    "file block %s is named %s but %s is not a local copy; "
                    "add it to files.yaml and run scripts/sync_files.py"
                    % (block["block_id"], name, parsed.target))
            item = {"block_id": block["block_id"], "block": block,
                    "token": _file_token(block, by_id)}
            if _replace_file(client, doc_id, item, parsed, dry_run,
                             current_name=name):
                changed += 1
    return changed


def _center_text(client, doc_id, block, dry_run=False):
    """Center one text block; False when it is already centered."""
    style = (block.get("text") or {}).get("style") or {}
    if style.get("align") == CENTER:
        return False
    if not dry_run:
        client.patch_block(doc_id, block["block_id"], {
            "update_text_style": {"style": {"align": CENTER}, "fields": [1]}})
    return True


def _center_image(client, doc_id, block, dry_run=False):
    """Center one image block; False when it is already centered."""
    image = block.get("image") or {}
    token = image.get("token")
    if image.get("align") == CENTER or not token:
        return False
    if not dry_run:
        # Width and height are left out, so the size stays as it is.
        client.patch_block(doc_id, block["block_id"],
                           {"replace_image": {"token": token,
                                              "align": CENTER}})
    return True


def center_content(client, doc_id, blocks, dry_run=False):
    """Center every table cell's text and every image, as the Chinese pages are.

    The docx block model has no vertical alignment, so a cell's content can
    only be centered horizontally through the API. Returns the number of blocks
    that needed changing.
    """
    by_id = {block["block_id"]: block for block in blocks}
    cell_text = set()
    for block in blocks:
        if block.get("block_type") != TABLE:
            continue
        for cell_id in (block.get("table") or {}).get("cells") or []:
            for child_id in (by_id.get(cell_id) or {}).get("children") or []:
                if by_id.get(child_id, {}).get("block_type") == TEXT:
                    cell_text.add(child_id)
    changed = 0
    for block in blocks:
        if block.get("block_type") == IMAGE:
            changed += _center_image(client, doc_id, block, dry_run)
        elif block["block_id"] in cell_text:
            changed += _center_text(client, doc_id, block, dry_run)
    return changed


def _remaining(actions):
    return [action for action in actions
            if action["action"] not in ("keep", "ensure_image", "ensure_file")]


def _table_property_leftover(page, existing):
    """Tables whose live width or header row still differs from the page."""
    parsed = [block for block in page.blocks if block.kind == "table"]
    live = [item for item in existing if item["kind"] == "table"]
    if len(parsed) != len(live):
        # A missing or extra table is already a structural difference.
        return []
    leftover = []
    for block, item in zip(parsed, live):
        if not _table_property_mismatch(block, item["block"]):
            continue
        prop = (item["block"].get("table") or {}).get("property") or {}
        leftover.append({
            "action": "patch_table_property",
            "block_id": item["block_id"],
            "message": "table %s has widths %s (header %s), page wants %s "
                       "(header %s)" % (
                           item["block_id"], prop.get("column_width"),
                           bool(prop.get("header_row")), block.column_width,
                           block.header_row),
        })
    return leftover


def _image_size_leftover(page, existing):
    """Images displayed at a size other than the one the page declares."""
    parsed = [block for block in page.blocks if block.kind == "image"]
    live = [item for item in existing if item["kind"] == "image"]
    if len(parsed) != len(live):
        # A missing or extra image is already a structural difference.
        return []
    leftover = []
    for block, item in zip(parsed, live):
        if not _image_size_mismatch(block, item["block"]):
            continue
        image = item["block"].get("image") or {}
        leftover.append({
            "action": "patch_image_size",
            "block_id": item["block_id"],
            "message": "image %s is %sx%s, page wants %dx%d" % (
                item["block_id"], image.get("width"), image.get("height"),
                block.width, block.height),
        })
    return leftover


def publish_page(client, page_key, page, dry_run=False, verify=True):
    blocks = client.list_blocks(page.doc_id)
    existing, by_id = _describe_page(blocks, page, page_key)
    actions = plan(page.blocks, existing)

    errors = [action for action in actions if action["action"] == "error"]
    if errors:
        raise PublishError("\n".join(action["message"] for action in errors))

    summary = {}
    for action in actions:
        summary[action["action"]] = summary.get(action["action"], 0) + 1
    print("%s: %s" % (page_key, json.dumps(summary, sort_keys=True, ensure_ascii=False)))

    covered = {existing[action["index"]]["block_id"] for action in actions
               if action["action"] in ("ensure_image", "replace_image",
                                       "ensure_file", "replace_file")}

    page_files = _page_files(page)

    if dry_run:
        changed = sync_media(client, page.doc_id, blocks, by_id, page_key,
                             dry_run=True, page_files=page_files)
        print("%s: %d media file(s) would change" % (page_key, changed))
        print("%s: %d table(s) would change width or header"
              % (page_key, len(_table_property_leftover(page, existing))))
        print("%s: %d image(s) would change size"
              % (page_key, len(_image_size_leftover(page, existing))))
        print("%s: %d block(s) would be centered"
              % (page_key, center_content(client, page.doc_id, blocks,
                                          dry_run=True)))
        return 0

    root_id = next(block["block_id"] for block in blocks if block["block_type"] == 1)
    created_media = _execute(client, page, page_key, actions, existing, by_id,
                             root_id)
    changed = sync_media(client, page.doc_id, blocks, by_id, page_key, covered,
                         page_files=page_files)
    print("%s: %d media file(s) updated" % (page_key, changed))

    after = client.list_blocks(page.doc_id)
    print("%s: %d block(s) centered"
          % (page_key, center_content(client, page.doc_id, after)))

    if not verify:
        return 0

    final_existing, _ = _describe_page(after, page, page_key, created_media)
    left = _remaining(plan(page.blocks, final_existing))
    left += _table_property_leftover(page, final_existing)
    left += _image_size_leftover(page, final_existing)
    if left:
        print("%s: %d change(s) still pending after publish" % (page_key, len(left)))
        for action in left[:10]:
            print("  %s" % json.dumps(action, sort_keys=True, ensure_ascii=False))
        return 1
    print("%s: verified, document matches the page" % page_key)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page", action="append", help="page key; repeatable")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the planned actions, write nothing")
    parser.add_argument("--no-verify", action="store_true",
                        help="skip the read-back check")
    args = parser.parse_args(argv)

    from export import load_pages

    pages = load_pages()
    if args.page:
        wanted = set(args.page)
        pages = [page for page in pages if page["key"] in wanted]
        missing = wanted - {page["key"] for page in pages}
        if missing:
            raise SystemExit("unknown page key: %s" % ", ".join(sorted(missing)))

    client = FeishuClient()
    failures = 0
    for page_meta in pages:
        key = page_meta["key"]
        path = os.path.join(ROOT, page_meta["file"])
        with open(path, encoding="utf-8") as handle:
            page = parse_page(handle.read())
        if not page.doc_id:
            page.doc_id = page_meta["doc_id"]
        try:
            failures += publish_page(client, key, page, dry_run=args.dry_run,
                                     verify=not args.no_verify)
        except PublishError as exc:
            print("%s: %s" % (key, exc))
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
