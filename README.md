# nexform-guide

[English](README.md) | [简体中文](README.zh-CN.md)

The single source of truth for the NEXFORM documentation center: the Markdown,
images, and PDFs behind the Feishu pages, published one way to Feishu by CI.

## Status

The four pages are exported into `pages/` and the block maps are in
`.feishu/blocks/`. Export and publish both run: the publisher updates the
existing documents in place and reads the result back before reporting success.
The PDF source sync and the CI workflow around publishing are still to be built,
so `files/` is empty and the W1 page cannot be published until its PDF has a
local copy.

## Repository layout

| Path | Contents |
| --- | --- |
| `pages/` | One Markdown file per Feishu page; front matter binds it to a doc ID |
| `assets/images/` | Images referenced by the pages |
| `files/` | PDF copies synced from the repositories that own them |
| `feishu_docs.yaml` | Page-to-document and wiki-node map |
| `.feishu/blocks/` | Per-page block ID maps used for in-place updates |
| `scripts/` | Export, source sync, and publish scripts |

## Source of truth

Edit `pages/*.md`, not Feishu. Publishing is one way: a manual edit in Feishu is
overwritten by the next publish.

PDFs in `files/` are copies. Edit them in the repository that owns them:

| PDF | Owning repository |
| --- | --- |
| LITEARM SE tutorial | `litearm-setup` |
| LITEARM SE manuals, drawings, and dimension sheets | `litearm-docs` |
| LiteGrip manuals, drawings, and dimension sheets | `litegrip-docs` |

A scheduled and event-driven workflow copies changed PDFs into `files/` and
publishes them to the matching file blocks.

## Development

Lint Markdown before every commit:

```bash
npx --yes markdownlint-cli2@0.23.3 "**/*.md"
```

Run the script tests:

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```

Export the Feishu pages into `pages/`, `.feishu/blocks/`, and `assets/images/`:

```bash
set -a; . ~/.config/feishu.env; set +a
python3 scripts/export.py [--page litearm-se]
```

Publish the pages back into Feishu. Start with `--dry-run` to see the planned
changes; a real publish verifies itself by reading the document back:

```bash
python3 scripts/publish.py --dry-run
python3 scripts/publish.py [--page litearm-se]
```

## Documentation

- [Documentation index](docs/index.md)
- [Architecture](docs/architecture.md)
- [Local setup](docs/setup.md)

## License

Internal documentation for NEXFORM ROBOTICS. Contact the documentation owner for
access or reuse.
