# nexform-guide

[English](README.md) | [简体中文](README.zh-CN.md)

NEXFORM 文档中心的唯一事实源，写给每一个要修改这些飞书页面的人：Markdown、图片和 PDF
都放在这里，由 CI 单向发布到飞书，只有合并进 `main` 的改动才会改变页面。

## 自动运行的部分

| 工作流 | 触发条件 | 作用 |
| --- | --- | --- |
| CI | 每个 pull request、每次 push 到 `main` | 检查 Markdown，运行离线脚本测试 |
| Publish | push 到 `main` 且改动 `pages/`、`assets/`、`files/`、`feishu_docs.yaml` 或自身；也可手动运行并勾选 dry run | 原地写入飞书文档，然后回读核对 |
| Sync files | 每天 03:00、手动运行，或收到 `docs-updated` 的 repository dispatch | 从拥有文件的仓库复制变化的 PDF 与安装包到 `files/`，同时把文档表的「版本 · 日期」按封面和源仓库最后一次提交改好，一起提交，有变化时触发 `Publish` |
| Release | 每次 push 到 `main` | semantic-release 按 commit 信息打 tag 发版 |

源仓库合并 PDF 后约几分钟就能到飞书：该仓库的 `notify-docs.yml` 通知本仓库同步，同步
提交后由本仓库直接触发 `Publish`。之所以要显式触发，是因为用 `GITHUB_TOKEN` 推送不会
启动工作流。漏掉事件时，每晚的定时同步是兜底。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `pages/` | 每个飞书页面对应一个 Markdown 文件，front matter 绑定文档 ID |
| `assets/images/` | 页面引用的图片 |
| `files/` | 从各源仓库同步过来的 PDF 与安装包副本 |
| `files.yaml` | 本地文件名到源仓库、路径或 release 资产的映射 |
| `feishu_docs.yaml` | 页面、文档 ID 与 wiki 节点的映射，中英两个知识空间都在里面 |
| `.feishu/blocks/` | 每页的 block ID 映射，用于原地增量更新 |
| `scripts/` | 导出、源文件同步与发布脚本 |
| `docs/` | 架构说明与本地开发说明 |

## 两个知识空间

文档中心有两份：一个中文知识空间，一个结构完全相同的英文知识空间，都是「首页 → 三个产品线入口 → 每个产品一页」。两边都写在 `feishu_docs.yaml` 里，中文页用原本的 key，
英文页加 `en-` 前缀。一次发布同时写入两个空间，英文页链接到 `files/` 里的英文版 PDF。

## 谁可以改页面

这件事由两种权限决定，都不取决于你的飞书账号。

1. **仓库权限。** 你需要对 `nexform-guide` 有写权限，并且通过 pull request 改页面：
   不允许直接 push `main`，合并只用 squash。合并动作才会触发发布，所以只有有写权限的人
   才能改变页面。
2. **发布凭据。** 发布任务以文档中心的飞书自建应用身份登录，而不是某个人的账号。它用应用
   凭据换取 tenant access token；飞书不会知道是哪个个人或工作流发起的调用。

### 换人、换机器

另一个人或在另一台电脑上贡献，只需要仓库，不需要飞书的任何东西：

1. 拿到 `nexform-guide` 的写权限。
2. clone 仓库并用 `gh auth login` 登录，或配置 SSH key（origin 用的是 SSH 地址）。
3. 开 pull request。CI 会以应用身份发布，那台机器不需要飞书凭据，也不需要 OAuth。

只有在本机运行 `export.py`、`publish.py` 或直接调 API 时才需要凭据。`sync_files.py`
不在其列：它只读 GitHub，接收的 `GITHUB_TOKEN` 是可选的，仅用于提高 API 限额。

- `~/.config/feishu.env`：应用 ID 与 secret。通过安全渠道复制，只对该用户可读，绝不提交。
- `~/.config/feishu_user.json`：用户 access token，用于应用身份做不了的操作——创建或删除
  wiki 节点、读取应用看不到的文档的 drive 元数据。2 小时过期，refresh token 30 天。OAuth
  授权的是点链接的人，所以每个人必须自己授权一份，不要共享这个文件。
- OAuth 辅助脚本不在本仓库，换机器要自己重建。用到的 scope 是 `docx:document`、
  `drive:drive`、`wiki:wiki`，删除节点还要 `wiki:node:create`。
- Python 3 与 `pyyaml`。

飞书侧，应用只能写它被加成可编辑协作者的文档。把文档链接权限设为「组织内可编辑」
（`tenant_editable`）即可。用 API 把应用加为协作者（`member_type: appid`）不被支持，会返回
`1063001`，只能在飞书界面里添加。

页面标题下的署名是 wiki 节点的创建者，不是最后编辑人。以应用身份发布不会改变它，新人通过
CI 发布也不会出现在署名里；只有用他/她自己的 user token 重建该节点才会变，而 URL 会随之
改变。

应用 secret 是租户级凭据。优先走仓库 + CI；确实有人需要本机直连，给他单独建一个应用，而不是
复制现有 secret。

### 飞书应用

- 这是 NEXFORM 飞书租户下的自建应用，凭据存放在仓库 secrets `FEISHU_APP_ID` 与
  `FEISHU_APP_SECRET`。
- 同时拿到这两个值的人都能以该应用身份调用 API，飞书不校验调用者是谁。请把它们当成同一个
  凭据来保管。
- 仓库管理员可以写入或替换 secret，但无法读回明文。其他人通过合并 pull request 间接触发，
  不需要 secret。
- 本地运行从 `~/.config/feishu.env` 读取同样的两个变量。该文件应只对你自己可读。
- 应用只能读写被加成可编辑协作者的文档：在飞书里打开文档，点 ··· → 添加文档应用。每个新页面
  都要加一次，否则发布会报 `1770032`。
- 页面通过 `feishu_docs.yaml` 里的 `doc_id` 定位。应用成为知识空间的可编辑成员后，
  `POST /wiki/v2/spaces/{id}/nodes` 能创建节点，但列出空间顶层节点仍报 `131006`；列出某个已知
  节点的子节点是正常的。新增页面时从父节点逐层创建，并记下接口返回的 token。
- 应用属于企业租户而不是个人账号，因此不绑定创建者的飞书登录；但它在开发者后台有负责人。
  负责人离开租户前要先转交；secret 一旦泄露，在 Credentials → 重置应用密钥 里重置，然后更新
  仓库 secret 和每一份本地副本。
- 应用需要文档读写与文件上传权限；不要把它放宽成全租户管理权限。

### GitHub App

跨仓库通知使用另一个 GitHub App `nexform-docs-dispatch`（ID 5608132）。它只安装在
`nexform-guide` 上，权限为 `Contents: Read and write`，源仓库持有 `NEXFORM_APP_ID` 与
`NEXFORM_APP_PRIVATE_KEY`（仓库级或组织级 secret）。它不接触飞书，存在的唯一原因是仓库自己的
`GITHUB_TOKEN` 无法向另一个仓库发送 dispatch。安装步骤见[本地开发](docs/setup.md)。

## 修改页面

改 `pages/<key>.md`，不要改飞书。发布是单向的：在飞书里手改的内容会被下一次发布覆盖，而且
没有 diff 可查。

1. 修改 `pages/` 下的 Markdown，或把图片放进 `assets/images/<key>/` 并用相对路径引用。
2. 开 pull request。CI 必须全绿，合并方式只用 squash。
3. 看 Actions → `Publish`。绿色运行的日志最后一行是 `verified, document matches the page`。

发布会原地更新块，现有的锚点链接和评论都会保留。发布器能做什么、不能做什么：

| 改动 | 是否自动 |
| --- | --- |
| 正文、标题、列表、引用、代码、分割线 | 可以，原地改写 |
| 新增顶层图片或文件（PDF、安装包） | 可以，自动建块、上传、绑定 |
| 给现有表格追加行 | 可以，新单元格里的图片、加粗文字和链接都会填充 |
| 新建表格 | 可以，表格和单元格一起创建，再逐个填充 |
| 删除表格行、改变列数 | 不行，在飞书里改完再导出 |
| 网格列或现有单元格里新增媒体块 | 不行，在飞书里加好再导出 |
| 文件块改名、改变标题级别 | 不行，在飞书里改完再导出 |

要把在飞书里手工做的改动带回 `pages/`，请运行导出；见[本地开发](docs/setup.md)。不要手改
`.feishu/blocks/*.json`。

## PDF 与安装包

`files/` 里是副本。不要改这里的副本；到拥有该文件的仓库改，同步会重新复制过来：

| PDF | 所属仓库 |
| --- | --- |
| LITEARM SE 使用教程 | `litearm-setup` |
| LITEARM SE 手册、图纸与尺寸图 | `litearm-docs` |
| LiteGrip 手册、图纸与尺寸图 | `litegrip-docs` |
| LiteARM Studio 安装包 | `litearm-studio` 的 release 资产 |
| NEXFORM W1 产品说明书（中英两版） | `w1-docs` |

新增一份 PDF 的流程：

1. 在拥有它的仓库里合并该 PDF。
2. 在 `files.yaml` 里加一条（本地文件名 → `repo` 与 `path`，或 release 资产），本地运行
   `python3 scripts/sync_files.py`，或等下一次同步。release 源可以写 `release: latest`，
   资产名用通配符（如 `app-*-amd64.deb`）；本地文件名不带版本号时，每发一版都会自动跟进，
   页面不用改。
3. 在页面里加一行 `📎 [<文件名>](files/<文件名>)`（放在正文或表格新行里），开 pull request。
   发布器会自动创建文件块。

文档表的版本列写成 `V<版本> · <YYYY-MM-DD>`，而且由同步脚本自动写：版本取文件封面
上印的那个（`版本：V1.1`、`Version 1.1`），日期取拥有它的仓库里最后一次改动该文件的
提交日期（北京时间）。图纸、STEP 这类封面上没有版本号的文件，版本沿用单元格里现有的
值，只更新日期。**不要手改这一列**——`scripts/sync_files.py` 每次复制到新内容都会重写，
要手动整表刷新就运行 `python3 scripts/stamp_table.py`。

每份文档两个空间都要有。中文页和英文页各加一行，两行指向同一份文档的两个版本：中文文件
用中文名，英文文件用 ASCII 名（如 `camera-bracket-guide.pdf` 对应
`相机支架安装使用方式.pdf`）。只有中文的文档不能只挂在中文页上——先翻译，把译文上传到
拥有它的仓库，再把这一行加进 `en-` 页面。

页面引用的文件不在 `files/` 里时，发布会失败，这是设计如此。请先同步，不要放宽检查。

## 本地开发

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

从源仓库复制 `files/` 里的 PDF 和安装包（设置 `GITHUB_TOKEN` 可提高 API 限额）：

```bash
GITHUB_TOKEN=$(gh auth token) python3 scripts/sync_files.py [--dry-run] [--only <文件名>]
```

## 新增页面

1. 在飞书里创建文档，并把应用加成可编辑协作者。
2. 把它的 `doc_id` 加进 `feishu_docs.yaml`。
3. 导出当前内容到 `pages/<key>.md`。
4. 发布一次，确认日志显示 `verified`。

在飞书里建好节点后，把接口返回的节点与文档 token 填进 `feishu_docs.yaml`。

## 故障排查

| 现象 | 原因与处理 |
| --- | --- |
| `1770032 forBidden` | 应用不是该文档的可编辑协作者；在飞书里添加 |
| `131006` | 调用了知识空间的顶层列表接口；改用 `doc_id` 定位页面，或带 `parent_node_token` 列出子节点 |
| 发布时报 `missing local file` | 文件不在 `files/`；加进 `files.yaml` 后运行 `sync_files.py` |
| `table column count changed` 或 `row count dropped` | 原地 API 无法表达；在飞书里改表格，导出后再发布 |
| `renaming a file block` 或 `heading level changed` | 同上：在飞书里改，导出后再发布 |
| 源仓库报 `Resource not accessible by integration` | GitHub App 没安装到 `nexform-guide`，或 `Contents` 不是 read and write |
| 合并 PDF 后没有同步运行 | 看源仓库的 `Notify docs center`；即使漏掉，夜间同步也会兜底 |
| 换取 token 时报 `app secret invalid` | 应用密钥与 App ID 不匹配；重置密钥并更新仓库 secret |

不要手动打 tag、发 release 或改版本号：tag 和版本由 semantic-release 负责。

## 文档

- [文档索引](docs/index.md)
- [架构说明](docs/architecture.md)
- [本地开发](docs/setup.md)
- [贡献规则](AGENTS.md)

## 许可

NEXFORM ROBOTICS 内部文档。访问或复用请联系文档负责人。
