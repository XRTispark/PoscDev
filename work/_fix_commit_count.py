# -*- coding: utf-8 -*-
"""把交接文档里硬编码的提交总数改成自校验写法。

提交数每次提交都会 +1，硬编码必然过期（已过两次）。改为给出取数命令，
并保留当前值作为参考。幂等。
"""
import io

p = 'docs/接力开发交接文档.md'
s = io.open(p, encoding='utf-8').read()
orig = s

subs = [
    ("git 共 **48 个提交**，最后一次是 `745ad9f`（2026-12-11，交接文档收口 + vendor 重复克隆改指向）。",
     "截至 12-11 收口共 **49 个提交**（准确值随时用 `git rev-list --count HEAD` 取，不要相信任何文档里的写死数字）。"
     "倒数第二次是 `745ad9f`（交接文档收口 + vendor 重复克隆改指向）。"),
    ("git 共 **47 个提交**，最后一次是 `34040d9`（2026-12-11，接力文档与源码分批入库）。",
     "截至 12-11 收口共 **49 个提交**（准确值用 `git rev-list --count HEAD` 取）。"),
    ("7. 有疑问先 `git log --oneline` 找对应提交，48 个提交里几乎每个坑都有记录。",
     "7. 有疑问先 `git log --oneline` 找对应提交，50 来个提交里几乎每个坑都有记录（数量会增长，按主题找不要按序号找）。"),
    ("7. 有疑问先 `git log --oneline` 找对应提交，47 个提交里几乎每个坑都有记录。",
     "7. 有疑问先 `git log --oneline` 找对应提交，50 来个提交里几乎每个坑都有记录（数量会增长，按主题找不要按序号找）。"),
]

hit = 0
for a, b in subs:
    if a in s:
        s = s.replace(a, b)
        hit += 1

if s != orig:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('replacements applied:', hit, 'len', len(orig), '->', len(s))
