#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — 资源森林导航站构建器（零依赖，仅 Python 3 标准库）。

用法：
    python tools/site/build.py                 生成 docs/index.html
    python tools/site/build.py --out 其他.html  指定输出路径

输入：
    nav/repos.json        仓库清单（与 tools/gen_nav.py 共用的单一事实来源）
    nav/site.json         站点层文案：口号 / 理念 / 参与方式 / 贡献者 / 推荐阅读 / 分享标签
    repos/<dir>/          各子仓库的本地克隆 —— 只统计 git 已跟踪的文件，保证链接在远端真实存在
    README.md             总仓库 README —— 渲染为"关于"页（序言 / 版本时间线 / 认知分享 / 贡献指南 / 组织结构）
输出：
    docs/index.html       单文件站点：HTML + CSS + JS + 全部数据内联。
                          * 可直接双击打开（file://），无需服务器与网络
                          * 可直接发布到 GitHub Pages（Settings → Pages → Deploy from a branch → main → /docs）

子仓库有更新后，重新运行本脚本即可。
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[2]
REPOS_DIR = Path(os.environ.get("RF_REPOS_DIR") or ROOT / "repos")   # 可用环境变量 RF_REPOS_DIR 指向另一份（如 blobless）克隆
REGISTRY = ROOT / "nav" / "repos.json"
SITE_DIR = Path(__file__).resolve().parent
MAIN_README = ROOT / "README.md"

# 不纳入站点文件的仓库根目录文件 / 前缀
EXCLUDE_TOP_FILES = {"README.md", "LICENSE", ".gitignore"}
EXCLUDE_PREFIXES = (".github/", ".vscode/", ".idea/")

EXAM_RE = re.compile(r"真题|试题|试卷|样卷|模拟卷|考卷")
YEAR_RE = re.compile(r"(?:19|20)\d{2}")
ABOUT_SECTIONS = ("版本时间线", "认知分享", "贡献指南", "统一组织结构")


# ====================================================================== git / 文件系统
def git(repo_dir: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, check=True).stdout.decode("utf-8")


def tracked_files(repo_dir: Path) -> list[tuple[str, int]]:
    """HEAD 中已跟踪的文件及大小（来自 git ls-tree，因此 blobless 克隆无需下载附件也能构建）。"""
    out = git(repo_dir, "ls-tree", "-r", "-l", "-z", "HEAD")
    files = []
    for entry in out.split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        parts = meta.split()
        size = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0   # blob 才有 size
        if path not in EXCLUDE_TOP_FILES and not path.startswith(EXCLUDE_PREFIXES):
            files.append((path, size))
    return files


def owner_repo(url: str) -> tuple[str, str]:
    m = re.match(r"^https?://[^/]+/([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if not m:
        raise SystemExit(f"无法解析仓库地址: {url}")
    return m.group(1), m.group(2)


# ====================================================================== 轻量 Markdown → HTML
_CODE = re.compile(r"`([^`\n]+)`")
_IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^()\s]*(?:\([^()\s]*\)[^()\s]*)*)\)")  # 严格：目标不含空白
# 宽松：相对路径目标允许空格与一层成对括号（README 里常见 "./历年真题/2007春（九院05级 5-2.5-6）A.doc"）
_LINK_REL = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(((?:\.{1,2}/|/)[^()\n]*(?:\([^()\n]*\)[^()\n]*)*)\)")
# CommonMark 尖括号形式：[text](<./带 空格.pdf>)（_inline 已先做 HTML 转义，故匹配 &lt; &gt;）
_LINK_ANGLE = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(&lt;([^<\n]+?)&gt;\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])")
_STRIKE = re.compile(r"~~(.+?)~~")
_H = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_HR = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_LIST = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
_SEP = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
_FENCE = re.compile(r"^\s*(```+|~~~+)")


def _sanitize_tag(line: str) -> str:
    line = re.sub(r"<script\b.*?</script>", "", line, flags=re.I | re.S)
    line = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", line, flags=re.I)
    return re.sub(r"(href|src)\s*=\s*([\"']?)\s*javascript:", r"\1=\2#", line, flags=re.I)


def _inline(text: str, base: str) -> str:
    text = html.escape(text, quote=False)
    codes: list[str] = []

    def keep(m: re.Match) -> str:
        codes.append(f"<code>{m.group(1)}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = _CODE.sub(keep, text)
    text = _IMG.sub(lambda m: f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}" loading="lazy">', text)
    text = _STRIKE.sub(r"<del>\1</del>", text)
    text = _BOLD.sub(r"<strong>\1</strong>", text)
    text = _ITALIC.sub(r"<em>\1</em>", text)

    def link(m: re.Match) -> str:
        label, href = m.group(1), m.group(2)
        href = href.replace("&amp;", "&")
        if re.match(r"^(https?:|mailto:|#)", href):
            return f'<a href="{html.escape(href, quote=True)}" target="_blank" rel="noopener">{label}</a>'
        target = urljoin(base.rstrip("/") + "/", href.split("#")[0]).lstrip("/")
        return f'<a href="#" data-rf-path="{html.escape(target, quote=True)}">{label}</a>'

    text = _LINK_ANGLE.sub(link, text)
    text = _LINK_REL.sub(link, text)
    text = _LINK.sub(link, text)
    for i, c in enumerate(codes):
        text = text.replace(f"\x00{i}\x00", c)
    return text


def _split_row(line: str) -> list[str]:
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def _table(rows: list[str], base: str) -> str:
    head = _split_row(rows[0])
    body = [_split_row(r) for r in rows[2:] if r.strip().strip("|")]
    out = ['<div class="table-wrap"><table><thead><tr>']
    out += [f"<th>{_inline(c, base)}</th>" for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        r = (r + [""] * len(head))[:len(head)]
        out.append("<tr>" + "".join(f"<td>{_inline(c, base)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def _list(lines: list[str], i: int, base: str) -> tuple[str, int]:
    items: list[tuple[int, bool, str, str]] = []  # indent, ordered, text, quote
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n and _LIST.match(lines[j]):
                i = j
                continue
            break
        m = _LIST.match(line)
        if m:
            items.append((len(m.group(1).expandtabs(4)), m.group(2)[0].isdigit(), m.group(3), ""))
            i += 1
        elif line[:1] in (" ", "\t") and items:
            s = line.strip()
            if s.startswith(">"):
                items[-1] = items[-1][:3] + (items[-1][3] + "\n" + re.sub(r"^>\s?", "", s),)
            else:
                items[-1] = items[-1][:2] + (items[-1][2] + "\n" + s, items[-1][3])
            i += 1
        else:
            break

    def build(idx: int, indent: int) -> tuple[str, int]:
        ordered = items[idx][1]
        tag = "ol" if ordered else "ul"
        out = [f"<{tag}>"]
        while idx < len(items) and items[idx][0] >= indent and items[idx][1] == ordered:
            ind, _, text, quote = items[idx]
            if ind > indent:
                sub, idx = build(idx, ind)
                out[-1] = out[-1][: -len("</li>")] + sub + "</li>"
                continue
            body = _inline(text, base)
            if quote:
                body += f"<blockquote>{_inline(quote, base)}</blockquote>"
            out.append(f"<li>{body}</li>")
            idx += 1
        out.append(f"</{tag}>")
        return "".join(out), idx

    rendered, nxt = build(0, items[0][0] if items else 0)
    return rendered, i


def _starts_block(line: str) -> bool:
    s = line.lstrip()
    return bool(s.startswith((">", "<details", "</details", "<summary", "</summary", "<!--")) or _H.match(line) or _HR.match(line) or _LIST.match(line) or _FENCE.match(line))


def md_to_html(src: str, base: str = "") -> str:
    """把 README 用到的 Markdown 子集渲染为 HTML。相对链接解析为仓库内路径并以 data-rf-path 标记，由前端按镜像生成真实地址。"""
    lines = src.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        fm = _FENCE.match(line)
        if fm:
            fence = fm.group(1)
            lang = line.strip()[len(fence):].strip()
            buf: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith(fence):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{html.escape(lang.split("-")[0], quote=True)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(buf), quote=False)}</code></pre>")
            continue
        if line.lstrip().startswith("<"):
            out.append(_sanitize_tag(line))
            i += 1
            continue
        m = _H.match(line)
        if m:
            level = len(m.group(1))
            out.append(f"<h{level}>{_inline(m.group(2), base)}</h{level}>")
            i += 1
            continue
        if _HR.match(line):
            out.append("<hr>")
            i += 1
            continue
        if line.lstrip().startswith(">"):
            buf = []
            while i < n and lines[i].lstrip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append(f"<blockquote>{md_to_html(chr(10).join(buf), base)}</blockquote>")
            continue
        if _LIST.match(line):
            rendered, i = _list(lines, i, base)
            out.append(rendered)
            continue
        if "|" in line and i + 1 < n and _SEP.match(lines[i + 1]):
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(lines[i])
                i += 1
            out.append(_table(rows, base))
            continue
        buf = [line]
        i += 1
        while i < n and lines[i].strip() and not _starts_block(lines[i]):
            buf.append(lines[i])
            i += 1
        out.append(f"<p>{_inline(chr(10).join(buf), base)}</p>")
    return "\n".join(out)


# ====================================================================== 展示文本清洗
_URL_RE = re.compile(r"https?://[^\s\"'<>)]+")
_EMOJI_RANGES = [(0x1F000, 0x1F02F), (0x1F300, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF), (0x2139, 0x2139), (0x3030, 0x3030), (0xFE0F, 0xFE0F), (0x200D, 0x200D)]
_EMOJI_RE = re.compile("[" + "".join(f"{chr(a)}-{chr(b)}" for a, b in _EMOJI_RANGES) + "]+")
_NUDT_RE = re.compile(r"(?<![A-Za-z0-9])[Nn][Uu][Dd][Tt](?![A-Za-z])")


def scrub(text: str, collapse: bool = False) -> str:
    """站点展示文本清洗：去掉 NUDT / 国防科技大学 字样与 emoji。
    URL（含账号名 nudter2006、文件路径）原样保留；collapse=True 时顺手压掉因删 emoji 留下的连续空格（仅用于纯文本字段）。"""
    if not text:
        return text
    out = []
    for i, part in enumerate(_URL_RE.split(text)):
        if i % 2:
            out.append(part)
            continue
        part = (part.replace("NUDT 资源森林", "资源森林").replace("NUDT Learning Resources", "Learning Resources")
                    .replace("国防科技大学", "本校"))
        part = _NUDT_RE.sub("本校", part)
        part = _EMOJI_RE.sub("", part)
        if collapse:
            part = re.sub(r"\s{2,}", " ", part).strip()
        out.append(part)
    return "".join(out)


def scrub_tree(obj, skip_keys=("emoji", "code", "src", "href", "url", "issueUrl", "provider", "_comment")):
    """递归清洗字典/列表中的字符串值（跳过 URL 类字段与 emoji 字段）。"""
    if isinstance(obj, dict):
        return {k: (v if k in skip_keys else scrub_tree(v, skip_keys)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub_tree(v, skip_keys) for v in obj]
    if isinstance(obj, str):
        return scrub(obj)
    return obj


# ====================================================================== README 元信息解析
def strip_md(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return re.sub(r"[*_`]+", "", s).strip()


def repo_readme_meta(text: str) -> dict:
    lines = text.replace("\r\n", "\n").split("\n")
    title = next((re.sub(r"^#\s+", "", l).strip() for l in lines if l.startswith("# ")), "")
    body, in_nav = [], False
    for l in lines:
        if l.startswith("<!-- RFOREST-NAV:START"):
            in_nav = True
        if in_nav:
            if l.startswith("<!-- RFOREST-NAV:END"):
                in_nav = False
            continue
        body.append(l)

    desc, credits, notes, started = [], [], [], False
    for l in body:
        if not started:
            started = l.startswith("# ")
            continue
        if l.startswith(("## ", "```", "|", "<details", "<details>", "---")):
            break
        s = l.strip()
        if not s:
            continue
        if s.startswith(">"):
            t = re.sub(r"^>\s*", "", s).strip()
            if t:
                desc.append(t)
        elif re.match(r"^BY\b", s, re.I):
            credits.append(s)
        else:
            notes.append(s)

    # "课程总览"类表格：表头含"课程"
    overview = []
    for k in range(len(lines) - 1):
        if "|" in lines[k] and _SEP.match(lines[k + 1]):
            head = _split_row(lines[k])
            if any("课程" in h for h in head):
                rows, j = [], k + 2
                while j < len(lines) and "|" in lines[j] and lines[j].strip():
                    rows.append(_split_row(lines[j]))
                    j += 1
                for r in rows:
                    r = (r + [""] * len(head))[: len(head)]
                    rec = {"name": strip_md(r[0])}
                    for h, c in zip(head[1:], r[1:]):
                        h, c = h.strip(), strip_md(c)
                        if "学期" in h:
                            rec["term"] = c
                        elif "说明" in h or "简介" in h:
                            rec["desc"] = c
                        elif "状态" in h:
                            rec["status"] = c
                    overview.append(rec)
                break
    return {
        "title": title or "资源",
        "description": strip_md(" ".join(desc)),
        "credits": " ".join(credits),
        "notes": notes,
        "overview": overview,
    }


def course_readme(text: str) -> tuple[str, str, str]:
    """返回 (去掉一级标题后的 HTML, 学期, 简述)。"""
    m = re.search(r"学期[：:]\s*\**([^\n*]+)", text)
    term = strip_md(m.group(1)) if m else ""
    body = re.sub(r"^#\s+[^\n]+\n?", "", text.replace("\r\n", "\n"), count=1)
    rendered = md_to_html(body)
    plain = re.sub(r"<[^>]+>", " ", re.sub(r"<(pre|table|ul|ol)>.*?</\1>", " ", rendered, flags=re.S))   # 摘要只取正文段落
    brief = re.sub(r"\s+", " ", html.unescape(plain)).strip()
    brief = re.sub(r"[├└│─]+", " ", brief)
    brief = re.sub(r"\s{2,}", " ", brief).strip()
    return rendered, term, brief[:120]


# ====================================================================== 扫描
def scan_repo(reg_root: dict, r: dict) -> dict:
    repo_dir = REPOS_DIR / r["dir"]
    if not repo_dir.exists():
        print(f"[warn] 本地不存在 {repo_dir}，已跳过", file=sys.stderr)
        return {**r, "missing": True}
    branch = git(repo_dir, "branch", "--show-current").strip() or "main"
    files = tracked_files(repo_dir)

    owner, repo = owner_repo(r["github"])
    gitee_owner = gitee_repo = None
    if r.get("gitee"):
        gitee_owner, gitee_repo = owner_repo(r["gitee"])

    readme_path = repo_dir / "README.md"
    meta = repo_readme_meta(readme_path.read_text(encoding="utf-8")) if readme_path.exists() else repo_readme_meta("# 资源")
    by_name = {o["name"]: o for o in meta["overview"]}

    courses: dict[str, list] = {}
    root_files: list = []
    for f, size in files:   # 大小来自 git ls-tree；本地有文件时以磁盘为准
        parts = f.split("/")
        if (repo_dir / f).exists():
            try:
                size = os.path.getsize(repo_dir / f)
            except OSError:
                pass
        if len(parts) == 1:
            root_files.append([parts[0], size])
        else:
            courses.setdefault(parts[0], []).append(["/".join(parts[1:]), size])

    course_list = []
    for name, flist in courses.items():
        readme_html, term, brief = "", "", ""
        readme_rel = "README.md"
        if any(p == readme_rel for p, _ in flist):
            try:
                readme_html, term, brief = course_readme((repo_dir / name / "README.md").read_text(encoding="utf-8"))
            except Exception as exc:  # 文件损坏/编码问题不应拖垮整站
                print(f"[warn] 读取 {r['dir']}/{name}/README.md 失败: {exc}", file=sys.stderr)
        ov = by_name.get(name, {})
        course_list.append({
            "name": name,
            "files": flist,
            "readme": readme_html,
            "term": term or ov.get("term", ""),
            "desc": ov.get("desc", "") or brief,
            "status": ov.get("status", ""),
        })

    # 课程顺序：优先跟随 README 总览表，其余按名称追加
    order = [o["name"] for o in meta["overview"] if o["name"] in courses]
    course_list.sort(key=lambda c: (order.index(c["name"]) if c["name"] in order else len(order), c["name"]))

    return {
        "id": r["id"], "name": r["name"], "github": r["github"], "gitee": r.get("gitee"),
        "owner": owner, "repo": repo, "giteeOwner": gitee_owner, "giteeRepo": gitee_repo, "branch": branch,
        "title": meta["title"], "description": meta["description"], "credits": meta["credits"], "notes": meta["notes"],
        "overview": meta["overview"], "rootFiles": root_files, "courses": course_list,
    }


def about_from_main_readme(text: str) -> dict:
    lines = text.replace("\r\n", "\n").split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith("## ")]
    # 顶部的「导航站」链接行不是正文，排除在序言与引言之外
    intro = [l for l in lines[: heads[0]] if not l.startswith("|") and not l.startswith("# ") and not l.startswith("> **导航站**")]
    sections = []
    for k, start in enumerate(heads):
        title = re.sub(r"^##\s+", "", lines[start]).strip()
        end = heads[k + 1] if k + 1 < len(heads) else len(lines)
        if any(w in title for w in ABOUT_SECTIONS):
            sections.append({"title": title, "html": md_to_html("\n".join(lines[start + 1: end]))})
    m = re.search(r"更新[:：]\s*([\d-]+)", text)
    qm = re.search(r"^>\s*(?!>\s*$)(.+?)\s*$", "\n".join(intro), re.M)
    return {"intro": md_to_html("\n".join(intro)), "sections": sections,
            "updated": m.group(1) if m else "", "quote": strip_md(qm.group(1)) if qm else ""}


# ====================================================================== 组装
def js_json(data) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


COUNT_JS = (SITE_DIR / "vendor" / "count.js").read_text(encoding="utf-8")  # GoatCounter 官方 count.js（ISC），自托管：CDN gc.zgo.at 在国内不可达，子域名 /count.js 返回 404


def analytics_tag(cfg: dict) -> str:
    """按 nav/site.json 的 analytics 配置注入统计脚本；未配置则返回空串（零外部请求）。
    注入后定义 window.__rfTrack(event, path)，前端在外链点击时调用；no_onload 由前端在路由切换时按哈希路径上报 PV。"""
    provider, code = (cfg or {}).get("provider", "none"), (cfg or {}).get("code", "")
    if not code or provider == "none":
        return ""
    code = html.escape(code, quote=True)
    if provider == "goatcounter":
        assert "</script" not in COUNT_JS.lower()
        return (f'<script data-goatcounter="https://{code}.goatcounter.com/count" data-goatcounter-settings=\'{{"no_onload":true}}\'>{COUNT_JS}</script>'
                '<script>window.__rfTrack=function(ev,path){if(window.goatcounter)goatcounter.count({path:path,title:ev,event:true});};</script>')
    if provider == "umami":
        src = html.escape((cfg or {}).get("src", "https://cloud.umami.is/script.js"), quote=True)
        return (f'<script defer src="{src}" data-website-id="{code}"></script>'
                '<script>window.__rfTrack=function(ev,path){if(window.umami)umami.track(ev,{path:path});};</script>')
    return ""


# 计数跳转页：go.html?u=<raw 地址> —— 先记一条 download 事件，再跳转到 GitHub / Gitee 下载；仅允许白名单主机，防止被当作开放重定向。
GO_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>正在跳转到下载地址… · 资源森林</title>
<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;font:15px/1.7 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;color:#525252;background:#fff}main{text-align:center}a{color:#0a0a0a}</style>
{{ANALYTICS}}
</head>
<body>
<main>
<p id="msg">正在跳转到下载地址…</p>
<p><a id="fallback" rel="noopener">没有自动跳转？点这里</a></p>
</main>
<script>
(function () {
  var allowed = /(^|\\.)(github\\.com|githubusercontent\\.com|gitee\\.com)$/;
  var u = new URLSearchParams(location.search).get('u') || '', target = null;
  try { target = new URL(u); } catch (e) {}
  if (!target || !allowed.test(target.hostname)) {
    document.getElementById('msg').textContent = '无效的下载链接。';
    var f = document.getElementById('fallback'); f.parentNode.removeChild(f);
    return;
  }
  var a = document.getElementById('fallback'); a.href = target.href; a.target = '_blank';
  var label; try { label = decodeURIComponent(target.pathname); } catch (e) { label = target.pathname; }
  function go() { location.replace(target.href); }
  if (!window.__rfTrack) { go(); return; }
  // count.js 为异步加载：最多等 1.2 秒让它就绪，再发事件并跳转
  var tries = 0;
  (function send() {
    if (window.goatcounter || window.umami || tries >= 8) {
      try {
        window.__rfTrack('download', label);                                                   // 事件：按文件统计
        if (window.goatcounter) goatcounter.count({ path: '/download', title: label.slice(label.lastIndexOf('/') + 1), event: false });  // 页面浏览：供公开计数接口 /counter/download.json 汇总
      } catch (e) {}
      setTimeout(go, 350);
      return;
    }
    tries++; setTimeout(send, 150);
  })();
})();
</script>
</body>
</html>
"""


def latest_traffic() -> dict:
    """读取 nav/traffic.csv（由 tools/traffic.py 每天追加）中每个仓库最新一天的 GitHub 近 14 天浏览 / clone。"""
    path = ROOT / "nav" / "traffic.csv"
    if not path.exists():
        return {}
    latest: dict[str, dict] = {}
    import csv as _csv
    with path.open(encoding="utf-8", newline="") as f:
        for row in _csv.DictReader(f):
            if row.get("views") == "":
                continue
            if row["repo"] not in latest or row["date"] > latest[row["repo"]]["date"]:
                latest[row["repo"]] = {"date": row["date"], "views": int(row["views"]), "uniques": int(row["unique_viewers"]),
                                       "clones": int(row["clones"]), "uniqueCloners": int(row["unique_cloners"])}
    return latest


def cumulative_traffic() -> dict:
    """读取 nav/traffic_daily.csv（逐日明细，永久累计）→ 每仓库与合计的累计浏览 / clone。"""
    path = ROOT / "nav" / "traffic_daily.csv"
    if not path.exists():
        return {}
    import csv as _csv
    agg: dict[str, dict] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in _csv.DictReader(f):
            a = agg.setdefault(r["repo"], {"since": r["date"], "until": r["date"], "views": 0, "uniques": 0, "clones": 0, "uniqueCloners": 0})
            a["since"], a["until"] = min(a["since"], r["date"]), max(a["until"], r["date"])
            key = ("views", "uniques") if r["kind"] == "views" else ("clones", "uniqueCloners")
            a[key[0]] += int(r["count"]); a[key[1]] += int(r["uniques"])
    total = {"since": min(a["since"] for a in agg.values()), "until": max(a["until"] for a in agg.values()),
             "repos": len(agg), "views": 0, "uniques": 0, "clones": 0, "uniqueCloners": 0}
    for a in agg.values():
        for k in ("views", "uniques", "clones", "uniqueCloners"):
            total[k] += a[k]
    agg["root_total"] = total
    return agg


CACHE = ROOT / "nav" / "site-data.json"   # 子仓库扫描结果缓存（课程 / 文件 / README），GitHub Actions 无需克隆子仓库即可重建站点


def load_or_scan_repos(reg: dict) -> list[dict]:
    """本地有完整克隆时扫描并刷新缓存；否则（如 GitHub Actions）直接使用缓存。"""
    have_all = all((REPOS_DIR / r["dir"] / ".git").exists() for r in reg["repos"])
    if have_all:
        repos = [scan_repo(reg["root"], r) for r in reg["repos"]]
        CACHE.write_text(json.dumps(repos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
        return repos
    if CACHE.exists():
        print(f"[cache] 未找到完整的 repos/ 克隆，使用 {CACHE.relative_to(ROOT)}（{CACHE.stat().st_size // 1024} KB）；子仓库内容有变化时请在本地重新构建以刷新缓存")
        return json.loads(CACHE.read_text(encoding="utf-8"))
    raise SystemExit("既没有 repos/ 完整克隆，也没有 nav/site-data.json 缓存，无法构建")


def build(out_path: Path) -> None:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    repos = load_or_scan_repos(reg)
    traffic = latest_traffic()
    cum = cumulative_traffic()
    for r in repos:
        r["traffic"] = traffic.get(r["id"])
        r["trafficCumulative"] = cum.get(r["id"])
    # 8 个仓库合计（首页显示）：GitHub 近 14 天浏览 / clone，来自 nav/traffic.csv 最新快照
    rows = [traffic[k] for k in traffic]
    traffic_total = None
    if rows:
        traffic_total = {"date": max(x["date"] for x in rows), "repos": len(rows),
                         "views": sum(x["views"] for x in rows), "uniques": sum(x["uniques"] for x in rows),
                         "clones": sum(x["clones"] for x in rows), "uniqueCloners": sum(x["uniqueCloners"] for x in rows)}
    about = about_from_main_readme(MAIN_README.read_text(encoding="utf-8"))
    site_path = ROOT / "nav" / "site.json"          # 站点层文案：口号 / 理念 / 参与 / 贡献者 / 推荐
    site = json.loads(site_path.read_text(encoding="utf-8")) if site_path.exists() else {}
    site.pop("_comment", None)
    data = {
        "generatedAt": dt.date.today().isoformat(),
        "root": {**reg["root"], "traffic": traffic.get("root"), "trafficTotal": traffic_total, "trafficCumulative": cum.get("root_total")},
        "about": scrub_tree(about),
        "site": scrub_tree(site),
        "repos": repos,
    }
    # 仓库 / 课程层：README 来源的展示文本清洗（纯文本字段顺带压掉删 emoji 留下的空格）；名称、路径、链接一律不动
    for r in repos:
        for k in ("title", "description", "credits"):
            r[k] = scrub(r[k], True)
        r["notes"] = [scrub(n, True) for n in r["notes"]]
        r["overview"] = [{k: scrub(v, True) for k, v in o.items()} for o in r["overview"]]
        for c in r["courses"]:
            c["readme"] = scrub(c["readme"])
            for k in ("term", "desc", "status"):
                c[k] = scrub(c[k], True)
    tpl = (SITE_DIR / "template.html").read_text(encoding="utf-8")
    css = (SITE_DIR / "style.css").read_text(encoding="utf-8")
    app = (SITE_DIR / "app.js").read_text(encoding="utf-8")
    og = site.get("og", {})
    page = (tpl.replace("/*__STYLE__*/", css)
               .replace("/*__DATA__*/", js_json(data))
               .replace("/*__APP__*/", app)
               .replace("{{GENERATED}}", data["generatedAt"])
               .replace("{{OG_TITLE}}", html.escape(og.get("title", "NUDT 资源森林"), quote=True))
               .replace("{{OG_DESCRIPTION}}", html.escape(og.get("description", ""), quote=True))
               .replace("{{ANALYTICS}}", analytics_tag(site.get("analytics"))))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8", newline="\n")
    # 计数跳转页与站点同目录（导航站的「下载」链接经由它记录 download 事件后再跳转）
    go_path = out_path.parent / "go.html"
    go_path.write_text(GO_TEMPLATE.replace("{{ANALYTICS}}", analytics_tag(site.get("analytics"))), encoding="utf-8", newline="\n")

    n_courses = sum(len(r["courses"]) for r in repos)
    n_files = sum(len(c["files"]) for r in repos for c in r["courses"]) + sum(len(r["rootFiles"]) for r in repos)
    shown = out_path.relative_to(ROOT) if ROOT in out_path.parents else out_path
    print(f"已生成 {shown}  ({out_path.stat().st_size / 1024:.0f} KB) + {go_path.name}")
    print(f"  仓库 {len(repos)} · 课程 {n_courses} · 文件 {n_files}")
    for r in repos:
        print(f"  - {r['name']}: {len(r['courses'])} 课程 / {sum(len(c['files']) for c in r['courses']) + len(r['rootFiles'])} 文件  (branch {r['branch']})")


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description="构建资源森林导航站（单文件 HTML）")
    ap.add_argument("--out", default=str(ROOT / "docs" / "index.html"), help="输出文件路径（默认 docs/index.html）")
    build(Path(ap.parse_args().out))


if __name__ == "__main__":
    main()
