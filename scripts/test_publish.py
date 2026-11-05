"""Offline tests for the block description and payload building."""

import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import publish  # noqa: E402
from markdown_parse import Block  # noqa: E402
from publish import (  # noqa: E402
    TABLE_CREATE_ROWS,
    PublishError,
    _table_shape,
    block_payload,
    describe,
    sync_media,
)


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

    def test_a_table_cell_holding_a_file_reads_as_its_link(self):
        root = {"block_id": "root", "block_type": 1, "children": ["table"]}
        table = {"block_id": "table", "block_type": 31, "parent_id": "root",
                 "children": ["c1"],
                 "table": {"property": {"column_size": 1, "row_size": 1},
                           "cells": ["c1"]}}
        cell = {"block_id": "c1", "block_type": 32, "parent_id": "table",
                "children": ["view", "pad"]}
        view = {"block_id": "view", "block_type": 33, "parent_id": "c1",
                "children": ["file"], "view": {"view_type": 1}}
        inner = {"block_id": "file", "block_type": 23, "parent_id": "view",
                 "file": {"name": "手册.pdf", "token": "tok"}}
        pad = text_block("pad", "", parent="c1")
        entries, _ = describe([root, table, cell, view, inner, pad],
                              "root", 0, "page")
        self.assertEqual(entries[0]["rows"], [["📎 [手册.pdf](files/手册.pdf)"]])

    def test_heading_level_includes_the_shift(self):
        root = {"block_id": "root", "block_type": 1, "children": ["h"]}
        heading = {"block_id": "h", "block_type": 4, "parent_id": "root",
                   "heading2": {"elements": [{"text_run": {"content": "一节"}}]}}
        entries, _ = describe([root, heading], "root", -1, "page")
        self.assertEqual((entries[0]["kind"], entries[0]["level"]),
                         ("heading", 2))


class PayloadTest(unittest.TestCase):
    def test_heading_respects_the_shift(self):
        # `##` is Feishu heading1 because `#` is the page title.
        payload = block_payload(Block("heading", text="标题", level=2), 0)
        self.assertEqual(payload["block_type"], 3)
        self.assertIn("heading1", payload)

    def test_heading_payload_survives_the_describe_round_trip(self):
        for shift in (0, -1):
            for level in (2, 3):
                payload = block_payload(Block("heading", text="标题", level=level), shift)
                key = "heading%d" % (payload["block_type"] - 2)
                blocks = [{"block_id": "root", "block_type": 1, "children": ["h"]},
                          {"block_id": "h", "block_type": payload["block_type"],
                           "parent_id": "root",
                           key: {"elements": [{"text_run": {"content": "标题"}}]}}]
                entries, _ = describe(blocks, "root", shift, "page")
                self.assertEqual((entries[0]["kind"], entries[0]["level"]),
                                 ("heading", level))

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
        # An empty object is required: {"block_type": 22} alone is rejected by
        # the API with 1770001 invalid param.
        self.assertEqual(block_payload(Block("divider"), 0),
                         {"block_type": 22, "divider": {}})

    def test_table_carries_its_shape(self):
        block = Block("table", rows=[["a", "b"], ["c", "d"], ["e", "f"]])
        self.assertEqual(
            block_payload(block, 0),
            {"block_type": 31,
             "table": {"property": {"row_size": 3, "column_size": 2}}})

    def test_table_creation_caps_the_rows(self):
        rows = [["a", "b"] for _ in range(12)]
        payload = block_payload(Block("table", rows=rows), 0)
        self.assertEqual(payload["table"]["property"]["row_size"],
                         TABLE_CREATE_ROWS)

    def test_ragged_table_is_refused(self):
        with self.assertRaises(PublishError):
            _table_shape(Block("table", rows=[["a", "b"], ["c"]]))

    def test_table_carries_declared_widths_and_header(self):
        block = Block("table", rows=[["a", "b"], ["c", "d"]],
                      column_width=[240, 540], header_row=True)
        self.assertEqual(
            block_payload(block, 0),
            {"block_type": 31,
             "table": {"property": {"row_size": 2, "column_size": 2,
                                    "column_width": [240, 540],
                                    "header_row": True}}})

    def test_media_insertion_is_refused(self):
        with self.assertRaises(PublishError):
            block_payload(Block("image", target="assets/a.png"), 0)

    def test_heading_level_below_one_is_refused(self):
        with self.assertRaises(PublishError):
            block_payload(Block("heading", text="x", level=1), 1)


class CellClient:
    def __init__(self, children):
        self.children = {"cell": list(children)}
        self.deleted = []

    def list_blocks(self, document_id):
        return [{"block_id": "cell", "block_type": 32,
                 "children": list(self.children["cell"])}]

    def delete_children(self, document_id, parent_id, start_index, end_index):
        self.deleted.append((parent_id, start_index, end_index))
        del self.children[parent_id][start_index:end_index]


class FillCellTest(unittest.TestCase):
    def by_id(self):
        return {"cell": {"block_id": "cell", "block_type": 32,
                         "children": ["empty"]},
                "empty": text_block("empty", "", "cell")}

    def test_media_cell_drops_the_empty_paragraph_it_does_not_use(self):
        client = CellClient(["empty"])

        def fake_media(client_, doc_id, block, parent, position, max_width=720):
            client_.children[parent].insert(position, "img")
            return "img"

        with mock.patch.object(publish, "_create_media", fake_media):
            created = publish._fill_cell(client, "doc", "cell",
                                         "![image](assets/a.png)", self.by_id())
        self.assertEqual(client.children["cell"], ["img"])
        self.assertEqual(client.deleted, [("cell", 1, 2)])
        self.assertEqual(created, {"img": "assets/a.png"})

    def test_text_reuses_the_empty_paragraph(self):
        client = CellClient(["empty"])
        with mock.patch.object(publish, "_patch_elements") as patched:
            publish._fill_cell(client, "doc", "cell", "hello", self.by_id())
        patched.assert_called_once_with(client, "doc", "empty", "hello")
        self.assertEqual(client.children["cell"], ["empty"])
        self.assertEqual(client.deleted, [])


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


class RenamedFileTest(unittest.TestCase):
    """A link renamed on the page re-uploads under the new name."""

    def run_sync(self, parsed_name, remote=b"local"):
        client = FakeClient(remote)
        by_id = {block["block_id"]: block for block in MEDIA_BLOCKS}
        page_files = [Block("file", name=parsed_name,
                            target="files/%s" % parsed_name)]
        with mock.patch.object(publish, "_asset_path", return_value="assets/a.png"), \
                mock.patch.object(publish, "_local_bytes", return_value=b"local"), \
                mock.patch.object(publish.os.path, "isfile", return_value=True):
            changed = sync_media(client, "doc", MEDIA_BLOCKS, by_id, "page",
                                 page_files=page_files)
        return changed, client

    def test_the_same_bytes_under_a_new_name_are_uploaded_again(self):
        changed, client = self.run_sync("renamed.pdf")
        self.assertEqual(changed, 1)
        self.assertEqual(client.uploads,
                         [("renamed.pdf", "docx_file", "inner")])
        self.assertEqual(client.patched,
                         [("inner", {"replace_file": {"token": "new-token"}})])

    def test_a_matching_name_and_bytes_upload_nothing(self):
        changed, client = self.run_sync("a.pdf")
        self.assertEqual((changed, client.uploads, client.patched), (0, [], []))

    def test_the_page_name_is_the_one_checked_for_a_local_copy(self):
        client = FakeClient(b"local")
        by_id = {block["block_id"]: block for block in MEDIA_BLOCKS}
        page_files = [Block("file", name="renamed.pdf",
                            target="files/renamed.pdf")]
        with mock.patch.object(publish, "_asset_path", return_value="assets/a.png"), \
                mock.patch.object(publish.os.path, "isfile") as isfile:
            isfile.side_effect = lambda path: path.endswith("renamed.pdf")
            with mock.patch.object(publish, "_local_bytes", return_value=b"x"):
                sync_media(client, "doc", MEDIA_BLOCKS, by_id, "page",
                           page_files=page_files)
        checked = [call.args[0] for call in isfile.call_args_list]
        self.assertIn(os.path.join(publish.ROOT, "files/renamed.pdf"), checked)


class MediaClient(FakeClient):
    """A client that records the two-step creation of media blocks."""

    def __init__(self, created=None, view_children=None, blocks=None):
        super().__init__(b"")
        self.children_calls = []
        self._created = created
        self._view_children = view_children
        self._blocks = blocks or []

    def create_children(self, document_id, parent, children, index=0):
        self.children_calls.append((parent, children, index))
        if self._created is not None:
            return {"children": self._created}
        block_type = children[0]["block_type"]
        if block_type == publish.FILE:
            view = {"block_id": "view-new", "block_type": 33}
            if self._view_children is not None:
                view["children"] = self._view_children
            return {"children": [view]}
        return {"children": [{"block_id": "block-new",
                              "block_type": block_type}]}

    def list_blocks(self, document_id):
        return self._blocks


PNG_1440x900 = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR"
                + (1440).to_bytes(4, "big") + (900).to_bytes(4, "big"))


class CreateMediaTest(unittest.TestCase):
    def run_insert(self, block, client, existing=None, data=b"data"):
        page = types.SimpleNamespace(doc_id="doc", blocks=[block],
                                     heading_shift=0)
        actions = [{"action": "insert", "index": 0, "parsed": 0}]
        root = {"block_id": "root", "block_type": 1, "children": []}
        with mock.patch.object(publish, "_local_bytes", return_value=data):
            publish._execute(client, page, "page", actions, existing or [],
                             {"root": root}, "root")

    def test_a_file_is_created_uploaded_and_bound(self):
        client = MediaClient(created=[
            {"block_id": "view-new", "block_type": 33},
            {"block_id": "inner-new", "block_type": 23},
        ])
        self.run_insert(Block("file", name="a.pdf", target="files/a.pdf"),
                        client)
        self.assertEqual(client.children_calls, [
            ("root", [{"block_type": 23, "file": {}}], 0)])
        self.assertEqual(client.uploads, [("a.pdf", "docx_file", "inner-new")])
        self.assertEqual(client.patched,
                         [("inner-new",
                           {"replace_file": {"token": "new-token"}})])

    def test_the_inner_file_block_is_read_when_the_response_omits_it(self):
        client = MediaClient(view_children=[], blocks=[
            {"block_id": "root", "block_type": 1, "children": ["view-new"]},
            {"block_id": "view-new", "block_type": 33,
             "children": ["inner-new"]},
            {"block_id": "inner-new", "block_type": 23,
             "file": {"name": "a.pdf"}},
        ])
        self.run_insert(Block("file", name="a.pdf", target="files/a.pdf"),
                        client)
        self.assertEqual(client.uploads, [("a.pdf", "docx_file", "inner-new")])

    def test_an_image_is_uploaded_and_sized_to_the_page_width(self):
        client = MediaClient()
        self.run_insert(Block("image", target="assets/images/p/a.png"),
                        client, data=PNG_1440x900)
        self.assertEqual(client.uploads,
                         [("a.png", "docx_image", "block-new")])
        self.assertEqual(client.patched, [("block-new", {"replace_image": {
            "token": "new-token", "align": 2, "width": 720, "height": 450}})])

    def test_a_missing_local_copy_is_refused(self):
        client = MediaClient()
        page = types.SimpleNamespace(doc_id="doc", blocks=[
            Block("file", name="a.pdf", target="files/a.pdf")],
            heading_shift=0)
        root = {"block_id": "root", "block_type": 1, "children": []}
        with mock.patch.object(publish, "_local_bytes",
                               side_effect=PublishError("missing")):
            with self.assertRaises(PublishError):
                publish._execute(client, page, "page",
                                 [{"action": "insert", "index": 0,
                                   "parsed": 0}], [], {"root": root}, "root")
        self.assertEqual(client.children_calls, [])


def text_blocks(text):
    return {"elements": [{"text_run": {"content": text,
                                       "text_element_style": {}}}]}


def cell_block(block_id, children):
    return {"block_id": block_id, "block_type": 32, "children": children}


def paragraph_block(block_id, content=""):
    return {"block_id": block_id, "block_type": 2, "text": text_blocks(content)}


def table_block(cells, columns):
    return {"block_id": "table", "block_type": 31,
            "table": {"property": {"column_size": columns}, "cells": cells}}


class TableClient(FakeClient):
    """A client that serves one table and records row inserts and cell edits."""

    def __init__(self, blocks):
        super().__init__(b"")
        self._blocks = blocks
        self.inserted = []
        self.children_calls = []

    def list_blocks(self, document_id):
        return self._blocks

    def insert_table_row(self, document_id, block_id, row_index):
        self.inserted.append((block_id, row_index))

    def create_children(self, document_id, parent, children, index=0):
        self.children_calls.append((parent, children, index))
        return {"children": [{"block_id": "new-%d" % len(self.children_calls),
                              "block_type": children[0]["block_type"]}]}


class ExtendTableTest(unittest.TestCase):
    def run_extend(self, parsed, before, after, old_rows, data=b"data"):
        page = types.SimpleNamespace(doc_id="doc", blocks=[parsed],
                                     heading_shift=0)
        by_id = {block["block_id"]: block for block in before}
        item = {"kind": "table", "block_id": "table", "block": by_id["table"],
                "rows": old_rows, "parent": "root", "addressable": True}
        client = TableClient(after)
        with mock.patch.object(publish, "_local_bytes", return_value=data):
            created = publish._execute(
                client, page, "page",
                [{"action": "extend_table", "index": 0, "parsed": 0}],
                [item], by_id, "root")
        return client, created

    def test_rows_are_appended_and_their_cells_filled(self):
        before = [
            {"block_id": "root", "block_type": 1, "children": ["table"]},
            table_block(["c0", "c1"], 2),
            cell_block("c0", ["t0"]),
            paragraph_block("t0", "a"),
            cell_block("c1", ["t1"]),
            paragraph_block("t1", "b"),
        ]
        after = before + [
            cell_block("c2", ["p2"]),
            paragraph_block("p2"),
            cell_block("c3", ["p3"]),
            paragraph_block("p3"),
        ]
        after[1] = table_block(["c0", "c1", "c2", "c3"], 2)
        parsed = Block("table", rows=[["a", "b"], ["c", "d"]])
        client, created = self.run_extend(parsed, before, after, [['a', 'b']])
        self.assertEqual(client.inserted, [("table", 1)])
        self.assertEqual(
            [(block_id, body["update_text_elements"]["elements"][0]["text_run"]["content"])
             for block_id, body in client.patched if "update_text_elements" in body],
            [("t0", "a"), ("t1", "b"), ("p2", "c"), ("p3", "d")])
        self.assertEqual(created, {})

    def test_media_in_a_new_cell_is_created_before_its_text(self):
        before = [
            {"block_id": "root", "block_type": 1, "children": ["table"]},
            table_block(["c0"], 1),
            cell_block("c0", ["t0"]),
            paragraph_block("t0", "a"),
        ]
        after = before + [cell_block("c1", ["p1"]), paragraph_block("p1")]
        after[1] = table_block(["c0", "c1"], 1)
        parsed = Block("table", rows=[
            ["a"], ["![image](assets/images/index/a.png)<br>**臂**"]])
        client, created = self.run_extend(parsed, before, after, [['a']], PNG_1440x900)
        self.assertEqual(client.children_calls,
                         [("c1", [{"block_type": publish.IMAGE, "image": {}}], 0)])
        self.assertEqual(client.uploads,
                         [("a.png", "docx_image", "new-1")])
        self.assertEqual(client.patched[-1], ("p1", {
            "update_text_elements": {"elements": publish.parse_inline("**臂**")}}))
        self.assertEqual(created, {"new-1": "assets/images/index/a.png"})

    def test_a_new_cell_that_is_not_empty_is_refused(self):
        before = [
            {"block_id": "root", "block_type": 1, "children": ["table"]},
            table_block(["c0"], 1),
            cell_block("c0", ["t0"]),
            paragraph_block("t0", "a"),
        ]
        after = before + [cell_block("c1", ["p1"]), paragraph_block("p1", "旧")]
        after[1] = table_block(["c0", "c1"], 1)
        parsed = Block("table", rows=[["a"], ["新"]])
        with self.assertRaises(PublishError):
            self.run_extend(parsed, before, after, [['a']])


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

    def test_empty_text_after_a_file_in_a_cell_is_padding(self):
        item = {"block": {"table": {"property": {"column_size": 1},
                                     "cells": ["c1"]}}}
        by_id = {
            "c1": {"block_type": 32, "children": ["file", "t1"]},
            "file": {"block_type": 33},
            "t1": {"block_type": 2, "text": {"elements": [
                {"text_run": {"content": ""}}]}},
        }
        parsed = Block("table", rows=[[
            "📎 [a.pdf](files/a.pdf)"]])
        client = FakeClient(b"")
        publish._patch_table(client, "doc", item, parsed, by_id)
        self.assertEqual(client.patched, [])

    def test_leftover_text_beside_a_file_is_refused(self):
        item = {"block": {"table": {"property": {"column_size": 1},
                                     "cells": ["c1"]}}}
        by_id = {
            "c1": {"block_type": 32, "children": ["file", "t1"]},
            "file": {"block_type": 33},
            "t1": {"block_type": 2, "text": {"elements": [
                {"text_run": {"content": "leftover"}}]}},
        }
        parsed = Block("table", rows=[["📎 [a.pdf](files/a.pdf)"]])
        with self.assertRaises(PublishError):
            publish._patch_table(FakeClient(b""), "doc", item, parsed, by_id)

    def test_a_cell_with_a_missing_text_block_is_refused(self):
        item = {"block": {"table": {"property": {"column_size": 1},
                                     "cells": ["c1"]}}}
        by_id = {"c1": {"block_type": 32, "children": ["t1"]},
                 "t1": {"block_type": 2}}
        parsed = Block("table", rows=[["第一行<br>第二行"]])
        with self.assertRaises(PublishError):
            publish._patch_table(FakeClient(b""), "doc", item, parsed, by_id)


class PropertyClient:
    def __init__(self):
        self.patches = []

    def patch_block(self, document_id, block_id, body):
        self.patches.append((block_id, body))


def live_table(widths, header=False):
    prop = {"column_size": len(widths), "row_size": 1, "column_width": widths}
    if header:
        prop["header_row"] = True
    return {"block_id": "t", "block_type": 31, "table": {"property": prop}}


class TablePropertyTest(unittest.TestCase):
    def item(self, block):
        return {"block_id": block["block_id"], "block": block}

    def test_every_width_and_the_header_are_patched(self):
        client = PropertyClient()
        block = Block("table", rows=[["a", "b"]], column_width=[240, 540],
                      header_row=True)
        publish._sync_table_property(client, "doc", self.item(live_table([100, 100])),
                                     block)
        self.assertEqual(client.patches, [
            ("t", {"update_table_property": {"column_width": 240, "column_index": 0}}),
            ("t", {"update_table_property": {"column_width": 540, "column_index": 1}}),
            ("t", {"update_table_property": {"header_row": True}}),
        ])

    def test_matching_properties_are_left_alone(self):
        client = PropertyClient()
        block = Block("table", rows=[["a", "b"]], column_width=[240, 540])
        publish._sync_table_property(client, "doc",
                                     self.item(live_table([240, 540])), block)
        self.assertEqual(client.patches, [])

    def test_a_stale_width_is_reported_as_pending(self):
        page = types.SimpleNamespace(blocks=[
            Block("table", rows=[["a", "b"]], column_width=[240, 540])])
        existing = [{"kind": "table", "block_id": "t",
                     "block": live_table([100, 100])}]
        leftover = publish._table_property_leftover(page, existing)
        self.assertEqual(len(leftover), 1)
        self.assertEqual(leftover[0]["block_id"], "t")

    def test_a_matching_table_is_not_reported(self):
        page = types.SimpleNamespace(blocks=[
            Block("table", rows=[["a", "b"]], column_width=[240, 540])])
        existing = [{"kind": "table", "block_id": "t",
                     "block": live_table([240, 540])}]
        self.assertEqual(publish._table_property_leftover(page, existing), [])


def styled_text(block_id, content, parent, align):
    block = text_block(block_id, content, parent)
    block["text"]["style"] = {"align": align, "folded": False}
    return block


def cell_text_block(align):
    return [
        {"block_id": "t", "block_type": 31, "table": {"cells": ["c1", "c2"]}},
        {"block_id": "c1", "block_type": 32, "children": ["cell-a"]},
        {"block_id": "c2", "block_type": 32, "children": ["cell-b"]},
        styled_text("cell-a", "a", "c1", align),
        styled_text("cell-b", "b", "c2", align),
    ]


class CenterContentTest(unittest.TestCase):
    def test_cell_text_and_images_are_centered(self):
        client = PropertyClient()
        blocks = cell_text_block(1) + [
            text_block("body", "text", "root"),
            {"block_id": "img", "block_type": 27,
             "image": {"token": "t1", "align": 1}},
        ]
        self.assertEqual(publish.center_content(client, "doc", blocks), 3)
        self.assertEqual(client.patches, [
            ("cell-a", {"update_text_style": {"style": {"align": 2},
                                              "fields": [1]}}),
            ("cell-b", {"update_text_style": {"style": {"align": 2},
                                              "fields": [1]}}),
            ("img", {"replace_image": {"token": "t1", "align": 2}}),
        ])

    def test_body_text_keeps_its_left_alignment(self):
        client = PropertyClient()
        blocks = [text_block("body", "text", "root")]
        self.assertEqual(publish.center_content(client, "doc", blocks), 0)
        self.assertEqual(client.patches, [])

    def test_centered_blocks_are_left_alone(self):
        client = PropertyClient()
        blocks = cell_text_block(2) + [
            {"block_id": "img", "block_type": 27,
             "image": {"token": "t1", "align": 2}},
        ]
        self.assertEqual(publish.center_content(client, "doc", blocks), 0)
        self.assertEqual(client.patches, [])

    def test_dry_run_counts_without_writing(self):
        client = PropertyClient()
        blocks = cell_text_block(1) + [
            {"block_id": "img", "block_type": 27,
             "image": {"token": "t1", "align": 1}},
        ]
        self.assertEqual(publish.center_content(client, "doc", blocks,
                                                dry_run=True), 3)
        self.assertEqual(client.patches, [])

    def test_an_image_without_a_token_is_skipped(self):
        client = PropertyClient()
        blocks = [{"block_id": "img", "block_type": 27, "image": {"align": 1}}]
        self.assertEqual(publish.center_content(client, "doc", blocks), 0)
        self.assertEqual(client.patches, [])


def live_image(width, height, token="t1"):
    return {"block_id": "img", "block_type": 27,
            "image": {"token": token, "width": width, "height": height}}


class ImageSizeTest(unittest.TestCase):
    def test_a_declared_size_is_patched_without_touching_the_bytes(self):
        client = PropertyClient()
        item = {"block_id": "img", "block": live_image(720, 216)}
        publish._sync_image_size(client, "doc", item,
                                 Block("image", target="a.png", width=780,
                                       height=234))
        self.assertEqual(client.patches, [
            ("img", {"replace_image": {"token": "t1", "width": 780,
                                       "height": 234, "align": 2}})])

    def test_a_matching_size_is_left_alone(self):
        self.assertFalse(publish._image_size_mismatch(
            Block("image", target="a.png", width=780, height=234),
            live_image(780, 234)))

    def test_an_image_without_a_declared_size_is_never_patched(self):
        self.assertFalse(publish._image_size_mismatch(
            Block("image", target="a.png"), live_image(720, 216)))

    def test_a_stale_size_is_reported_as_pending(self):
        page = types.SimpleNamespace(blocks=[
            Block("image", target="a.png", width=780, height=234)])
        existing = [{"kind": "image", "block_id": "img",
                     "block": live_image(720, 216)}]
        leftover = publish._image_size_leftover(page, existing)
        self.assertEqual(len(leftover), 1)
        self.assertEqual(leftover[0]["block_id"], "img")

    def test_a_matching_image_is_not_reported(self):
        page = types.SimpleNamespace(blocks=[
            Block("image", target="a.png", width=780, height=234)])
        existing = [{"kind": "image", "block_id": "img",
                     "block": live_image(780, 234)}]
        self.assertEqual(publish._image_size_leftover(page, existing), [])


if __name__ == "__main__":
    unittest.main()
