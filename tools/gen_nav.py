#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_nav.py — 为资源森林的每个子仓库生成 README 顶部导航块（总仓库链接 + 树状导航图）。

用法：
    python tools/gen_nav.py           生成 / 更新全部子仓库（幂等，可反复运行）
    python tools/gen_nav.py --check   只校验各子仓库是否与 nav/repos.json 同步（不同步则退出码 1）

数据源（单一事实来源）：
    nav/repos.json                       仓库清单与顺序

产物（写入各子仓库，repos/ 目录下）：
    repos/<dir>/.github/nav.svg           树状导航图：7 个仓库各占一行，"本仓库"一行加大加粗并在右侧画指向箭头
    repos/<dir>/README.md                 标题之下的 <!-- RFOREST-NAV:START/END --> 区块（引用块：总仓库链接 + 图 + 姊妹仓库链接）

说明：
    * 首次运行会把旧的手写链接行（"> 🌲 主仓库 · …"）替换为导航区块；之后只更新区块内部，其余内容原样保留。
    * 保留 README 原有行尾（CRLF / LF），仅依赖 Python 3 标准库。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "nav" / "repos.json"
REPOS_DIR = ROOT / "repos"

MARK_START = "<!-- RFOREST-NAV:START"
MARK_END = "<!-- RFOREST-NAV:END -->"
LEGACY_RE = re.compile(r"^>\s*🌲\s*主仓库")  # 旧版手写的"🌲 主仓库"链接行

SVG_DIR = ".github"
SVG_NAME = "nav.svg"

# ---- SVG 几何布局（像素）----
W, PAD_X, PAD_Y = 720, 16, 14          # 画布宽 / 左右内边距 / 上下内边距
ROOT_H, ROW_H = 46, 40                 # 根行高 / 子仓库行高
TRUNK_X, STUB_X, TEXT_X = 40, 64, 76   # 竖干 x / 横枝末端 x / 行文字起始 x
TAG_X, TAG_W, TAG_H = 184, 58, 20      # 根行右侧"总仓库"小标签
ARROW_TIP, ARROW_BASE, ARROW_END = 548, 562, 612   # 箭头尖 / 箭头底边 / 线段右端
LABEL_RIGHT = W - PAD_X - 8            # "本仓库"文字右端（text-anchor=end）

SVG_STYLE = """
text{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","Segoe UI",Arial,sans-serif}
.root{font-size:16px;font-weight:600;fill:#1f2328}
.tag{font-size:11px;fill:#656d76}
.tag-box{fill:none;stroke:#d0d7de;stroke-width:1}
.row{font-size:15px;fill:#424a53}
.cur{font-size:20px;font-weight:700;fill:#1a7f37}
.cur-bg{fill:#dcf3e2}
.cur-label{font-size:15px;font-weight:600;fill:#1a7f37}
.trunk{stroke:#a9b4be;stroke-width:1.5;stroke-linecap:round}
.arrow{stroke:#1a7f37;stroke-width:2;stroke-linecap:round}
.arrow-head{fill:#1a7f37}
@media (prefers-color-scheme: dark){
.root{fill:#e6edf3}.tag{fill:#8d96a0}.tag-box{stroke:#3d444d}.row{fill:#c9d1d9}
.cur{fill:#3fb950}.cur-bg{fill:rgba(63,185,80,.16)}.cur-label{fill:#3fb950}
.trunk{stroke:#59636e}.arrow{stroke:#3fb950}.arrow-head{fill:#3fb950}}
""".strip()


def esc(s: str) -> str:
    return html.escape(s, quote=False)


# ---------------------------------------------------------------- SVG
def render_svg(reg: dict, cur: dict) -> str:
    """渲染树状导航图：根（总仓库）在左上，7 个子仓库各占一行向右展开，当前仓库高亮并在右侧画指向箭头。"""
    repos, root = reg["repos"], reg["root"]
    n = len(repos)
    idx = next(i for i, r in enumerate(repos) if r["id"] == cur["id"])
    h = PAD_Y + ROOT_H + n * ROW_H + PAD_Y
    root_cy = PAD_Y + ROOT_H / 2
    first_cy = PAD_Y + ROOT_H + ROW_H / 2
    last_cy = PAD_Y + ROOT_H + (n - 0.5) * ROW_H

    p = []
    p.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
             f'role="img" aria-label="资源森林导航：当前位于 {idx + 1}. {esc(cur["name"])}">')
    p.append(f"<title>资源森林导航：当前位于 {idx + 1}. {esc(cur['name'])}</title>")
    p.append(f"<style>{SVG_STYLE}</style>")

    # 根：🌲 资源森林 RForest + 「总仓库」标签
    p.append(f'<text x="{PAD_X}" y="{root_cy + 6:g}" class="root">🌲 {esc(root["name"])}</text>')
    ty = root_cy - TAG_H / 2
    p.append(f'<rect x="{TAG_X}" y="{ty:g}" width="{TAG_W}" height="{TAG_H}" rx="10" class="tag-box"/>')
    p.append(f'<text x="{TAG_X + TAG_W / 2:g}" y="{root_cy + 4:g}" class="tag" text-anchor="middle">总仓库</text>')

    # 竖干 + 每行横枝
    p.append(f'<line x1="{TRUNK_X}" y1="{root_cy:g}" x2="{TRUNK_X}" y2="{last_cy:g}" class="trunk"/>')
    for i, r in enumerate(repos):
        cy = first_cy + i * ROW_H
        is_cur = r["id"] == cur["id"]
        if is_cur:
            p.append(f'<rect x="{PAD_X}" y="{cy - ROW_H / 2 + 3:g}" width="{W - 2 * PAD_X}" height="{ROW_H - 6}" rx="8" class="cur-bg"/>')
        p.append(f'<line x1="{TRUNK_X}" y1="{cy:g}" x2="{STUB_X}" y2="{cy:g}" class="trunk"/>')
        label = f'{r["emoji"]} {i + 1}. {r["name"]}'
        if is_cur:
            p.append(f'<text x="{TEXT_X}" y="{cy + 7:g}" class="cur">{esc(label)}</text>')
            p.append(f'<line x1="{ARROW_BASE}" y1="{cy:g}" x2="{ARROW_END}" y2="{cy:g}" class="arrow"/>')
            p.append(f'<polygon points="{ARROW_TIP},{cy:g} {ARROW_BASE},{cy - 7:g} {ARROW_BASE},{cy + 7:g}" class="arrow-head"/>')
            p.append(f'<text x="{LABEL_RIGHT}" y="{cy + 6:g}" class="cur-label" text-anchor="end">📍 本仓库</text>')
        else:
            p.append(f'<text x="{TEXT_X}" y="{cy + 5:g}" class="row">{esc(label)}</text>')
    p.append("</svg>")
    return "\n".join(p) + "\n"


# ---------------------------------------------------------------- README 区块
def render_block(reg: dict, cur: dict) -> str:
    repos, root = reg["repos"], reg["root"]
    idx = next(i for i, r in enumerate(repos) if r["id"] == cur["id"])
    head = f"> 🌲 主仓库 · [{root['name']}（GitHub）]({root['github']})"
    if root.get("gitee"):
        head += f" ｜ [Gitee 镜像]({root['gitee']})"
    siblings = []
    for i, r in enumerate(repos):
        label = f'{r["emoji"]} {i + 1}. {r["name"]}'
        siblings.append(f"**{label}**" if r["id"] == cur["id"] else f"[{label}]({r['github']})")
    lines = [
        f"{MARK_START} — 由 Resources-Forest/tools/gen_nav.py 生成，请勿手动编辑本区块 -->",
        head,
        ">",
        f"> ![资源森林导航 — 当前位于：{idx + 1}. {cur['name']}]({SVG_DIR}/{SVG_NAME})",
        ">",
    ]
    if root.get("site"):  # 导航站（GitHub Pages）；未配置则省略此段
        mirror = f" ｜ [Cloudflare 镜像]({root['site_mirror']})" if root.get("site_mirror") else ""
        lines.append(f"> 🌐 **导航站** · [在线浏览、搜索全部课程与真题]({root['site']}){mirror}（离线版见主仓库 `docs/index.html`）")
        lines.append(">")
    lines.append("> " + " · ".join(siblings))
    lines.append(MARK_END)
    return "\n".join(lines)


# ---------------------------------------------------------------- README 读写（保留原行尾）
def update_readme(path: Path, block: str) -> str:
    raw = path.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    block_lines = block.split("\n")

    s = next((i for i, l in enumerate(lines) if l.startswith(MARK_START)), None)
    e = next((i for i, l in enumerate(lines) if l.startswith(MARK_END)), None)
    if s is not None and e is not None and e >= s:
        if lines[s:e + 1] == block_lines:
            return "unchanged"
        lines = lines[:s] + block_lines + lines[e + 1:]
        action = "replaced"
    else:
        legacy = next((i for i, l in enumerate(lines) if LEGACY_RE.match(l)), None)
        if legacy is not None:                       # 首次迁移：替换旧的手写链接行
            lines = lines[:legacy] + block_lines + lines[legacy + 1:]
            end = legacy + len(block_lines)
            if not (end < len(lines) and lines[end].strip() == ""):
                lines.insert(end, "")
            action = "inserted(legacy line replaced)"
        else:                                        # 无旧链接：插到一级标题之后
            h1 = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
            if h1 is None:
                raise RuntimeError(f"{path}: 未找到一级标题，无法定位导航区块")
            nxt = h1 + 1
            while nxt < len(lines) and lines[nxt].strip() == "":
                nxt += 1
            lines = lines[:h1 + 1] + [""] + block_lines + [""] + lines[nxt:]
            action = "inserted(after H1)"

    new = nl.join(lines)
    if new == raw:
        return "unchanged"
    path.write_bytes(new.encode("utf-8"))
    return action


# ---------------------------------------------------------------- 主流程
def load_registry() -> dict:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    ids = [r["id"] for r in reg["repos"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("nav/repos.json 中存在重复的 id")
    return reg


def run(check_only: bool) -> int:
    reg = load_registry()
    stale = 0
    for cur in reg["repos"]:
        repo_dir = REPOS_DIR / cur["dir"]
        readme = repo_dir / "README.md"
        svg_path = repo_dir / SVG_DIR / SVG_NAME
        if not readme.exists():
            print(f"[skip] {cur['dir']}: 本地不存在或缺少 README.md（{repo_dir}）")
            continue
        svg = render_svg(reg, cur)
        block = render_block(reg, cur)

        if check_only:
            svg_ok = svg_path.exists() and svg_path.read_text(encoding="utf-8") == svg
            raw = readme.read_bytes().decode("utf-8")
            nl = "\r\n" if "\r\n" in raw else "\n"
            block_ok = nl.join(block.split("\n")) in raw and MARK_START in raw
            status = "ok" if (svg_ok and block_ok) else "STALE"
            if not (svg_ok and block_ok):
                stale += 1
            print(f"[{status:^5}] {cur['dir']}  svg={'ok' if svg_ok else 'stale'}  readme={'ok' if block_ok else 'stale'}")
            continue

        svg_path.parent.mkdir(parents=True, exist_ok=True)
        old_svg = svg_path.read_text(encoding="utf-8") if svg_path.exists() else None
        if old_svg != svg:
            svg_path.write_text(svg, encoding="utf-8", newline="\n")
        svg_action = "unchanged" if old_svg == svg else ("written" if old_svg is None else "updated")
        action = update_readme(readme, block)
        print(f"[done ] {cur['dir']}: nav.svg {svg_action}; README {action}")

    if check_only:
        print("\n全部同步" if stale == 0 else f"\n有 {stale} 个子仓库未同步，请运行 python tools/gen_nav.py")
        return 1 if stale else 0
    print("\n完成。请检查各子仓库的 README 与 .github/nav.svg 后自行提交。")
    return 0


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description="生成子仓库 README 顶部导航（总仓库链接 + 树状导航图）")
    ap.add_argument("--check", action="store_true", help="只校验是否同步，不写入文件")
    args = ap.parse_args()
    sys.exit(run(args.check))


if __name__ == "__main__":
    main()
