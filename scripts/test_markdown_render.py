"""Offline tests for the docx-to-Markdown renderer."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from markdown_render import Renderer, inline_text  # noqa: E402


def text_block(block_id, content, style=None, children=None):
    run = {"content": content}
    if style:
        run["text_element_style"] = style
    block = {"block_id": block_id, "block_type": 2, "text": {"elements": [{"text_run": run}]}}
    if children:
        block["children"] = children
    return block


def heading_block(block_id, kind, content):
    key = {3: "heading1", 4: "heading2", 5: "heading3", 6: "heading4"}[kind]
    return {"block_id": block_id, key: {"elements": [{"text_run": {"content": content}}]},
            "block_type": kind}


def page_root(block_id, children):
    return {"block_id": block_id, "block_type": 1, "children": children}


class InlineTest(unittest.TestCase):
    def test_plain_text(self):
        self.assertEqual(inline_text([{"text_run": {"content": "hello"}}]), "hello")

    def test_styles_nest_around_the_text(self):
        rendered = inline_text([{
            "text_run": {
                "content": "code",
                "text_element_style": {"bold": True, "inline_code": True},
            }
        }])
        self.assertEqual(rendered, "**`code`**")

    def test_link_wraps_the_styled_text(self):
        rendered = inline_text([{
            "text_run": {
                "content": "repo",
                "text_element_style": {"link": {"url": "https://example.com"}},
            }
        }])
        self.assertEqual(rendered, "[repo](https://example.com)")

    def test_percent_encoded_link_is_decoded(self):
        url = "https%3A%2F%2Fpcn44ymr6k43.feishu.cn%2Fwiki%2Fabc%23doxcn123"
        rendered = inline_text([{
            "text_run": {"content": "tutorial", "text_element_style": {"link": {"url": url}}}
        }])
        self.assertEqual(
            rendered,
            "[tutorial](https://pcn44ymr6k43.feishu.cn/wiki/abc#doxcn123)",
        )


class RendererTest(unittest.TestCase):
    def render(self, blocks, root_children):
        blocks = blocks + [page_root("root", root_children)]
        renderer = Renderer(blocks, lambda block: "img.png", lambda block, name: "files/" + name)
        return renderer, renderer.render("root")

    def test_heading_levels_shift_down_one(self):
        blocks = [heading_block("h1", 3, "Section"), heading_block("h2", 4, "Topic")]
        _, markdown = self.render(blocks, ["h1", "h2"])
        self.assertEqual(markdown, "## Section\n\n### Topic")

    def test_bullets_nest(self):
        blocks = [
            {"block_id": "b1", "block_type": 12,
             "bullet": {"elements": [{"text_run": {"content": "outer"}}]},
             "children": ["b2"]},
            {"block_id": "b2", "block_type": 12,
             "bullet": {"elements": [{"text_run": {"content": "inner"}}]}},
        ]
        _, markdown = self.render(blocks, ["b1"])
        self.assertEqual(markdown, "- outer\n  - inner")

    def test_consecutive_bullets_form_one_list(self):
        blocks = [
            {"block_id": "b1", "block_type": 12,
             "bullet": {"elements": [{"text_run": {"content": "first"}}]}},
            {"block_id": "b2", "block_type": 12,
             "bullet": {"elements": [{"text_run": {"content": "second"}}]}},
        ]
        _, markdown = self.render(blocks, ["b1", "b2"])
        self.assertEqual(markdown, "- first\n- second")

    def test_code_fence_uses_the_mapped_language(self):
        blocks = [{"block_id": "c", "block_type": 14,
                   "code": {"elements": [{"text_run": {"content": "ls -l\n"}}],
                            "style": {"language": 7}}}]
        _, markdown = self.render(blocks, ["c"])
        self.assertEqual(markdown, "```bash\nls -l\n```")

    def test_table_uses_the_first_row_as_header(self):
        blocks = [
            {"block_id": "t", "block_type": 31, "children": ["c1", "c2", "c3", "c4"],
             "table": {"cells": ["c1", "c2", "c3", "c4"],
                       "property": {"column_size": 2, "row_size": 2}}},
            {"block_id": "c1", "block_type": 32, "children": ["t1"]},
            {"block_id": "c2", "block_type": 32, "children": ["t2"]},
            {"block_id": "c3", "block_type": 32, "children": ["t3"]},
            {"block_id": "c4", "block_type": 32, "children": ["t4"]},
            text_block("t1", "文档"), text_block("t2", "说明"),
            text_block("t3", "Manual"), text_block("t4", "a | b"),
        ]
        _, markdown = self.render(blocks, ["t"])
        self.assertEqual(
            markdown,
            "| 文档 | 说明 |\n| --- | --- |\n| Manual | a \\| b |",
        )

    def test_file_view_renders_the_inner_file_once(self):
        blocks = [
            {"block_id": "fv", "block_type": 33, "children": ["f"],
             "file": {}},
            {"block_id": "f", "block_type": 23,
             "file": {"name": "manual.pdf", "token": "tok"}},
        ]
        renderer, markdown = self.render(blocks, ["fv"])
        self.assertEqual(markdown, "📎 [manual.pdf](files/manual.pdf)")
        recorded = [block_id for block_id, _ in renderer.blocks]
        self.assertEqual(recorded, ["fv"])

    def test_file_name_with_spaces_is_wrapped_in_angle_brackets(self):
        blocks = [
            {"block_id": "fv", "block_type": 33, "children": ["f"], "file": {}},
            {"block_id": "f", "block_type": 23,
             "file": {"name": "LITEARM SE软件开发手册.pdf", "token": "tok"}},
        ]
        _, markdown = self.render(blocks, ["fv"])
        self.assertEqual(
            markdown,
            "📎 [LITEARM SE软件开发手册.pdf](<files/LITEARM SE软件开发手册.pdf>)",
        )

    def test_image_uses_the_supplied_target(self):
        blocks = [{"block_id": "i", "block_type": 27,
                   "image": {"token": "tok", "width": 10, "height": 10}}]
        _, markdown = self.render(blocks, ["i"])
        self.assertEqual(markdown, "![image](img.png)")

    def test_callout_renders_its_children_as_a_quote(self):
        blocks = [
            {"block_id": "callout", "block_type": 19,
             "callout": {"emoji_id": "bulb"}, "children": ["p1", "p2"]},
            text_block("p1", "第一次使用？"),
            text_block("p2", "从左侧目录开始。"),
        ]
        _, markdown = self.render(blocks, ["callout"])
        self.assertEqual(markdown, "> 第一次使用？\n>\n> 从左侧目录开始。")

    def test_trailing_spaces_are_dropped_outside_code(self):
        blocks = [text_block("p", "line with space ")]
        _, markdown = self.render(blocks, ["p"])
        self.assertEqual(markdown, "line with space")

    def test_code_keeps_trailing_spaces(self):
        blocks = [{"block_id": "c", "block_type": 14,
                   "code": {"elements": [{"text_run": {"content": "a  \nb\n"}}],
                            "style": {"language": 7}}}]
        _, markdown = self.render(blocks, ["c"])
        self.assertEqual(markdown, "```bash\na  \nb\n```")

    def test_divider(self):
        blocks = [{"block_id": "d", "block_type": 22}]
        _, markdown = self.render(blocks, ["d"])
        self.assertEqual(markdown, "---")


if __name__ == "__main__":
    unittest.main()
