# nexform-guide

[English](README.md) | [简体中文](README.zh-CN.md)

The single source of truth for the NEXFORM documentation center: the Markdown,
images, and PDFs behind the Feishu pages, published one way to Feishu by CI.

## Status

Early scaffold. The repository layout, page map, and rules are in place. Exporting
the existing Feishu pages and the publishing workflow are still to be built. Until
they land, keep editing the Feishu pages as before.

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

Once the sync scripts land, run their tests with:

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```

## Documentation

- [Documentation index](docs/index.md)
- [Architecture](docs/architecture.md)
- [Local setup](docs/setup.md)

## License

Internal documentation for NEXFORM ROBOTICS. Contact the documentation owner for
access or reuse.
