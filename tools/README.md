# tools — 资源森林的维护工具

本目录包含两个零依赖（仅 Python 3 标准库）的小工具，共用同一份仓库清单 [`nav/repos.json`](../nav/repos.json)（**单一事实来源**：顺序、名称、emoji、GitHub / Gitee 地址、本地目录名）；站点层的文案（口号、理念、参与方式、贡献者、推荐阅读、分享标签）则在 [`nav/site.json`](../nav/site.json) 中维护。

```
Resources-Forest/
├── nav/repos.json          ← 仓库清单（先改这里）
├── nav/site.json           ← 站点文案：口号 / 理念 / 参与 / 贡献者 / 推荐 / OG 标签
├── tools/
│   ├── gen_nav.py          ← Part 1：子仓库 README 顶部导航（总仓库链接 + 树状导航图 SVG）
│   ├── traffic.py          ← 每天拉取 GitHub 近 14 天浏览 / clone 到 nav/traffic.csv（可注册计划任务）
│   └── site/               ← Part 2：导航站构建器与前端源码
│       ├── build.py        ← 扫描 repos/ → 数据 → 组装单文件站点
│       ├── template.html   ← 页面骨架
│       ├── style.css       ← 样式（深浅色主题）
│       └── app.js          ← 前端逻辑（原生 JS，无依赖）
├── docs/index.html         ← 构建产物：单文件站点（可直接发布到 GitHub Pages）
└── repos/<子仓库>/          ← 本地克隆（已被 .gitignore 忽略）
    ├── .github/nav.svg     ← 由 gen_nav.py 生成的树状导航图
    └── README.md           ← 顶部 <!-- RFOREST-NAV:START/END --> 区块由 gen_nav.py 维护
```

## 1. 子仓库 README 导航：`gen_nav.py`

```bash
python tools/gen_nav.py           # 生成 / 更新 7 个子仓库的 README 导航区块与 .github/nav.svg（幂等）
python tools/gen_nav.py --check   # 只校验是否同步，不同步则退出码 1（可用于提交前检查）
```

* 每个子仓库 README 的标题之下会得到一个引用块：第一行指向总仓库（GitHub + Gitee 镜像），其下是树状导航图 —— 7 个仓库各占一行，**本仓库一行加大加粗**，右侧画 `◀── 📍 本仓库` 指向箭头；最后是可点击的姊妹仓库链接行。
* 图是脚本生成的 SVG：GitHub / Gitee / 本地 Markdown 预览渲染一致，跟随系统深浅色（SVG 内含 `prefers-color-scheme`）。
* 区块之外的内容一律不碰；保留 README 原有行尾（CRLF）。
* **新增 / 调整子仓库**：编辑 `nav/repos.json`，重新运行即可，所有子仓库同步更新。

## 2. 导航站：`site/build.py`

```bash
python tools/site/build.py                   # 生成 docs/index.html
python tools/site/build.py --out 单文件副本.html   # 另存一份用于分发的单文件（默认输出 docs/index.html）
```

* 扫描 `repos/` 下各子仓库 **git 已跟踪的文件**（未提交的改动不会进入站点，保证链接在远端真实存在），解析仓库 README 的简介 / 署名 / 课程总览表、课程 README（学期、资料构成）以及总仓库 README 的序言 / 版本时间线 / 认知分享 / 贡献指南 / 组织结构。
* 产物是一个 **完全自包含的单文件**（HTML + CSS + JS + 数据内联，约 260 KB）：
  * 双击即可离线打开（`file://`），无需服务器与网络；
  * 也可直接发布为 GitHub Pages：仓库 **Settings → Pages → Deploy from a branch → main → /docs**。
* 功能：首页「宣言 + 目录」（口号、大数字统计、按学科卡片、理念、参与方式、贡献者、推荐阅读——文案来自 `nav/site.json`）、左侧可折叠目录树（仓库 → 课程）、按课程 / 文件名 / 年份的离线搜索、课程页文件树（类型徽标、大小、年份标签、按年份或「真题」筛选）、每个文件的「查看 / 原文件」链接、GitHub ⇄ Gitee 镜像一键切换、可自定义的下载加速前缀、深浅色、移动端适配。
* 子仓库内容更新后，重新运行一次构建即可。
* **访问统计（GoatCounter，可选）**：在 `nav/site.json` 的 `analytics` 里填入 `code`（即 GoatCounter 注册时选择的子域名，`https://<code>.goatcounter.com`），重新构建即注入脚本。`code` 为空或 `provider` 为 `none` 时不注入任何第三方脚本。
  能统计到什么：① 导航站的访问量（PV/UV，按页面）；② 站内每次点击指向 GitHub / Gitee 的外链（事件 `github` / `gitee`，带路径）；③ 「下载 ↓」点击（事件 `download`，带文件路径）——`downloadRedirect: true` 时链接经由同目录的 `go.html` 计数跳转页，因此从 README 或分享链接进入下载也能记到。**记不到**：用户在 github.com / gitee.com 页面里直接用站内按钮下载（第三方脚本看不见，GitHub 也不公开单文件下载量）。
  注册：打开 <https://www.goatcounter.com/signup> → 填一个子域名（如 `rforest`）、邮箱、密码 → 把子域名填进 `code`。个人用途免费（≤10 万 PV/月），无 cookie。

## 发布

* 构建产物 `docs/index.html` 就是完整站点。GitHub 仓库 **Settings → Pages → Deploy from a branch → main → `/docs`**，保存后地址为 `https://nudter2006.github.io/Resources-Forest/`（即 `nav/repos.json` 中 `root.site`，子仓库 README 与主 README 的导航站链接都指向它）。之后每次 push 自动更新，约 1 分钟生效。
* 换别的托管（Gitee Pages、Cloudflare Pages 等）只需部署 `docs/` 目录，并把 `root.site` 改成新地址后运行 `python tools/gen_nav.py` 同步 README 链接。
* **Cloudflare Pages 镜像（已配置）**：控制台已绑定 GitHub 仓库 `nudter2006/Resources-Forest`（输出目录 `docs`，无构建命令），每次 push 自动重新部署到 <https://resources-forest.pages.dev/>。地址记录在 `nav/repos.json` 的 `root.site_mirror`，显示在关于页按钮、页脚与各 README 的导航行。
* **每日流量更新（GitHub Actions，不依赖本机）**：`.github/workflows/traffic.yml` 每天 09:30（北京时间）在 GitHub 服务器上运行 `traffic.py --commit`：拉取 8 个仓库的 GitHub 流量 → 逐日累计 → 重建站点 → 有变化就 commit + push（触发两个站点重新部署）。它**不克隆子仓库**：站点内容来自 `nav/site-data.json`（本地构建时自动刷新的扫描缓存，约 190 KB）。因此**子仓库内容有变化（新增课程/文件/README）时，需要在本机运行一次 `python tools/site/build.py` 刷新缓存并推送**，否则云端只是更新流量数字。手动触发：Actions → Traffic → Run workflow。
* 不部署也行：`docs/index.html` 单文件可直接分发（微信 / QQ / 网盘），双击即用。

## GitHub 仓库级流量：`traffic.py`

```bash
python tools/traffic.py              # 拉取近 14 天浏览 / clone → nav/traffic.csv（快照）+ nav/traffic_daily.csv（逐日明细）
python tools/traffic.py --commit     # 拉取后重建站点并 commit + push，线上累计数字随之更新
python tools/traffic.py --summary    # 打印逐日累计汇总
python tools/traffic.py --install    # 注册 Windows 计划任务「Resources-Forest Traffic」：每天 09:30 拉取 → 重建站点 → commit + push
python tools/traffic.py --uninstall  # 删除计划任务
```

* GitHub 只提供仓库级、滚动 14 天的 views / clones（没有单文件下载量），过期即消失。脚本把 API 返回的**按天明细**写进 `nav/traffic_daily.csv`（同一天覆盖写入、最终定格），因此得到永久累计；只要两次拉取间隔不超过 13 天，逐日历史就不会断。仓库页同时显示"近 14 天"与"累计"。
* 首页「数据汇总」= GitHub 累计（8 个仓库合计）+ Gitee 镜像（`nav/site.json` 的 `giteeStats`，人工从 Gitee 仓库「访问」页抄录）+ 合计。
* Traffic API 要求对该仓库有 **push 权限**。脚本按 `ACCOUNTS` 顺序尝试本机 gh 已登录的账号（当前为 nudter2006、geekChen01），用第一个有权限的账号拉取；全部无权限的仓库记为空。
* Gitee 没有对应的接口，不拉取。

## 常见维护流程

| 场景 | 操作 |
|---|---|
| 子仓库有新课程 / 新文件 | 在 `repos/` 里 `git pull` 对应仓库 → `python tools/site/build.py` |
| 新增一个子仓库 | `nav/repos.json` 添加条目 → 克隆到 `repos/<dir>` → `python tools/gen_nav.py` → `python tools/site/build.py` |
| 调整仓库顺序或名称 | 只改 `nav/repos.json`，依次运行上面两个脚本 |
| 改首页口号 / 理念 / 贡献者 / 推荐阅读 | 只改 `nav/site.json` → `python tools/site/build.py` |
| 提交前自检 | `python tools/gen_nav.py --check` |

## 备注

* Gitee 镜像（`OpenSourceWalker`）由第三方同步，内容可能滞后于 GitHub；站点在切换到 Gitee 时会给出提示，没有镜像的仓库自动回退到 GitHub 链接。
* 「下载加速前缀」只是简单地拼接到 GitHub raw 地址之前，公共加速站可用性变化频繁，因此设计为用户在设置里自行填写 / 更换，默认直连。
* `repos/` 不在主仓库版本控制中；站点数据来自本地克隆，因此构建前请确保各子仓库已更新到想要的版本。
