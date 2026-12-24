#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
traffic.py — 拉取主仓库与各子仓库的 GitHub Traffic，保存两份文件：

    nav/traffic.csv         每天一行/仓库：近 14 天浏览 / clone 快照（站点仓库页显示）
    nav/traffic_daily.csv   逐日明细（date, repo, kind, count, uniques），按天覆盖写入 → 永久累计，不受 GitHub 14 天窗口限制

用法：
    python tools/traffic.py              拉取一次并写入（同一天重复运行会覆盖当天记录）
    python tools/traffic.py --commit     拉取后重建站点并 commit + push，让线上累计数字更新
    python tools/traffic.py --summary    打印累计汇总
    python tools/traffic.py --install    注册 Windows 计划任务「Resources-Forest Traffic」，每天 09:30 自动拉取
    python tools/traffic.py --uninstall  删除计划任务

说明：
    * GitHub 只提供仓库级、滚动 14 天的 views / clones（没有单文件下载量）。每日快照让 14 天窗口在过期前被"定格"：
      只要两次拉取间隔不超过 13 天，逐日历史就不会断（当天为部分数据，次日会被覆盖为最终值）。
    * Traffic API 要求对该仓库有 push 权限。脚本按 ACCOUNTS 顺序尝试本机 gh 已登录的账号，用第一个有权限的账号。
    * Gitee 没有对应的接口，不拉取（镜像数据由 nav/site.json 的 giteeStats 人工录入）。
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
DAILY = ROOT / "nav" / "traffic_daily.csv"
TASK_NAME = "Resources-Forest Traffic"
# 多账号：按顺序尝试，用第一个对该仓库有 push 权限的账号（本机 gh 需已登录这些账号）
ACCOUNTS = ["nudter2006", "geekChen01"]


def git(*args: str) -> None:
    subprocess.run(["git", *args], cwd=ROOT, check=True)


def account_token(account: str) -> str | None:
    """账号令牌：优先环境变量 GH_TOKEN_<账号大写>（GitHub Actions secrets），否则用本机 gh 已登录账号。"""
    env_key = "GH_TOKEN_" + re.sub(r"[^A-Z0-9]", "_", account.upper())
    if os.environ.get(env_key):
        return os.environ[env_key]
    tok = subprocess.run(["gh", "auth", "token", "--user", account], capture_output=True, text=True, encoding="utf-8")
    return tok.stdout.strip() if tok.returncode == 0 and tok.stdout.strip() else None


def gh_json(path: str, account: str | None = None):
    """调用 gh api；指定 account 时用该账号的令牌（GH_TOKEN 优先于当前活跃账号）。"""
    env = dict(os.environ)
    if account:
        token = account_token(account)
        if not token:
            return None, f"no token for {account}"
        env["GH_TOKEN"] = token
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


def fetch() -> tuple[list[dict], list[dict]]:
    """返回 (14 天快照行, 逐日明细行)。"""
    today = dt.date.today().isoformat()
    rows, daily = [], []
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
        for kind, series in (("views", views.get("views", [])), ("clones", clones.get("clones", []))):
            for pt in series:
                day = str(pt.get("timestamp", ""))[:10]
                if len(day) == 10:
                    daily.append({"date": day, "repo": rid, "kind": kind, "count": pt.get("count", 0), "uniques": pt.get("uniques", 0)})
    return rows, daily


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


def merge_daily(daily: list[dict]) -> int:
    """按 (date, repo, kind) 覆盖写入逐日明细；返回总行数。"""
    fields = ["date", "repo", "kind", "count", "uniques"]
    table: dict[tuple, dict] = {}
    if DAILY.exists():
        with DAILY.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                table[(r["date"], r["repo"], r["kind"])] = {k: r.get(k, "") for k in fields}
    for d in daily:
        table[(d["date"], d["repo"], d["kind"])] = d
    with DAILY.open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        for key in sorted(table):
            wr.writerow(table[key])
    return len(table)


def summary() -> None:
    if not DAILY.exists():
        print("尚无逐日数据"); return
    agg: dict[str, dict] = {}
    with DAILY.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            a = agg.setdefault(r["repo"], {"views": 0, "uniques": 0, "clones": 0, "unique_cloners": 0, "since": r["date"], "until": r["date"]})
            a["since"], a["until"] = min(a["since"], r["date"]), max(a["until"], r["date"])
            if r["kind"] == "views": a["views"] += int(r["count"]); a["uniques"] += int(r["uniques"])
            else: a["clones"] += int(r["count"]); a["unique_cloners"] += int(r["uniques"])
    print(f"{'仓库':<16}{'起':>11}{'止':>11}{'浏览':>8}{'独立':>7}{'clone':>7}")
    tot = {"views": 0, "uniques": 0, "clones": 0, "unique_cloners": 0}
    for rid, a in agg.items():
        print(f"{rid:<16}{a['since']:>11}{a['until']:>11}{a['views']:>8}{a['uniques']:>7}{a['clones']:>7}")
        for k in tot: tot[k] += a[k]
    print(f"{'合计':<16}{'':>22}{tot['views']:>8}{tot['uniques']:>7}{tot['clones']:>7}")


def install_task() -> None:
    """注册每天 09:30 的计划任务，带 --commit：拉取 → 重建站点 → commit + push（线上累计数字零手工更新）。"""
    python = Path(sys.executable)
    script = Path(__file__).resolve()
    cmd = f'"{python}" "{script}" --commit'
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
    ap = argparse.ArgumentParser(description="拉取 GitHub Traffic（近 14 天浏览 / clone），逐日累计")
    ap.add_argument("--install", action="store_true", help="注册每天 09:30 的计划任务")
    ap.add_argument("--uninstall", action="store_true", help="删除计划任务")
    ap.add_argument("--summary", action="store_true", help="打印逐日累计汇总")
    ap.add_argument("--commit", action="store_true", help="拉取后重建站点并 commit + push（让线上的累计数字随之更新）")
    a = ap.parse_args()
    if a.uninstall:
        uninstall_task(); return
    if a.install:
        install_task()
    if a.summary:
        summary(); return
    print(f"[{dt.date.today().isoformat()}] 拉取 GitHub Traffic …")
    rows, daily = fetch()
    merge(rows)
    n = merge_daily(daily)
    print(f"已写入 {CSV.relative_to(ROOT)}；逐日明细 {DAILY.relative_to(ROOT)}（{n} 行）")
    if a.commit:
        subprocess.run([sys.executable, str(ROOT / "tools" / "site" / "build.py")], cwd=ROOT, check=True)
        git("add", "nav/traffic.csv", "nav/traffic_daily.csv", "docs/index.html", "docs/go.html")
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode != 0:   # 有变化才提交
            git("commit", "-q", "-m", f"chore: 流量数据更新（{dt.date.today().isoformat()}）")
            git("push", "origin", "main")
            print("已提交并推送，站点将在约 1 分钟后更新")
        else:
            print("无变化，跳过提交")


if __name__ == "__main__":
    main()
