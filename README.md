# nexform-guide

[English](README.md) | [简体中文](README.zh-CN.md)

The single source of truth for the NEXFORM documentation center, written for
anyone who edits those Feishu pages: the Markdown, images, and PDFs live here,
and CI publishes them one way into Feishu, so a merged change is the only way a
page changes.

## What runs automatically

| Workflow | Starts when | Does |
| --- | --- | --- |
| CI | every pull request and every push to `main` | lints Markdown and runs the offline script tests |
| Publish | a push to `main` touching `pages/`, `assets/`, `files/`, `feishu_docs.yaml`, or the workflow itself; manual run with an optional dry run | writes the Markdown into the Feishu documents in place, then reads them back |
| Sync files | nightly at 03:00, manual run, or a `docs-updated` repository dispatch | copies changed PDFs, models and installers from the repositories that own them into `files/`, stamps their document-table version · date cells, commits the copies and cells, and starts `Publish` when something changed |
| Release | every push to `main` | semantic-release tags a release from the commit message |

A PDF reaches Feishu within minutes of its owning repository merging it: that
repository's `notify-docs.yml` asks this one to sync, and the sync commits the
copy and dispatches `Publish`. It dispatches explicitly because a push made with
`GITHUB_TOKEN` starts no workflow. The nightly sync is the fallback when an event
is missed.

## Repository layout

| Path | Contents |
| --- | --- |
| `pages/` | One Markdown file per Feishu page; front matter binds it to a doc ID |
| `assets/images/` | Images referenced by the pages |
| `files/` | PDF and installer copies synced from the repositories that own them |
| `files.yaml` | Local file name to source repository, path, or release asset |
| `feishu_docs.yaml` | Page-to-document and wiki-node map, for both spaces |
| `.feishu/blocks/` | Per-page block ID maps used for in-place updates |
| `scripts/` | Export, source sync, and publish scripts |
| `docs/` | Architecture and local setup notes |

## The two spaces

The documentation center exists twice: a Chinese knowledge space and an English
one with the same tree, 首页 → three product hubs → one page per product. Both
are in `feishu_docs.yaml`; the Chinese pages keep their bare keys and the English
ones are prefixed `en-`. One publish run writes both spaces, and each English
page links to the English PDFs in `files/`.

## Who can change a page

Two permissions decide this, and neither one is your Feishu account.

1. **Repository access.** You need write access to `nexform-guide`, and you change
   pages through a pull request: direct pushes to `main` are not allowed and
   merges are squash only. Merging is what starts the publish, so only people
   with write access can change a page.
2. **Publishing credentials.** The publish job signs in to Feishu as the
   documentation tenant application, not as a person. It exchanges the
   application credentials for a tenant access token; Feishu never learns which
   person or workflow asked.

### Another person or another machine

A contributor on a different machine needs the repository and nothing else from
Feishu:

1. Get write access to `nexform-guide`.
2. Clone it and sign in with `gh auth login`, or add an SSH key, since the origin
   is an SSH URL.
3. Open the pull request. CI publishes as the application. That machine needs no
   Feishu credentials and no OAuth.

Feishu credentials are only needed to run `export.py`, `publish.py`, or another
API call locally. `sync_files.py` is not one of them: it only reads GitHub, and
the `GITHUB_TOKEN` it takes is optional — it raises the API rate limit.

- `~/.config/feishu.env` holds the application ID and secret. Copy it over a
  secure channel, keep it readable only by its owner, and never commit it.
- `~/.config/feishu_user.json` holds a user access token for the calls the
  application cannot make as itself: creating or deleting wiki nodes, and
  reading drive metadata for documents it cannot see. It expires after two
  hours; the refresh token lasts thirty days. OAuth authorises whoever clicks
  the link, so each person must issue their own file. Do not share it.
- The OAuth helper is not in this repository; recreate it on the new machine.
  The scopes used are `docx:document`, `drive:drive` and `wiki:wiki`, plus
  `wiki:node:create` for deleting nodes.
- Python 3 with `pyyaml`.

On the Feishu side, the application writes only where it is an editable
collaborator. Setting a document's link sharing to "organisation can edit"
(`tenant_editable`) is enough. Adding an application as a collaborator through
the API is not supported for `member_type: appid` (it returns `1063001`); add it
from the Feishu UI instead.

The byline under a page title is the wiki node creator, not the last editor.
Publishing as the application never changes it, and a new contributor
publishing through CI will not appear there. Only recreating the node with that
person's user token changes the name, and the URL changes with it.

The application secret is a tenant-level credential. Prefer the repository and
CI; if someone needs local API access, give them their own application rather
than a copy of this secret.

### The Feishu application

- The application is a tenant-owned custom app (自建应用) in the NEXFORM Feishu
  tenant. Its credentials are the repository secrets `FEISHU_APP_ID` and
  `FEISHU_APP_SECRET`.
- Anyone who holds both values can call the API as this application; Feishu does
  not check who is calling. Treat the pair as one credential.
- Repository administrators can set or replace the secrets but cannot read them
  back. Everyone else triggers the application by merging a pull request; they
  never need the secret.
- Local runs read the same two variables from `~/.config/feishu.env`. Keep that
  file readable only by you.
- The application can only read and write documents where someone added it as an
  editable collaborator: open the document in Feishu, then ··· → 添加文档应用.
  Add the application to every new page, or the publish fails with `1770032`.
- Pages are addressed by the `doc_id` in `feishu_docs.yaml`. Once the application
  is an editor of a space, `POST /wiki/v2/spaces/{id}/nodes` creates a node, but
  listing the top level of that space still fails with `131006`; listing the
  children of a node you already know works. Create new pages through their
  parent node and record the token the call returns.
- The application belongs to the tenant rather than a personal account, so it is
  not tied to its creator's Feishu login; but it has an owner in the developer
  console. Transfer the application before that person leaves the tenant, and
  reset the app secret (Credentials → 重置应用密钥) if the secret is ever
  exposed, then update the repository secret and every local copy.
- The application needs document read and write plus file upload permissions. Do
  not widen it to tenant-wide administration.

### The GitHub App

Cross-repository notifications use a separate GitHub App, `nexform-docs-dispatch`
(ID 5608132). It is installed on `nexform-guide` only, with `Contents: Read and
write`, and the source repositories hold `NEXFORM_APP_ID` and
`NEXFORM_APP_PRIVATE_KEY` (repository or organization secrets). It has no Feishu
access and exists only because a repository's own `GITHUB_TOKEN` cannot dispatch
an event to another repository. See [Local setup](docs/setup.md) for the install
steps.

## Change a page

Edit `pages/<key>.md`, not Feishu. Publishing is one way: a manual edit in Feishu
is overwritten by the next publish, and that edit is lost without a diff.

1. Change the Markdown under `pages/`, or add an image under
   `assets/images/<key>/` and reference it by relative path.
2. Open a pull request. CI must be green; the merge is squash only.
3. Watch Actions → `Publish`. A green run's log ends with
   `verified, document matches the page`.

The publisher updates blocks in place, so existing links and comments survive.
What it can and cannot do:

| Change | Automatic |
| --- | --- |
| Text, headings, lists, quotes, code, dividers | Yes, patched in place |
| A new top-level image or file (PDF, installer) | Yes, the block is created, uploaded, and bound |
| Rows appended to an existing table | Yes, including images, bold text, and links in the new cells |
| A new table | Yes, the table and its cells are created, then each cell is filled |
| Removed table rows or a column count change | No, edit the table in Feishu and export |
| A media block inside a grid column or an existing table cell | No, add it in Feishu and export |
| Renaming a file block or changing a heading level | No, do it in Feishu and export |

Run the export to bring a hand-made Feishu change back into `pages/`; see
[Local setup](docs/setup.md). Do not hand-edit `.feishu/blocks/*.json`.

## PDFs, models and installers

`files/` holds copies. Never edit a copy here; change the file where it is owned,
and the sync copies it again:

| PDF | Owning repository |
| --- | --- |
| LITEARM SE tutorial | `litearm-setup` |
| LITEARM SE manuals, drawings, and dimension sheets | `litearm-docs` |
| LiteGrip manuals, drawings, and dimension sheets | `litegrip-docs` |
| LiteARM Studio installers | `litearm-studio` release assets |
| NEXFORM W1 product manuals (both languages) | `w1-docs` |

To add a new PDF:

1. Merge the PDF in its owning repository.
2. Add an entry to `files.yaml` (local name → `repo` and `path`, or a release
   asset) and run `python3 scripts/sync_files.py` locally, or wait for the next
   sync run. A release source may say `release: latest` and name its asset as a
   pattern (`app-*-amd64.deb`); a local name without a version then follows
   every release without a page edit.
3. Add the line `📎 [<name>](files/<name>)` to the page, in a paragraph or a new
   table row, and open the pull request. The publisher creates the file block.

The version column of a document table reads `V<version> · <YYYY-MM-DD>`, and
the sync writes it: the version is the one printed on the file's own cover
(`版本：V1.1`, `Version 1.1`), the date is the Beijing date of the last commit
that touched the file in its owning repository. A file without a version on it —
a drawing, a STEP model — keeps the version already in the cell and only has its
date updated. Do not edit the cell by hand; `scripts/sync_files.py` rewrites it
whenever it copies new bytes, and `python3 scripts/stamp_table.py` restamps every
row on demand.

Every document belongs in both spaces. The Chinese page and the English page
each get a row, and the two rows link the two editions of the same document: the
Chinese file under its Chinese name, the English one under an ASCII name
(`camera-bracket-guide.pdf` beside `相机支架安装使用方式.pdf`). A document that
exists only in Chinese does not stop at the Chinese page — translate it, upload
the translation to the owning repository, and add the row to the `en-` page.

A page that references a file missing from `files/` fails the publish by design.
Sync it instead of weakening the check.

## Local development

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

Copy the PDFs and installers in `files/` (set `GITHUB_TOKEN` to raise the API
rate limit):

```bash
GITHUB_TOKEN=$(gh auth token) python3 scripts/sync_files.py [--dry-run] [--only <name>]
```

## Add a page

1. Create the document in Feishu and add the application as an editable
   collaborator.
2. Add its `doc_id` to `feishu_docs.yaml`.
3. Export the current content to `pages/<key>.md`.
4. Publish once and confirm the log says `verified`.

Create the wiki node first: with the application an editor of the space,
`POST /wiki/v2/spaces/{id}/nodes` creates it under `parent_node_token` and returns
the node and document tokens to record in `feishu_docs.yaml`.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `1770032 forBidden` | The application is not an editable collaborator on that document; add it in Feishu |
| `131006` | The top-level listing of a space; address the page by `doc_id`, or list children with `parent_node_token` |
| `missing local file` during publish | The file is not in `files/`; add it to `files.yaml` and run `sync_files.py` |
| `table column count changed` or `row count dropped` | The in-place API cannot express it; edit the table in Feishu, export, then publish |
| `renaming a file block` or `heading level changed` | Same: make the change in Feishu, export, then publish |
| `Resource not accessible by integration` in a source repository | The GitHub App is not installed on `nexform-guide`, or `Contents` is not read and write |
| No sync run after a PDF merge | Check the owning repository's `Notify docs center` run; the nightly sync still catches it |
| `app secret invalid` when fetching a token | The application secret does not match the App ID; reset the secret and update the repository secret |

Do not tag, publish, or edit a release by hand: semantic-release owns the tag and
the version.

## Documentation

- [Documentation index](docs/index.md)
- [Architecture](docs/architecture.md)
- [Local setup](docs/setup.md)
- [Contributor rules](AGENTS.md)

## License

Internal documentation for NEXFORM ROBOTICS. Contact the documentation owner for
access or reuse.
