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
litearm-docs  ──┼─ source sync ──> files/
litegrip-docs ──┘   (copy + commit)
```

`scripts/export.py` runs the same mapping in reverse today: it reads the Feishu
documents named in `feishu_docs.yaml` and writes `pages/*.md`, the block maps, and
the images. The two workflows below are still to be built.

1. **source sync** copies PDFs from the owning repositories into `files/`,
   commits the changed copies, and dispatches the publish workflow. It runs on a
   schedule and on `repository_dispatch` from the source repositories.
2. **publish** renders `pages/*.md` into Feishu blocks and updates the existing
   documents in place. It runs on pushes to `main` that touch `pages/`,
   `assets/`, `files/`, `feishu_docs.yaml`, or `scripts/`.

## 2. In-place updates

The publisher keeps a block ID map per page under `.feishu/blocks/`. A paragraph
is matched to its previous block and patched, so existing block anchors,
comments, and share links keep working. New paragraphs are inserted after their
predecessor; deleted paragraphs are removed.

Do not rebuild a whole page unless its structure changed beyond recognition.
A rebuild replaces every block ID and breaks links of the form
`<doc-url>#<block_id>`.

## 3. Media

Images and PDFs are not text. An image is created as an empty image block, then
the bytes are uploaded and bound with `replace_image`. A file block has two
layers, an outer view block and an inner file block; uploads and `replace_file`
target the inner block.

Each Feishu document holds its own copy of a file. "Pointing at the source
repository" means the publisher uploads the bytes from `files/`; Feishu has no
file block that links to an external URL.

## 4. Verification

The publisher must read back what it wrote:

- text: compare the rendered text with the block content;
- images and files: download the media and compare its SHA-256 with the local
  file.

A `code: 0` response does not prove a media block was replaced. Treat a mismatch
as a failed publish.

## 5. Constraints

- A table is created with at most 9 rows; add more rows one at a time.
- Creating a text or heading block with an empty `elements` array fails.
- The tenant application can write existing document IDs but cannot create or
  move wiki nodes. New pages are created in Feishu first, then added to
  `feishu_docs.yaml`.
- The Open Platform rate-limits writes. Publish serially and back off on 429.
- Publishing is one way. An edit made directly in Feishu is overwritten by the
  next publish.
