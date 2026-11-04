# nexform-guide

[English](README.md) | [简体中文](README.zh-CN.md)

NEXFORM 文档中心的唯一事实源：飞书页面背后的 Markdown、图片和 PDF 都放在这里，
由 CI 单向发布到飞书。

## 当前状态

四个页面已经导出到 `pages/`，块映射在 `.feishu/blocks/`。导出和发布脚本都已可用：
发布会原地更新现有文档，并在报告成功前回读核对。`scripts/sync_files.py` 会把
`files/` 里的 PDF 和安装包从各自的源仓库复制过来，每晚由工作流提交副本；发布用的
CI 流水线还没有实现。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `pages/` | 每个飞书页面对应一个 Markdown 文件，front matter 绑定文档 ID |
| `assets/images/` | 页面引用的图片 |
| `files/` | 从各源仓库同步过来的 PDF 与安装包副本 |
| `files.yaml` | 本地文件名到源仓库、路径或 release 资产的映射 |
| `feishu_docs.yaml` | 页面、文档 ID 与 wiki 节点的映射 |
| `.feishu/blocks/` | 每页的 block ID 映射，用于原地增量更新 |
| `scripts/` | 导出、源文件同步与发布脚本 |

## 唯一事实源

改 `pages/*.md`，不要改飞书。发布是单向的：在飞书里手改的内容会被下一次发布覆盖。

`files/` 里的 PDF 是副本。要改 PDF，请到拥有它的仓库里改：

| PDF | 所属仓库 |
| --- | --- |
| LITEARM SE 使用教程 | `litearm-setup` |
| LITEARM SE 手册、图纸与尺寸图 | `litearm-docs` |
| LiteGrip 手册、图纸与尺寸图 | `litegrip-docs` |
| LiteARM Studio 安装包 | `litearm-studio` 的 release 资产 |
| NEXFORM W1 产品说明书 | 暂无；本仓库持有唯一副本 |

`files.yaml` 是同步清单；每晚的工作流把变化的文件复制进 `files/` 并提交。W1 的 PDF
是因为 `w1-docs` 还没有副本，才从飞书一次性导进来的。

## 开发

每次提交前先跑 Markdown 检查：

```bash
npx --yes markdownlint-cli2@0.23.3 "**/*.md"
```

运行脚本测试：

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```

把飞书页面导出到 `pages/`、`.feishu/blocks/` 和 `assets/images/`：

```bash
set -a; . ~/.config/feishu.env; set +a
python3 scripts/export.py [--page litearm-se]
```

把页面发布回飞书。先用 `--dry-run` 看计划改动；真正发布后脚本会回读文档自检：

```bash
python3 scripts/publish.py --dry-run
python3 scripts/publish.py [--page litearm-se]
```

`Publish` 工作流会在改动 `pages/`、`assets/`、`files/` 或 `feishu_docs.yaml` 的
push 上运行同一个脚本；也可以手动触发并勾选 dry run。凭据取自仓库 secrets
`FEISHU_APP_ID` 和 `FEISHU_APP_SECRET`。

从源仓库复制 `files/` 里的 PDF 和安装包（设置 `GITHUB_TOKEN` 可提高 API 限额）：

```bash
python3 scripts/sync_files.py [--dry-run] [--only <name>]
```

## 文档

- [文档索引](docs/index.md)
- [架构说明](docs/architecture.md)
- [本地开发](docs/setup.md)

## 许可

NEXFORM ROBOTICS 内部文档。访问或复用请联系文档负责人。
