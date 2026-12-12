#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从仓库里现成的 .amr 包生成 mock 商店目录（catalog.json + files/）。

规则：
  - 扫描全仓库 *.amr，只收带 manifest.json 的包
  - 跳过我们自己产出的目录（pstoredownload / tools/mock_store/files / work/mock_dl）
  - **排除商店本体**（appid 8001782559140681「学习计划」= pstore-glibc-S.amr）
  - 同一 appid 只保留版本号最大的那个
  - 拷贝到 tools/mock_store/files/<appid>__<原名>，按 appName 关键词归类

用法：
    python tools/mock_store/build_catalog.py
    python tools/mock_store/build_catalog.py --dry-run
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FILES = os.path.join(HERE, "files")
CATALOG = os.path.join(HERE, "data", "catalog.json")

# 商店本体，必须排除
STORE_APPIDS = {"8001782559140681"}

# 跳过我们自己的产出
SKIP_PREFIX = (
    os.path.join(REPO, "pstoredownload"),
    os.path.join(REPO, "work", "mock_dl"),
    os.path.join(REPO, "tools", "mock_store", "files"),
)

# 归类关键词（按顺序匹配，命中即止）
CATEGORY_RULES = [
    ("教育", ["学习", "单词", "背词", "查词", "翻译", "英语", "语法", "写作", "拼读",
             "随身听", "词典", "课程", "题", "作业"]),
    ("娱乐", ["QQ", "bili", "Bili", "视频", "音乐", "播放", "Loli", "Media",
             "图片", "小说", "漫画", "游戏"]),
    ("系统服务", ["service", "服务", "探针", "运行时"]),
    ("工具", ["计算器", "浏览器", "商店", "设置", "中心", "记录", "引导", "工具",
             "Tool", "DSH", "myapp", "CVI", "测试", "jsapi", "Cloud", "app"]),
]

# 设为付费的应用（用于验证试用/下单分支）
PAID_NAMES = {"背单词", "AI语法分析", "单词本"}


def ver_key(v):
    out = []
    for part in str(v).replace("-", ".").split("."):
        out.append(int(part) if part.isdigit() else -1)
    return out


def category_of(name):
    for cat, keys in CATEGORY_RULES:
        if any(k in name for k in keys):
            return cat
    return "工具"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan():
    """返回 appid -> (manifest, path, size) 的最新版本。"""
    found = {}
    total = 0
    for root, dirs, names in os.walk(REPO):
        if any(root.startswith(p) for p in SKIP_PREFIX):
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        for fn in names:
            if not fn.lower().endswith(".amr"):
                continue
            path = os.path.join(root, fn)
            try:
                with zipfile.ZipFile(path) as z:
                    if "manifest.json" not in z.namelist():
                        continue
                    m = json.loads(z.read("manifest.json").decode("utf-8"))
            except Exception:
                continue
            if not isinstance(m, dict):
                continue
            appid = str(m.get("appid") or "").strip()
            if not appid or appid in STORE_APPIDS:
                continue
            total += 1
            old = found.get(appid)
            if old is None or ver_key(m.get("version")) > ver_key(old[0].get("version")):
                found[appid] = (m, path, os.path.getsize(path))
    return found, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    apps, total = scan()
    print("扫描到带 manifest 的 amr: %d 个，去重后 %d 个应用（已排除商店本体）" % (total, len(apps)))

    os.makedirs(FILES, exist_ok=True)
    os.makedirs(os.path.dirname(CATALOG), exist_ok=True)

    catalog_apps = []
    for appid, (m, path, size) in sorted(apps.items()):
        name = m.get("appName") or appid
        ver = str(m.get("version") or "1.0.0")
        ext = os.path.splitext(path)[1].lower() or ".amr"
        target = "%s__%s%s" % (appid, re.sub(r"[^0-9A-Za-z_.\-\u4e00-\u9fff]", "_", name), ext)
        dst = os.path.join(FILES, target)

        print("  %-20s %-14s %-10s %7.2fMB  <- %s"
              % (appid, name, ver, size / 1048576, os.path.relpath(path, REPO)))
        if not args.dry_run:
            if not (os.path.exists(dst) and os.path.getsize(dst) == size):
                shutil.copy2(path, dst)

        catalog_apps.append({
            "appid": appid,
            "appName": name,
            "developer": "local",
            "version": ver,
            "category": category_of(name),
            "img": "",
            "is_paid": name in PAID_NAMES,
            "billing_type": "lifetime" if name in PAID_NAMES else "free",
            "can_trial": name in PAID_NAMES,
            "trial_days": 7 if name in PAID_NAMES else 0,
            "period_days": 0,
            "lifetime_price": 12800 if name in PAID_NAMES else 0,
            "authorized": name not in PAID_NAMES,
            "changelog": "本地仓库快照 %s" % ver,
            "changelog_list": [{"version": ver, "date": "2026-12-12", "text": "本地仓库快照"}],
            "file": target,
            "sha256": "" if args.dry_run else sha256_of(dst),
            "size": size,
        })

    if args.dry_run:
        print("dry-run，未写入")
        return 0

    old = {}
    if os.path.exists(CATALOG):
        with open(CATALOG, "r", encoding="utf-8") as f:
            old = json.load(f)

    catalog = {
        "apps": catalog_apps,
        "announcements": old.get("announcements", []),
        "agreements": old.get("agreements", []),
        "sponsor_tiers": old.get("sponsor_tiers", []),
        "cdn_origins": old.get("cdn_origins", ["http://127.0.0.1:8899/files/"]),
    }
    with open(CATALOG, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    print()
    print("写入 %s：%d 个应用，合计 %.1f MB"
          % (CATALOG, len(catalog_apps), sum(a["size"] for a in catalog_apps) / 1048576))
    return 0


if __name__ == "__main__":
    sys.exit(main())
