#!/usr/bin/env python3
"""Export the Feishu pages listed in feishu_docs.yaml into this repository.

For every page this writes:

    pages/<key>.md               Markdown source, front matter binds it to the doc
    .feishu/blocks/<key>.json    block IDs in document order, for in-place publish
    assets/images/<key>/...      images referenced by the page

The export never writes to Feishu. Run it after a manual edit in Feishu to pull
the page back into the repository, then review the diff before committing.

Usage:
    python3 scripts/export.py [--page KEY ...] [--dry-run]
"""

import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from markdown_render import (  # noqa: E402
    HEADING_LEVELS,
    IMAGE,
    TABLE,
    Renderer,
    heading_title,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_MAGIC = [
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpg"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
    (b"BM", "bmp"),
]


def load_pages(path=os.path.join(ROOT, "feishu_docs.yaml")):
    import yaml

    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)["pages"]


def image_extension(data):
    for magic, extension in IMAGE_MAGIC:
        if data.startswith(magic):
            return extension
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return "bin"


def relative(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def heading_shift(blocks):
    """Shift headings so the page's top section lands on `##`.

    Feishu pages do not all start at heading1. Without the shift, a page whose
    sections are heading2 would render `###` right under the `#` title and break
    the one-level-at-a-time rule. The shift is recorded in the front matter so the
    publisher can map the levels back.
    """
    levels = [HEADING_LEVELS[b["block_type"]] for b in blocks if b["block_type"] in HEADING_LEVELS]
    if not levels:
        return 0
    return 2 - min(levels)


def table_layout(blocks):
    """Front matter value recording every table's column widths and header row.

    One spec per table, separated by `;`; each lists the pixel widths and ends
    with `header` when the first row is a header row. The publisher uses it to
    give a translated page the same table layout as its original.
    """
    specs = []
    for block in blocks:
        if block["block_type"] != TABLE:
            continue
        prop = (block.get("table") or {}).get("property") or {}
        widths = prop.get("column_width") or []
        if not widths:
            return ""
        spec = ",".join(str(width) for width in widths)
        if prop.get("header_row"):
            spec += ",header"
        specs.append(spec)
    return "; ".join(specs)


def image_layout(blocks):
    """Front matter value recording every page-level image's display size.

    One `WIDTHxHEIGHT` spec per image, separated by `;`. The publisher uses it
    to give a translated page the same image sizes as its original, which the
    translated image would otherwise lose.

    An image inside a table cell is not a block of its own on the page: it is a
    piece of the cell's markup, so the parser and the publisher never give it a
    size. Counting it here would make the entry count disagree with the page.
    """
    cell_ids = set()
    for block in blocks:
        if block["block_type"] == TABLE:
            cell_ids.update((block.get("table") or {}).get("cells") or [])
    specs = []
    for block in blocks:
        if block["block_type"] != IMAGE or block.get("parent_id") in cell_ids:
            continue
        image = block.get("image") or {}
        width, height = image.get("width"), image.get("height")
        if not width or not height:
            return ""
        specs.append("%dx%d" % (width, height))
    return "; ".join(specs)


def front_matter(page, shift=0, layout="", images=""):
    lines = [
        "---",
        "title: %s" % page["title"],
        "doc_id: %s" % page["doc_id"],
    ]
    if page.get("wiki_node"):
        lines.append("wiki_node: %s" % page["wiki_node"])
    lines.append("heading_shift: %d" % shift)
    if layout:
        lines.append("table_layout: %s" % layout)
    if images:
        lines.append("image_layout: %s" % images)
    lines.append("---")
    return "\n".join(lines)


def export_page(client, page):
    blocks = client.list_blocks(page["doc_id"])
    root = next((block for block in blocks if block["block_type"] == 1), None)
    if root is None:
        raise SystemExit("%s: no page root block" % page["key"])

    image_dir = os.path.join(ROOT, "assets", "images", page["key"])
    image_paths = {}

    def download_image(block):
        token = block["image"]["token"]
        if token in image_paths:
            return image_paths[token]
        data = client.download_media(token)
        os.makedirs(image_dir, exist_ok=True)
        name = "%s.%s" % (block["block_id"], image_extension(data))
        path = os.path.join(image_dir, name)
        with open(path, "wb") as handle:
            handle.write(data)
        link = relative(path)
        image_paths[token] = link
        return link

    def file_link(block, name):
        return "files/%s" % name

    shift = heading_shift(blocks)
    renderer = Renderer(blocks, download_image, file_link, heading_shift=shift)
    body = renderer.render(root["block_id"])
    markdown = "%s\n\n%s\n\n%s\n" % (
        front_matter(page, shift, table_layout(blocks), image_layout(blocks)),
        heading_title(page["title"]),
        body,
    )

    page_path = os.path.join(ROOT, page["file"])
    os.makedirs(os.path.dirname(page_path), exist_ok=True)
    with open(page_path, "w", encoding="utf-8") as handle:
        handle.write(markdown)

    block_map = {
        "doc_id": page["doc_id"],
        "wiki_node": page.get("wiki_node"),
        "heading_shift": shift,
        "blocks": [
            {
                "index": index,
                "block_id": block_id,
                "block_type": block_type,
            }
            for index, (block_id, block_type) in enumerate(renderer.blocks)
        ],
    }
    map_path = os.path.join(ROOT, ".feishu", "blocks", "%s.json" % page["key"])
    os.makedirs(os.path.dirname(map_path), exist_ok=True)
    with open(map_path, "w", encoding="utf-8") as handle:
        json.dump(block_map, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    return {
        "key": page["key"],
        "blocks": len(blocks),
        "map_blocks": len(renderer.blocks),
        "images": len(image_paths),
        "sha": hashlib.sha256(markdown.encode("utf-8")).hexdigest()[:12],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page", action="append", help="page key; repeatable")
    parser.add_argument("--dry-run", action="store_true", help="do not write files")
    args = parser.parse_args(argv)

    pages = load_pages()
    if args.page:
        wanted = set(args.page)
        pages = [page for page in pages if page["key"] in wanted]
        missing = wanted - {page["key"] for page in pages}
        if missing:
            raise SystemExit("unknown page key: %s" % ", ".join(sorted(missing)))

    if args.dry_run:
        for page in pages:
            print("%s -> %s (%s)" % (page["key"], page["file"], page["doc_id"]))
        return 0

    from feishu_client import FeishuClient

    client = FeishuClient()
    for page in pages:
        result = export_page(client, page)
        print(
            "%(key)s: %(blocks)s blocks, %(map_blocks)s in the map, "
            "%(images)s images, %(sha)s" % result
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
