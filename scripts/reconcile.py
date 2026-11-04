"""Decide what has to change in a Feishu document to match a parsed Markdown page.

Pure functions only: the publisher feeds in the parsed blocks and a description of
the blocks already in the document, and gets back a list of actions. Keeping the
decision out of the network layer is what lets the tests cover it offline.

Existing blocks carry an `original` payload that the publisher attaches; the
reconciler only looks at `kind` and `text`.
"""

import difflib
import re

TEXT_KINDS = {"paragraph", "heading", "bullet", "ordered", "code", "quote"}

IMAGE_TARGET_RE = re.compile(r"!\[image\]\([^)]*\)")


def _get(block, key, default=None):
    """Read a field from a parsed `Block` or from an existing-block dict."""
    if isinstance(block, dict):
        return block.get(key, default)
    return getattr(block, key, default)


def _signature(block):
    kind = _get(block, "kind")
    if kind == "image":
        return ("image",)
    if kind == "file":
        return ("file", _get(block, "name", ""))
    if kind == "table":
        rows = _get(block, "rows") or []
        columns = len(rows[0]) if rows else 0
        # Row count is left out so a table that gained rows still aligns with the
        # table already in the document; `_table_action` decides what to do.
        return ("table", columns)
    if kind == "heading":
        return (kind, _get(block, "level"), _normalize(_get(block, "text", "")))
    return (kind, _normalize(_get(block, "text", "")))


def _normalize(text):
    return " ".join((text or "").split())


def _rows_without_image_targets(block):
    """Cell text with the image paths blanked out.

    An image the publisher created inside a table cell has no exported copy, so
    its description cannot recover the path; the cell is compared without it.
    """
    rows = _get(block, "rows") or []
    return [[IMAGE_TARGET_RE.sub("![image]()", cell) for cell in row]
            for row in rows]


def plan(parsed, existing):
    """Return the actions that turn `existing` into `parsed`.

    Action shapes:
        {"action": "keep"}
        {"action": "patch_text", "index": i, "parsed": j}
        {"action": "patch_table", "index": i, "parsed": j}
        {"action": "extend_table", "index": i, "parsed": j}
        {"action": "replace_image", "index": i, "parsed": j}
        {"action": "replace_file", "index": i, "parsed": j}
        {"action": "insert", "index": i, "parsed": j}
        {"action": "delete", "index": i}
        {"action": "error", "message": ...}
    """
    actions = []
    parsed_signatures = [_signature(block) for block in parsed]
    existing_signatures = [_signature(block) for block in existing]
    matcher = difflib.SequenceMatcher(
        None, existing_signatures, parsed_signatures, autojunk=False
    )

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                actions.append(_same(i1 + offset, j1 + offset, parsed, existing))
        elif tag == "replace" and (i2 - i1) == (j2 - j1):
            for offset in range(i2 - i1):
                actions.append(_replace(i1 + offset, j1 + offset, parsed, existing))
        elif tag == "delete":
            for index in range(i1, i2):
                actions.append({"action": "delete", "index": index})
        elif tag == "insert":
            for offset in range(j2 - j1):
                actions.append({
                    "action": "insert",
                    "index": i1,
                    "parsed": j1 + offset,
                })
        else:
            # Lengths differ: remove the old span, then add the new one in place.
            for index in range(i1, i2):
                actions.append({"action": "delete", "index": index})
            for offset in range(j2 - j1):
                actions.append({
                    "action": "insert",
                    "index": i1,
                    "parsed": j1 + offset,
                })
    return actions


def _same(existing_index, parsed_index, parsed, existing):
    """Blocks with the same signature, which may still differ in content.

    Media signatures ignore the path on purpose: whether an image or file has to
    be re-uploaded is decided by comparing hashes at execution time.
    """
    new_block = parsed[parsed_index]
    old_block = existing[existing_index]
    kind = _get(new_block, "kind")
    if kind == "image":
        return {"action": "ensure_image", "index": existing_index, "parsed": parsed_index}
    if kind == "file":
        return {"action": "ensure_file", "index": existing_index, "parsed": parsed_index}
    if kind == "table":
        if (_rows_without_image_targets(new_block)
                != _rows_without_image_targets(old_block)):
            return _table_action(existing_index, parsed_index, new_block,
                                 old_block)
        return {"action": "keep", "index": existing_index, "parsed": parsed_index}
    return {"action": "keep", "index": existing_index, "parsed": parsed_index}


def _replace(existing_index, parsed_index, parsed, existing):
    new_block = parsed[parsed_index]
    old_block = existing[existing_index]
    new_kind = _get(new_block, "kind")
    old_kind = _get(old_block, "kind")

    if new_kind == "image":
        return {"action": "replace_image", "index": existing_index, "parsed": parsed_index}
    if new_kind == "file":
        if _get(new_block, "name") != _get(old_block, "name"):
            return {
                "action": "error",
                "message": (
                    "%s: renaming a file block (%s -> %s) needs a re-upload; do it in "
                    "the Feishu UI and re-run the export"
                    % (_get(new_block, "name"), _get(old_block, "name"),
                       _get(new_block, "name"))
                ),
            }
        return {"action": "replace_file", "index": existing_index, "parsed": parsed_index}
    if new_kind == "table":
        if old_kind != "table":
            return {
                "action": "error",
                "message": "a table replaced a %s block; rebuild it by hand" % old_kind,
            }
        return _table_action(existing_index, parsed_index, new_block, old_block)
    if new_kind == old_kind and new_kind in TEXT_KINDS:
        if new_kind == "heading" and _get(new_block, "level") != _get(old_block, "level"):
            return {
                "action": "error",
                "message": (
                    "heading level changed (%s -> %s); Feishu headings cannot change "
                    "level in place, so rebuild the block by hand"
                    % (_get(old_block, "level"), _get(new_block, "level"))
                ),
            }
        return {"action": "patch_text", "index": existing_index, "parsed": parsed_index}
    return {
        "action": "error",
        "message": (
            "block %d changes type from %s to %s; that needs a rebuild"
            % (existing_index, old_kind, new_kind)
        ),
    }


def _table_action(existing_index, parsed_index, new_block, old_block):
    old_rows = _get(old_block, "rows") or []
    new_rows = _get(new_block, "rows") or []
    if not new_rows or not old_rows or len(old_rows[0]) != len(new_rows[0]):
        return {"action": "error", "message": "table column count changed; rebuild it"}
    if len(new_rows) < len(old_rows):
        return {
            "action": "error",
            "message": (
                "table row count dropped (%d -> %d); deleting rows needs the Feishu "
                "UI, so edit the table there and re-run the export"
                % (len(old_rows), len(new_rows))
            ),
        }
    if len(new_rows) > len(old_rows):
        return {"action": "extend_table", "index": existing_index,
                "parsed": parsed_index}
    return {"action": "patch_table", "index": existing_index, "parsed": parsed_index}
