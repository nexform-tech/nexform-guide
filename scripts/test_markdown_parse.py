"""Offline tests for the page Markdown parser."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from markdown_parse import parse_inline, parse_page  # noqa: E402


HEADER = """---
title: LiteGrip 文档中心
doc_id: OKQBdKSXIoWrIlxYmrzcWNVVnDf
heading_shift: -1
---
"""


class FrontMatterTest(unittest.TestCase):
    def test_reads_title_doc_id_and_shift(self):
        page = parse_page(HEADER + "\n# LiteGrip 文档中心\n")
        self.assertEqual(page.title, "LiteGrip 文档中心")
        self.assertEqual(page.doc_id, "OKQBdKSXIoWrIlxYmrzcWNVVnDf")
        self.assertEqual(page.heading_shift, -1)

    def test_unclosed_front_matter_is_an_error(self):
        with self.assertRaises(ValueError):
            parse_page("---\ntitle: x\n")


class BlocksTest(unittest.TestCase):
    def parse(self, body):
        return parse_page(HEADER + "\n" + body).blocks

    def test_title_heading_is_not_a_block(self):
        blocks = self.parse("# 文档中心\n\n正文。\n")
        self.assertEqual([b.kind for b in blocks], ["paragraph"])
        self.assertEqual(blocks[0].text, "正文。")

    def test_headings_keep_their_level(self):
        blocks = self.parse("## 一节\n\n### 小节\n")
        self.assertEqual([(b.kind, b.level, b.text) for b in blocks],
                         [("heading", 2, "一节"), ("heading", 3, "小节")])

    def test_lists(self):
        blocks = self.parse("- 第一\n- 第二\n\n1. 步骤\n")
        self.assertEqual([(b.kind, b.text) for b in blocks],
                         [("bullet", "第一"), ("bullet", "第二"), ("ordered", "步骤")])

    def test_code_fence_keeps_language_and_body(self):
        blocks = self.parse("```bash\nls -l\ncd /\n```\n")
        self.assertEqual(blocks[0].kind, "code")
        self.assertEqual(blocks[0].language, "bash")
        self.assertEqual(blocks[0].text, "ls -l\ncd /")

    def test_blockquote_joins_continuation_lines(self):
        blocks = self.parse("> 第一行\n>\n> 第二行\n")
        self.assertEqual(blocks[0].kind, "quote")
        self.assertEqual(blocks[0].text, "第一行\n\n第二行")

    def test_divider(self):
        self.assertEqual(self.parse("---\n")[0].kind, "divider")

    def test_image(self):
        blocks = self.parse("![image](assets/images/index/a.png)\n")
        self.assertEqual((blocks[0].kind, blocks[0].target),
                         ("image", "assets/images/index/a.png"))

    def test_file_link_with_spaces(self):
        blocks = self.parse("📎 [LITEARM SE手册.pdf](<files/LITEARM SE手册.pdf>)\n")
        self.assertEqual(blocks[0].kind, "file")
        self.assertEqual(blocks[0].name, "LITEARM SE手册.pdf")
        self.assertEqual(blocks[0].target, "files/LITEARM SE手册.pdf")

    def test_table_drops_the_separator_row(self):
        blocks = self.parse("| 文档 | PDF |\n| --- | --- |\n| 手册 | 📎 [a.pdf](files/a.pdf) |\n")
        self.assertEqual(blocks[0].kind, "table")
        self.assertEqual(blocks[0].rows,
                         [["文档", "PDF"], ["手册", "📎 [a.pdf](files/a.pdf)"]])

    def test_escaped_pipe_in_cell(self):
        blocks = self.parse("| a | b |\n| --- | --- |\n| x \\| y | z |\n")
        self.assertEqual(blocks[0].rows[1], ["x | y", "z"])


class TableLayoutTest(unittest.TestCase):
    def parse(self, layout, body):
        header = HEADER.replace(
            "heading_shift: -1",
            "heading_shift: -1\ntable_layout: %s" % layout)
        return parse_page(header + "\n" + body).blocks

    def test_layout_attaches_widths_and_header(self):
        blocks = self.parse(
            "260,260,260; 240,540,header",
            "| a | b | c |\n| --- | --- | --- |\n\n"
            "| x | y |\n| --- | --- |\n")
        self.assertEqual([b.column_width for b in blocks],
                         [[260, 260, 260], [240, 540]])
        self.assertEqual([b.header_row for b in blocks], [False, True])

    def test_entry_count_must_match_the_tables(self):
        with self.assertRaises(ValueError):
            self.parse("260,260,260", "| a | b |\n| --- | --- |\n")

    def test_width_count_must_match_the_columns(self):
        with self.assertRaises(ValueError):
            self.parse("260", "| a | b |\n| --- | --- |\n")


class ImageLayoutTest(unittest.TestCase):
    def parse(self, layout, body):
        header = HEADER.replace(
            "heading_shift: -1",
            "heading_shift: -1\nimage_layout: %s" % layout)
        return parse_page(header + "\n" + body).blocks

    def test_layout_attaches_a_size_to_each_image(self):
        blocks = self.parse(
            "780x234; 354x354",
            "![image](assets/images/p/a.png)\n\ntext\n\n"
            "![image](assets/images/p/b.webp)\n")
        self.assertEqual([(b.width, b.height) for b in blocks
                          if b.kind == "image"],
                         [(780, 234), (354, 354)])

    def test_no_layout_leaves_images_at_their_natural_size(self):
        blocks = parse_page(
            HEADER + "\n![image](assets/images/p/a.png)\n").blocks
        self.assertEqual([(b.width, b.height) for b in blocks
                          if b.kind == "image"], [(0, 0)])

    def test_entry_count_must_match_the_images(self):
        with self.assertRaises(ValueError):
            self.parse("780x234", "![image](assets/images/p/a.png)\n\n"
                                  "![image](assets/images/p/b.png)\n")

    def test_a_malformed_size_is_refused(self):
        with self.assertRaises(ValueError):
            self.parse("wide", "![image](assets/images/p/a.png)\n")


class InlineTest(unittest.TestCase):
    def test_plain_text(self):
        self.assertEqual(parse_inline("hello")[0]["text_run"]["content"], "hello")

    def test_bold_and_code(self):
        runs = parse_inline("**粗** 和 `code`")
        self.assertTrue(runs[0]["text_run"]["text_element_style"].get("bold"))
        self.assertTrue(runs[2]["text_run"]["text_element_style"].get("inline_code"))

    def test_link(self):
        runs = parse_inline("[文档](https://example.com/a)")
        self.assertEqual(runs[0]["text_run"]["content"], "文档")
        self.assertEqual(runs[0]["text_run"]["text_element_style"]["link"]["url"],
                         "https://example.com/a")

    def test_empty_text_still_yields_one_run(self):
        self.assertEqual(len(parse_inline("")), 1)


if __name__ == "__main__":
    unittest.main()
