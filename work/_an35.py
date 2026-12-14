# -*- coding: utf-8 -*-
"""决定性对照：用标准 LEB128 解析 pstore 的全部 .js.bin（v2 声称 48/48 全解）。

要点：格式若真带显式 wide 位，解析就该是确定性的、不需要回溯。
标准 LEB 解出来后，atom 应该全部是可读字符串；shift-LEB 只能靠回溯凑满 count。
"""
import os, glob, io, zipfile, sys

ROOT = r"E:\A CODING\LoliCVi"


def leb_std(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << s
        if not (b & 0x80):
            return v, i
        s += 7
        if s > 35:
            raise ValueError("leb too long")


def parse_std(d):
    cnt, pos = leb_std(d, 1)
    atoms = []
    for _ in range(cnt):
        v, pos = leb_std(d, pos)
        wide, n = v & 1, v >> 1
        if n == 0:
            atoms.append(""); continue
        need = n * 2 if wide else n
        if pos + need > len(d):
            raise ValueError("truncated at atom %d" % len(atoms))
        raw = d[pos:pos + need]
        atoms.append(raw.decode("utf-16-le" if wide else "latin-1"))
        pos += need
    return atoms, pos, cnt


def quality(atoms, end, size):
    """可读性评分：真实 atom 应当几乎全是可打印字符串。"""
    tot = sum(len(a) for a in atoms) or 1
    bad = sum(1 for a in atoms if any(ord(c) < 32 or 0x7f <= ord(c) < 0xa0 for c in a))
    ctrl = sum(1 for a in atoms for c in a if ord(c) < 32 and c not in "\t\n\r")
    return bad, ctrl, end, size


targets = []
for p in glob.glob(os.path.join(ROOT, "releases", "cvi", "*.amr")):
    targets.append(p)
for p in glob.glob(os.path.join(ROOT, "work", "**", "*.js.bin"), recursive=True):
    targets.append(p)

print("扫描 %d 个候选" % len(targets))
rows = []
for p in targets:
    try:
        if p.endswith(".amr"):
            z = zipfile.ZipFile(p)
            names = [n for n in z.namelist() if n.endswith(".js.bin")]
            if not names:
                continue
            for n in names:
                d = z.read(n)
                try:
                    atoms, end, cnt = parse_std(d)
                    bad, ctrl, end, size = quality(atoms, end, len(d))
                    print("%-46s %-26s cnt=%-5d atoms=%-5d end=0x%-6x size=%-7d bad=%-3d ctrl=%-4d %s"
                          % (os.path.basename(p)[:46], n[:26], cnt, len(atoms), end, len(d), bad, ctrl,
                             "CLEAN" if bad == 0 and end <= len(d) else "??"))
                except Exception as e:
                    print("%-46s %-26s FAIL %s" % (os.path.basename(p)[:46], n[:26], e))
        else:
            d = open(p, "rb").read()
            if not d or d[0] != 0x01:
                continue
            try:
                atoms, end, cnt = parse_std(d)
                bad, ctrl, end, size = quality(atoms, end, len(d))
                print("%-46s %-26s cnt=%-5d atoms=%-5d end=0x%-6x size=%-7d bad=%-3d ctrl=%-4d %s"
                      % (os.path.basename(os.path.dirname(p))[:46], os.path.basename(p)[:26],
                         cnt, len(atoms), end, len(d), bad, ctrl,
                         "CLEAN" if bad == 0 and end <= len(d) else "??"))
            except Exception as e:
                print("%-46s %-26s FAIL %s" % (os.path.basename(os.path.dirname(p))[:46],
                                               os.path.basename(p)[:26], e))
    except Exception as e:
        print(p, "ERR", e)
