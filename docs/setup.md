# Local setup

What you need to work on nexform-guide locally, and the commands that must pass
before a commit.

## 1. Prerequisites

- Git and the GitHub CLI (`gh`), authenticated with `gh auth login`.
- Node.js 22 or newer for `markdownlint-cli2`.
- Python 3.10 or newer for the sync scripts (not present yet).

## 2. Lint Markdown

Run this before every commit:

```bash
npx --yes markdownlint-cli2@0.23.3 "**/*.md"
```

The rules live in `.markdownlint.json`. Line length is 130 characters and is not
applied to tables or code blocks.

## 3. Run script tests

Once `scripts/` contains code:

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```

## 4. Publish

Publishing runs in GitHub Actions and requires the `FEISHU_APP_ID` and
`FEISHU_APP_SECRET` repository secrets. Do not run it against the production
documents from a local checkout.

To publish after changing a page, merge to `main`. To republish without a code
change, run the workflow manually:

```bash
gh workflow run publish.yml
```

## 5. Add a page

1. Create the document in Feishu and give the application edit access.
2. Add its `doc_id` to `feishu_docs.yaml`.
3. Export the current content to `pages/<key>.md`.
4. Run the export to write `.feishu/blocks/<key>.json`.
5. Publish once and confirm every block matched.

The tenant application cannot create the wiki node itself; that step is manual.
