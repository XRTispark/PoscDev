"""amr_lint —— 按官方 .amr 规范校验一个安装包。

规范来自 99 个官方包（6691 个受签文件）交叉验证：

    manifest.json 顶层字段
        appName   必填  string
        version   必填  string
        appid     必填  string
        icon      可选  string，指向包内图片（2/99 官方包缺这个文件，容错）
        quickjs   可选  {version:"20200705", bigNum:bool}；部分老包为 null/缺失
        props     可选  {addDesktop, supportUnInstall, Preload, Bootup, desc,
                         supportCleanUp, cleanUpThreshold, hidden, showInList}
        meta      可选  {otaVersion}
        single-js-bundle  可选  true 表示单文件 app.js
        cert      必填  {相对路径: {size:int, md5:hex32}}，覆盖除 manifest.json 外全部文件

    .js.bin 首字节必须是 0x01（qjsc20200705 产物）
    打包用 deflate；zip 内路径用 / 分隔，不能用反斜杠

用法：
    python amr_lint.py <file.amr|dir> [...]     校验
    python amr_lint.py --stats <dir>            统计一批包的分布
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import zipfile

TOP_KEYS = {"appName", "version", "appid", "icon", "quickjs", "props", "meta",
            "single-js-bundle", "cert"}
REQUIRED = ("appName", "version", "appid", "cert")
PROPS_KEYS = {"addDesktop", "supportUnInstall", "Preload", "Bootup", "desc",
              "supportCleanUp", "cleanUpThreshold", "hidden", "showInList"}


def md5(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def lint(path: str) -> dict:
    """返回 {ok, errors[], warnings[], info{}}。"""
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {}

    if not zipfile.is_zipfile(path):
        return {"ok": False, "errors": ["不是 zip"], "warnings": [], "info": {}}

    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        info["files"] = len(names)
        info["bytes"] = os.path.getsize(path)

        if z.testzip() is not None:
            errors.append("zip CRC 校验失败")
        if "manifest.json" not in names:
            return {"ok": False, "errors": errors + ["缺 manifest.json"],
                    "warnings": warnings, "info": info}
        if any("\\" in n for n in names):
            errors.append("zip 内路径含反斜杠")

        try:
            m = json.loads(z.read("manifest.json").decode("utf-8"))
        except Exception as e:
            return {"ok": False, "errors": errors + ["manifest.json 解析失败: %s" % e],
                    "warnings": warnings, "info": info}

        info.update({"appName": m.get("appName"), "version": m.get("version"),
                     "appid": m.get("appid")})

        for k in REQUIRED:
            if not m.get(k):
                errors.append("缺必填字段 %s" % k)
        unknown = set(m) - TOP_KEYS
        if unknown:
            warnings.append("未知顶层字段: %s" % ", ".join(sorted(unknown)))
        if m.get("props"):
            up = set(m["props"]) - PROPS_KEYS
            if up:
                warnings.append("未知 props 键: %s" % ", ".join(sorted(up)))

        cert = m.get("cert") or {}
        info["cert"] = len(cert)
        if not cert:
            errors.append("cert 为空")

        file_set = set(names) - {"manifest.json"}
        for n, meta in cert.items():
            if n not in names:
                errors.append("cert 列了不存在的文件: %s" % n)
                continue
            b = z.read(n)
            if not isinstance(meta, dict) or "size" not in meta or "md5" not in meta:
                errors.append("cert 条目格式错: %s" % n)
                continue
            if len(b) != meta["size"]:
                errors.append("size 不符 %s: 实际 %d / 声明 %d" % (n, len(b), meta["size"]))
            if md5(b) != meta["md5"]:
                errors.append("md5 不符: %s" % n)
        for n in file_set - set(cert):
            warnings.append("未受签文件: %s" % n)

        ic = m.get("icon")
        if ic and ic not in names:
            warnings.append("icon 指向不存在的文件: %s" % ic)

        for n in names:
            if not n.endswith(".js.bin"):
                continue
            head = z.read(n)[:1]
            if head != b"\x01":
                errors.append("%s 首字节 %s（设备要 0x01，需用 qjsc20200705 编译）"
                              % (n, head.hex() or "空"))
        info["jsbin"] = sum(1 for n in names if n.endswith(".js.bin"))

    return {"ok": not errors, "errors": errors, "warnings": warnings, "info": info}


def collect(target: str) -> list[str]:
    if os.path.isfile(target):
        return [target]
    out = []
    for root, _, fs in os.walk(target):
        for f in fs:
            if f.endswith(".amr") or f.endswith(".zip"):
                out.append(os.path.join(root, f))
    return sorted(out)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    stats = "--stats" in argv
    targets = [a for a in argv[1:] if not a.startswith("--")]
    if not targets:
        targets = ["pstoredownload"]

    files: list[str] = []
    for t in targets:
        if not os.path.exists(t):
            print("跳过（不存在）: %s" % t)
            continue
        files.extend(collect(t))

    results = []
    for p in files:
        r = lint(p)
        results.append((p, r))
        if not stats:
            tag = "OK  " if r["ok"] else "FAIL"
            print("[%s] %-58s %7d B  cert=%-4d js=%d" % (
                tag, os.path.basename(p), r["info"].get("bytes", 0),
                r["info"].get("cert", 0), r["info"].get("jsbin", 0)))
            for e in r["errors"]:
                print("        ✗ %s" % e)
            for w in r["warnings"]:
                print("        ! %s" % w)

    ok = sum(1 for _, r in results if r["ok"])
    print("\n%d/%d 通过" % (ok, len(results)))
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
