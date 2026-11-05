"""Offline tests for the export helpers."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from export import (  # noqa: E402
    front_matter,
    heading_shift,
    image_extension,
    image_layout,
    table_layout,
)


class ImageExtensionTest(unittest.TestCase):
    def test_png(self):
        self.assertEqual(image_extension(b"\x89PNG\r\n\x1a\n" + b"rest"), "png")

    def test_jpeg(self):
        self.assertEqual(image_extension(b"\xff\xd8\xff\xe0" + b"rest"), "jpg")

    def test_webp(self):
        self.assertEqual(image_extension(b"RIFF\x00\x00\x00\x00WEBPVP8 "), "webp")

    def test_unknown_falls_back_to_bin(self):
        self.assertEqual(image_extension(b"%PDF-1.7"), "bin")


class FrontMatterTest(unittest.TestCase):
    def test_doc_id_and_wiki_node(self):
        page = {"title": "LiteGrip 文档中心", "doc_id": "OKQBdKSXIoWrIlxYmrzcWNVVnDf",
                "wiki_node": "WvSiwg83vioGP5k5KfncDmWhnUf"}
        self.assertEqual(
            front_matter(page),
            "---\ntitle: LiteGrip 文档中心\ndoc_id: OKQBdKSXIoWrIlxYmrzcWNVVnDf\n"
            "wiki_node: WvSiwg83vioGP5k5KfncDmWhnUf\nheading_shift: 0\n---",
        )

    def test_wiki_node_is_optional(self):
        page = {"title": "x", "doc_id": "y"}
        self.assertEqual(
            front_matter(page, -1), "---\ntitle: x\ndoc_id: y\nheading_shift: -1\n---"
        )

    def test_table_layout_is_written_when_given(self):
        page = {"title": "x", "doc_id": "y"}
        self.assertEqual(
            front_matter(page, 0, "260,260,260; 240,540,header"),
            "---\ntitle: x\ndoc_id: y\nheading_shift: 0\n"
            "table_layout: 260,260,260; 240,540,header\n---",
        )

    def test_image_layout_is_written_when_given(self):
        page = {"title": "x", "doc_id": "y"}
        self.assertEqual(
            front_matter(page, 0, "", "780x234"),
            "---\ntitle: x\ndoc_id: y\nheading_shift: 0\n"
            "image_layout: 780x234\n---",
        )


def table(widths, header=False):
    prop = {"column_width": widths}
    if header:
        prop["header_row"] = True
    return {"block_type": 31, "table": {"property": prop}}


class TableLayoutTest(unittest.TestCase):
    def test_orders_specs_by_document_position(self):
        blocks = [{"block_type": 2}, table([260, 260, 260]),
                  table([240, 540], header=True)]
        self.assertEqual(table_layout(blocks),
                         "260,260,260; 240,540,header")

    def test_no_tables_leaves_the_front_matter_alone(self):
        self.assertEqual(table_layout([{"block_type": 2}]), "")

    def test_a_table_without_widths_disables_the_line(self):
        blocks = [table([260, 260, 260]), {"block_type": 31, "table": {}}]
        self.assertEqual(table_layout(blocks), "")


def image(width, height):
    return {"block_type": 27, "image": {"width": width, "height": height}}


class ImageLayoutTest(unittest.TestCase):
    def test_orders_specs_by_document_position(self):
        blocks = [{"block_type": 2}, image(780, 234), image(354, 354)]
        self.assertEqual(image_layout(blocks), "780x234; 354x354")

    def test_no_images_leaves_the_front_matter_alone(self):
        self.assertEqual(image_layout([{"block_type": 2}]), "")

    def test_an_image_without_a_size_disables_the_line(self):
        blocks = [image(780, 234), {"block_type": 27, "image": {}}]
        self.assertEqual(image_layout(blocks), "")

    def test_an_image_inside_a_table_cell_is_not_listed(self):
        banner = image(780, 234)
        banner["parent_id"] = "root"
        inline = image(240, 180)
        inline["parent_id"] = "cell"
        table = {"block_type": 31, "table": {"cells": ["cell"]}}
        self.assertEqual(image_layout([banner, table, inline]), "780x234")


class HeadingShiftTest(unittest.TestCase):
    def test_page_starting_at_heading1_needs_no_shift(self):
        blocks = [{"block_type": 3}, {"block_type": 4}]
        self.assertEqual(heading_shift(blocks), 0)

    def test_page_starting_at_heading2_shifts_up(self):
        blocks = [{"block_type": 4}, {"block_type": 4}]
        self.assertEqual(heading_shift(blocks), -1)

    def test_page_without_headings(self):
        self.assertEqual(heading_shift([{"block_type": 2}]), 0)


if __name__ == "__main__":
    unittest.main()
