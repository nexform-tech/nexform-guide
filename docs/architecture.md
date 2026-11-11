# Architecture

How a change in this repository reaches the Feishu documentation center, and
which constraints shape the design.

## 1. Data flow

```text
pages/*.md ─┐
assets/     ├─ publish workflow ──> Feishu docx blocks (in place)
files/*.pdf ┘                         ▲
                                      │ replace_file / replace_image
litearm-setup ──┐                     │
litearm-docs  ──┤                     │
litegrip-docs ──┼─ source sync ──> files/
w1-docs       ──┤   (copy + commit)   │
litearm-studio ┘ (release assets)     │
```

`scripts/export.py` runs the same mapping in reverse today: it reads the Feishu
documents named in `feishu_docs.yaml` and writes `pages/*.md`, the block maps, and
the images. `scripts/publish.py` pushes the Markdown back, and the `Publish`
workflow runs it on `main`.

1. **source sync** (`scripts/sync_files.py`, `.github/workflows/sync-files.yml`)
   copies the files listed in `files.yaml` from the owning repositories, or from
   release assets, and commits the changed copies. When a copy changes it also
   runs `scripts/stamp_table.py`, which rewrites the `版本 · 日期` cell of every
   page row that links the file: the version comes from the file's cover
   (`版本：V1.1`, `Version 1.1`; a file with none keeps the cell's version), the
   date from the last commit that touched the file in its owning repository, in
   Beijing time. Pages change in the same commit as the copies. The sync runs nightly, on demand,
   and on a `docs-updated` `repository_dispatch`. The source repositories send
   that event from their own `.github/workflows/notify-docs.yml`: litearm-docs,
   litegrip-docs, litearm-setup and w1-docs when a push to `main` touches a PDF
   (litearm-docs and w1-docs also watch STEP models), and litearm-studio when a
   release is published. Each sender mints a short-lived
   GitHub App installation token, so a new PDF reaches Feishu within minutes; the
   nightly run is the fallback when an event is missed. When the sync commits a
   changed copy it dispatches `Publish`, because GitHub starts no workflow for a
   push made with the job's `GITHUB_TOKEN`.
2. **publish** (`scripts/publish.py`, `.github/workflows/publish.yml`) renders
   `pages/*.md` into Feishu blocks and updates the existing documents in place.
   The workflow runs on pushes to `main` that touch `pages/`, `assets/`,
   `files/`, or `feishu_docs.yaml`, and on demand with an optional dry run.

## 2. In-place updates

The publisher describes every block that is already in the document, aligns the
description with the parsed Markdown (`scripts/reconcile.py`), and applies only
the differences: matched blocks are patched, new ones are inserted before the
block that follows them, removed ones are deleted. Existing block anchors,
comments, and share links therefore keep working. The block maps under
`.feishu/blocks/` are export evidence, not the matching key.

Do not rebuild a whole page unless its structure changed beyond recognition.
A rebuild replaces every block ID and breaks links of the form
`<doc-url>#<block_id>`.

A change the in-place API cannot express is refused, not approximated: a block
that changes type, a heading that changes level, a table that loses rows or
changes its column count, or a cell whose child count no longer matches. Edit
those in Feishu and re-run the export, or rebuild the page deliberately. A table
that only gained rows is extended in place: the new rows are appended and their
cells filled.

## 3. Media

Images and PDFs are not text. An image is created as an empty image block, then
the bytes are uploaded and bound with `replace_image`. A file block has two
layers, an outer view block and an inner file block; uploads and `replace_file`
target the inner block. A media block that does not exist yet is created empty
with the children API and then filled through the same upload-and-bind steps.

Each Feishu document holds its own copy of a file. "Pointing at the source
repository" means the publisher uploads the bytes from `files/`; Feishu has no
file block that links to an external URL.

An image or file inside a table cell is not a top-level block, so the reconciler
cannot see it. After applying the plan the publisher sweeps every image and file
block in the document and re-uploads the ones whose bytes differ from `files/`.
A file block with no local copy fails the publish instead of being skipped.

A row the publisher adds is filled cell by cell: its text reuses the empty
paragraph Feishu puts in each new cell, and images and files are created around
it. An image created in a cell is capped at 240 px wide to match the product
cards. Such an image has no exported copy, so a later publish compares its cell
without the image path and does not re-upload it; replace it in the Feishu UI
when its content changes.

## 4. Verification

After writing, the publisher reads the document back, describes it again, and
re-plans. Anything still pending fails the run:

- text: the read-back comparison covers every patched block;
- images and files: their SHAs are compared before uploading, and the read-back
  covers the blocks either way.

A `code: 0` response does not prove a media block was replaced. Treat a mismatch
as a failed publish.

## 5. Constraints

- A table can be created with at most 9 rows; rows added later go in one at a
  time.
- Creating a text or heading block with an empty `elements` array fails.
- Text-like blocks, images, files and whole tables can be inserted, and a table
  can gain rows at its end. Media inside a grid column still has to be added in
  Feishu first and exported.
- The tenant application can create a wiki node under a known parent
  (`POST /wiki/v2/spaces/{id}/nodes`) but cannot list the top level of the
  space (`131006`). Record the returned tokens in `feishu_docs.yaml`.
- The Open Platform rate-limits writes. Publish serially and back off on 429.
- Publishing is one way. An edit made directly in Feishu is overwritten by the
  next publish.
