"""Offline tests for the block description and payload building."""

import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import publish  # noqa: E402
from markdown_parse import Block  # noqa: E402
from publish import PublishError, block_payload, describe, sync_media  # noqa: E402


def text_block(block_id, content, parent="root", children=None, block_type=2):
    return {
        "block_id": block_id,
        "block_type": block_type,
        "parent_id": parent,
        "children": children or [],
        "text": {"elements": [{"text_run": {"content": content,
                                           "text_element_style": {}}}]},
    }


class DescribeTest(unittest.TestCase):
    def test_empty_paragraphs_are_not_part_of_the_page(self):
        root = {"block_id": "root", "block_type": 1, "children": ["a", "empty", "b"]}
        blocks = [root, text_block("a", "第一段。"), text_block("empty", ""),
                  text_block("b", "第二段。")]
        entries, _ = describe(blocks, "root", 0, "page")
        self.assertEqual([entry["text"] for entry in entries],
                         ["第一段。", "第二段。"])

    def test_file_view_is_named_after_its_inner_file(self):
        root = {"block_id": "root", "block_type": 1, "children": ["view"]}
        view = {"block_id": "view", "block_type": 33, "parent_id": "root",
                "children": ["file"], "view": {"view_type": 1}}
        inner = {"block_id": "file", "block_type": 23, "parent_id": "view",
                 "file": {"name": "手册.pdf", "token": "tok"}}
        entries, _ = describe([root, view, inner], "root", 0, "page")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["kind"], "file")
        self.assertEqual(entries[0]["name"], "手册.pdf")
        self.assertEqual(entries[0]["target"], "files/手册.pdf")

    def test_callout_reads_as_a_quote(self):
        root = {"block_id": "root", "block_type": 1, "children": ["callout"]}
        callout = {"block_id": "callout", "block_type": 19, "parent_id": "root",
                   "children": ["c1", "c2"], "callout": {"emoji_id": "bulb"}}
        blocks = [root, callout, text_block("c1", "第一行", "callout"),
                  text_block("c2", "第二行", "callout")]
        entries, _ = describe(blocks, "root", 0, "page")
        self.assertEqual(entries[0]["kind"], "quote")
        self.assertEqual(entries[0]["text"], "第一行\n\n第二行")

    def test_heading_level_includes_the_shift(self):
        root = {"block_id": "root", "block_type": 1, "children": ["h"]}
        heading = {"block_id": "h", "block_type": 4, "parent_id": "root",
                   "heading2": {"elements": [{"text_run": {"content": "一节"}}]}}
        entries, _ = describe([root, heading], "root", -1, "page")
        self.assertEqual((entries[0]["kind"], entries[0]["level"]),
                         ("heading", 2))


class PayloadTest(unittest.TestCase):
    def test_heading_respects_the_shift(self):
        payload = block_payload(Block("heading", text="标题", level=2), 0)
        self.assertEqual(payload["block_type"], 4)
        self.assertIn("heading2", payload)

    def test_paragraph(self):
        payload = block_payload(Block("paragraph", text="正文。"), 0)
        self.assertEqual(payload["block_type"], 2)
        self.assertEqual(
            payload["text"]["elements"][0]["text_run"]["content"], "正文。")

    def test_code_keeps_its_language(self):
        payload = block_payload(Block("code", text="ls", language="bash"), 0)
        self.assertEqual(payload["block_type"], 14)
        self.assertEqual(payload["code"]["style"]["language"], 7)

    def test_divider(self):
        self.assertEqual(block_payload(Block("divider"), 0), {"block_type": 22})

    def test_media_insertion_is_refused(self):
        with self.assertRaises(PublishError):
            block_payload(Block("image", target="assets/a.png"), 0)

    def test_heading_level_below_one_is_refused(self):
        with self.assertRaises(PublishError):
            block_payload(Block("heading", text="x", level=1), 1)


class FakeClient:
    def __init__(self, remote):
        self.remote = remote
        self.uploads = []
        self.patched = []

    def download_media(self, token):
        return self.remote

    def upload_media(self, name, data, parent_type, parent_node, extra=None):
        self.uploads.append((name, parent_type, parent_node))
        return "new-token"

    def patch_block(self, document_id, block_id, body):
        self.patched.append((block_id, body))


MEDIA_BLOCKS = [
    {"block_id": "img", "block_type": 27, "image": {"token": "t1"}},
    {"block_id": "view", "block_type": 33, "children": ["inner"],
     "view": {"view_type": 1}},
    {"block_id": "inner", "block_type": 23,
     "file": {"name": "a.pdf", "token": "t2"}},
]


class SyncMediaTest(unittest.TestCase):
    def run_sync(self, remote):
        client = FakeClient(remote)
        by_id = {block["block_id"]: block for block in MEDIA_BLOCKS}
        with mock.patch.object(publish, "_asset_path", return_value="assets/a.png"), \
                mock.patch.object(publish, "_local_bytes", return_value=b"local"), \
                mock.patch.object(publish.os.path, "isfile", return_value=True):
            changed = sync_media(client, "doc", MEDIA_BLOCKS, by_id, "page")
        return changed, client

    def test_matching_bytes_upload_nothing(self):
        # _local_bytes returns b"local", so hand the same bytes back.
        changed, client = self.run_sync(b"local")
        self.assertEqual(changed, 0)
        self.assertEqual(client.uploads, [])

    def test_changed_bytes_replace_both_media_kinds(self):
        changed, client = self.run_sync(b"stale")
        self.assertEqual(changed, 2)
        self.assertEqual({upload[1] for upload in client.uploads},
                         {"docx_image", "docx_file"})
        self.assertEqual(client.patched, [
            ("img", {"replace_image": {"token": "new-token"}}),
            ("inner", {"replace_file": {"token": "new-token"}}),
        ])

    def test_dry_run_reports_without_writing(self):
        client = FakeClient(b"stale")
        by_id = {block["block_id"]: block for block in MEDIA_BLOCKS}
        with mock.patch.object(publish, "_asset_path", return_value="assets/a.png"), \
                mock.patch.object(publish, "_local_bytes", return_value=b"local"), \
                mock.patch.object(publish.os.path, "isfile", return_value=True):
            changed = sync_media(client, "doc", MEDIA_BLOCKS, by_id, "page",
                                 dry_run=True)
        self.assertEqual(changed, 2)
        self.assertEqual(client.uploads, [])

    def test_a_file_without_a_local_copy_is_an_error(self):
        client = FakeClient(b"stale")
        by_id = {block["block_id"]: block for block in MEDIA_BLOCKS}
        with mock.patch.object(publish, "_asset_path", return_value="assets/a.png"), \
                mock.patch.object(publish.os.path, "isfile", return_value=False):
            with self.assertRaises(PublishError):
                sync_media(client, "doc", MEDIA_BLOCKS, by_id, "page")


class ExecuteTest(unittest.TestCase):
    def test_a_block_without_children_does_not_crash(self):
        root = {"block_id": "root", "block_type": 1, "children": None}
        page = types.SimpleNamespace(doc_id="doc", blocks=[], heading_shift=0)
        publish._execute(FakeClient(b""), page, "page", [], [], {"root": root},
                         "root")

    def test_a_ragged_table_row_is_refused(self):
        item = {"block": {"table": {"property": {"column_size": 2},
                                     "cells": ["c1", "c2", "c3"]}}}
        by_id = {cell: {"block_type": 32, "children": []}
                 for cell in ("c1", "c2", "c3")}
        parsed = Block("table", rows=[["only one"]])
        with self.assertRaises(PublishError):
            publish._patch_table(FakeClient(b""), "doc", item, parsed, by_id)

    def test_a_cell_with_an_image_patches_only_its_text(self):
        item = {"block": {"table": {"property": {"column_size": 1},
                                     "cells": ["c1"]}}}
        by_id = {
            "c1": {"block_type": 32, "children": ["img", "t1", "t2"]},
            "img": {"block_type": 27},
            "t1": {"block_type": 2},
            "t2": {"block_type": 2},
        }
        parsed = Block("table", rows=[[
            "![image](assets/images/index/a.png)<br>**机械臂**<br>"
            "[进入机械臂相关文档](https://example.com)"]])
        client = FakeClient(b"")
        publish._patch_table(client, "doc", item, parsed, by_id)
        self.assertEqual([patched[0] for patched in client.patched],
                         ["t1", "t2"])

    def test_a_cell_with_a_missing_text_block_is_refused(self):
        item = {"block": {"table": {"property": {"column_size": 1},
                                     "cells": ["c1"]}}}
        by_id = {"c1": {"block_type": 32, "children": ["t1"]},
                 "t1": {"block_type": 2}}
        parsed = Block("table", rows=[["第一行<br>第二行"]])
        with self.assertRaises(PublishError):
            publish._patch_table(FakeClient(b""), "doc", item, parsed, by_id)


if __name__ == "__main__":
    unittest.main()
