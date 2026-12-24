#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
traffic.py — 拉取主仓库与各子仓库的 GitHub Traffic（近 14 天浏览 / clone），追加到 nav/traffic.csv。

用法：
    python tools/traffic.py              拉取一次并写入 nav/traffic.csv（同一天重复运行会覆盖当天记录）
    python tools/traffic.py --install    注册 Windows 计划任务「Resources-Forest Traffic」，每天 09:30 自动拉取
    python tools/traffic.py --uninstall  删除该计划任务

说明：
    * GitHub 只提供仓库级、滚动 14 天的 views / clones，不提供单文件下载量；本脚本按天把快照存进 CSV，
      站点构建时读取每个仓库最新一行，显示在仓库页（「GitHub 近 14 天浏览 / clone」）。
    * Traffic API 要求对该仓库有 push 权限。脚本按 ACCOUNTS 顺序尝试本机 gh 已登录的账号（见下方列表），
      用第一个有权限的账号拉取；全部无权限的仓库记为空并在输出中标注。
    * Gitee 没有对应的下载量接口，不拉取。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "nav" / "repos.json"
CSV = ROOT / "nav" / "traffic.csv"
TASK_NAME = "Resources-Forest Traffic"
# 多账号：按顺序尝试，用第一个对该仓库有 push 权限的账号（本机 gh 需已登录这些账号）
ACCOUNTS = ["nudter2006", "geekChen01"]


def gh_json(path: str, account: str | None = None):
    """调用 gh api；指定 account 时用 `gh auth token --user` 取该账号的令牌（GH_TOKEN 优先于当前活跃账号）。"""
    env = dict(os.environ)
    if account:
        tok = subprocess.run(["gh", "auth", "token", "--user", account], capture_output=True, text=True, encoding="utf-8")
        if tok.returncode != 0 or not tok.stdout.strip():
            return None, f"no token for {account}"
        env["GH_TOKEN"] = tok.stdout.strip()
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", env=env)
    if out.returncode != 0:
        return None, (out.stderr or "").strip().splitlines()[-1] if (out.stderr or "").strip() else "error"
    return json.loads(out.stdout), None


def owner_repo(url: str) -> str:
    m = re.match(r"^https?://[^/]+/([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return f"{m.group(1)}/{m.group(2)}" if m else ""


def targets() -> list[tuple[str, str]]:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    items = [("root", owner_repo(reg["root"]["github"]))]
    items += [(r["id"], owner_repo(r["github"])) for r in reg["repos"]]
    return [(rid, slug) for rid, slug in items if slug]


def fetch() -> list[dict]:
    today = dt.date.today().isoformat()
    rows = []
    for rid, slug in targets():
        views = clones = None
        used, err = "", ""
        for account in ACCOUNTS:
            views, err1 = gh_json(f"repos/{slug}/traffic/views", account)
            clones, err2 = gh_json(f"repos/{slug}/traffic/clones", account)
            err = err1 or err2 or ""
            if views is not None and clones is not None:
                used = account
                break
        if views is None or clones is None:
            print(f"  - {slug:<48} 全部账号无权限或失败：{err[:60]}")
            rows.append({"date": today, "repo": rid, "slug": slug, "views": "", "unique_viewers": "", "clones": "", "unique_cloners": ""})
            continue
        print(f"  - {slug:<48} [{used}] 浏览 {views['count']:>5}（独立 {views['uniques']:>4}）  clone {clones['count']:>4}（独立 {clones['uniques']:>3}）")
        rows.append({"date": today, "repo": rid, "slug": slug, "views": views["count"], "unique_viewers": views["uniques"], "clones": clones["count"], "unique_cloners": clones["uniques"]})
    return rows


def merge(rows: list[dict]) -> None:
    fields = ["date", "repo", "slug", "views", "unique_viewers", "clones", "unique_cloners"]
    existing: list[dict] = []
    if CSV.exists():
        with CSV.open(encoding="utf-8", newline="") as f:
            existing = [r for r in csv.DictReader(f) if r.get("date") != rows[0]["date"]]
    with CSV.open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        for r in sorted(existing, key=lambda x: (x["date"], x["repo"])) + rows:
            wr.writerow({k: r.get(k, "") for k in fields})


def install_task() -> None:
    python = Path(sys.executable)
    script = Path(__file__).resolve()
    cmd = f'"{python}" "{script}"'
    r = subprocess.run(["schtasks", "/Create", "/F", "/SC", "DAILY", "/ST", "09:30", "/TN", TASK_NAME, "/TR", cmd],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or r.stderr).strip())
    if r.returncode != 0:
        sys.exit(r.returncode)


def uninstall_task() -> None:
    r = subprocess.run(["schtasks", "/Delete", "/F", "/TN", TASK_NAME], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or r.stderr).strip())


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description="拉取 GitHub Traffic（近 14 天浏览 / clone）")
    ap.add_argument("--install", action="store_true", help="注册每天 09:30 的计划任务")
    ap.add_argument("--uninstall", action="store_true", help="删除计划任务")
    a = ap.parse_args()
    if a.uninstall:
        uninstall_task(); return
    if a.install:
        install_task()
    print(f"[{dt.date.today().isoformat()}] 拉取 GitHub Traffic …")
    merge(fetch())
    print(f"已写入 {CSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
