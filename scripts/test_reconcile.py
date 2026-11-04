"""Offline tests for the publish planner."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from markdown_parse import Block  # noqa: E402
from reconcile import plan  # noqa: E402


def existing(kind, text="", name="", level=0):
    return {"kind": kind, "text": text, "name": name, "level": level}


class PlanTest(unittest.TestCase):
    def test_identical_pages_need_no_work(self):
        parsed = [Block("heading", text="一节", level=2), Block("paragraph", text="正文。")]
        found = [existing("heading", "一节", level=2), existing("paragraph", "正文。")]
        actions = plan(parsed, found)
        self.assertEqual({action["action"] for action in actions}, {"keep"})

    def test_identical_media_is_still_checked(self):
        parsed = [Block("image", target="assets/a.png"),
                  Block("file", name="a.pdf", target="files/a.pdf")]
        found = [existing("image"), existing("file", name="a.pdf")]
        actions = plan(parsed, found)
        self.assertEqual([action["action"] for action in actions],
                         ["ensure_image", "ensure_file"])

    def test_changed_paragraph_is_patched_in_place(self):
        parsed = [Block("paragraph", text="新正文。")]
        actions = plan(parsed, [existing("paragraph", "旧正文。")])
        self.assertEqual(actions, [{"action": "patch_text", "index": 0, "parsed": 0}])

    def test_added_paragraph_is_inserted(self):
        parsed = [Block("paragraph", text="第一段。"), Block("paragraph", text="新增。")]
        actions = plan(parsed, [existing("paragraph", "第一段。")])
        self.assertIn({"action": "insert", "index": 1, "parsed": 1}, actions)

    def test_removed_paragraph_is_deleted(self):
        parsed = [Block("paragraph", text="第一段。")]
        actions = plan(parsed, [existing("paragraph", "第一段。"),
                                existing("paragraph", "删掉的。")])
        self.assertIn({"action": "delete", "index": 1}, actions)

    def test_image_is_verified_by_the_publisher(self):
        parsed = [Block("image", target="assets/images/new.png")]
        actions = plan(parsed, [existing("image")])
        self.assertEqual(actions, [{"action": "ensure_image", "index": 0, "parsed": 0}])

    def test_file_with_the_same_name_is_verified_by_the_publisher(self):
        parsed = [Block("file", name="manual.pdf", target="files/manual.pdf")]
        actions = plan(parsed, [existing("file", name="manual.pdf")])
        self.assertEqual(actions, [{"action": "ensure_file", "index": 0, "parsed": 0}])

    def test_renaming_a_file_is_refused(self):
        parsed = [Block("file", name="new.pdf", target="files/new.pdf")]
        actions = plan(parsed, [existing("file", name="old.pdf")])
        self.assertEqual(actions[0]["action"], "error")
        self.assertIn("renaming a file block", actions[0]["message"])

    def test_table_with_the_same_shape_is_patched(self):
        parsed = [Block("table", rows=[["a", "b"], ["c", "d"]])]
        found = [{"kind": "table", "rows": [["a", "x"], ["c", "d"]]}]
        actions = plan(parsed, found)
        self.assertEqual(actions, [{"action": "patch_table", "index": 0, "parsed": 0}])

    def test_table_with_an_added_row_is_extended(self):
        parsed = [Block("table", rows=[["a"], ["b"], ["c"]])]
        found = [{"kind": "table", "rows": [["a"], ["b"]]}]
        actions = plan(parsed, found)
        self.assertEqual(actions,
                         [{"action": "extend_table", "index": 0, "parsed": 0}])

    def test_table_row_removal_is_refused(self):
        parsed = [Block("table", rows=[["a"]])]
        found = [{"kind": "table", "rows": [["a"], ["b"]]}]
        actions = plan(parsed, found)
        self.assertEqual(actions[0]["action"], "error")
        self.assertIn("row count dropped", actions[0]["message"])

    def test_an_image_path_inside_a_cell_is_not_compared(self):
        parsed = [Block("table", rows=[
            ["![image](assets/images/index/a.png)<br>**臂**"]])]
        found = [{"kind": "table", "rows": [["![image]()<br>**臂**"]]}]
        actions = plan(parsed, found)
        self.assertEqual(actions, [{"action": "keep", "index": 0, "parsed": 0}])

    def test_table_column_change_is_refused(self):
        parsed = [Block("table", rows=[["a", "b"], ["c", "d"]])]
        found = [{"kind": "table", "rows": [["a"], ["c"]]}]
        actions = plan(parsed, found)
        self.assertEqual(actions[0]["action"], "error")
        self.assertIn("column count changed", actions[0]["message"])

    def test_changing_a_block_type_is_refused(self):
        parsed = [Block("heading", text="标题", level=2)]
        actions = plan(parsed, [existing("paragraph", "标题")])
        self.assertEqual(actions[0]["action"], "error")
        self.assertIn("changes type", actions[0]["message"])

    def test_changing_a_heading_level_is_refused(self):
        parsed = [Block("heading", text="标题", level=2)]
        found = [{"kind": "heading", "text": "标题", "level": 3}]
        actions = plan(parsed, found)
        self.assertEqual(actions[0]["action"], "error")
        self.assertIn("heading level changed", actions[0]["message"])

    def test_heading_text_change_keeps_the_level(self):
        parsed = [Block("heading", text="新标题", level=2)]
        found = [{"kind": "heading", "text": "旧标题", "level": 2}]
        actions = plan(parsed, found)
        self.assertEqual(actions, [{"action": "patch_text", "index": 0, "parsed": 0}])


if __name__ == "__main__":
    unittest.main()
