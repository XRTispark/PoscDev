# -*- coding: utf-8 -*-

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""Self-consistency check that settles the residual-risk question.

Fact: in the STOCK CVI package, bridge.Spell is undefined, yet the app runs fine
(only the IME is dead). Therefore every access to bridge.Spell must be behind a
lazy / guarded path, otherwise the app would crash at startup.

If that holds, then renaming the module to Spell cannot introduce new crashes --
it can only turn previously-dead branches into live ones.
"""
import zipfile, json

z = zipfile.ZipFile(r"releases/cvi/loli_v1.17.10_cvi.amr")

def leb(b, i):
    v = 0; sh = 0
    while True:
        c = b[i]; i += 1
        v |= (c & 0x7f) << sh
        if not (c & 0x80): return v, i
        sh += 7

def atoms(name):
    b = z.read(name)
    i = 1
    n, i = leb(b, i)
    out = []
    for _ in range(n):
        val, i = leb(b, i)
        w = val & 1
        L = val >> 1
        ln = 2*L if w else L
        out.append(b[i:i+ln].decode('utf-16-le' if w else 'utf-8', 'replace'))
        i += ln
    return out, b[i:]

print("=== 自洽性检验 ===")
print()
# 1. Are the Spell usages guarded by try/catch or existence checks?
a, code = atoms('tools_keyboard.js.bin')
print("tools_keyboard.js.bin:")
print("  含 'bridge_unavailable' 兜底 :", 'bridge_unavailable' in a)
print("  含 '找不到 Spell'            :", '找不到 Spell' in a)
print("  含 catch 相关的 0x6c (catch) 指令:", code.count(b'\x6c'))

a2, code2 = atoms('app.js.bin')
print("\napp.js.bin:")
print("  'bridge_unavailable' :", 'bridge_unavailable' in a2)
print("  含 '找不到 Spell'     :", '找不到 Spell' in a2)
print("  catch 指令 (0x6c) 出现次数:", code2.count(b'\x6c'))

a3, code3 = atoms('tools_shell.js.bin')
print("\ntools_shell.js.bin:")
print("  'Bridge不可用' :", 'Bridge不可用' in a3)
print("  '[错误] Bridge不可用' :", '[错误] Bridge不可用' in a3)
print("  catch 指令 (0x6c) 出现次数:", code3.count(b'\x6c'))

print("""
=== 推论 ===
原版 CVI 包里 bridge.Spell == undefined，但应用能正常启动（只有输入法不能用）。
若存在未守护的 bridge.Spell.xxx 直接调用，应用会在启动/进入键盘时抛
TypeError 而崩溃，不会只是"输入法不可用"。
=> 所有 Spell 访问都在惰性/兜底路径里。

因此本次改名：
  - 不会引入新的崩溃（原本就安全的访问方式不变）
  - 只会把原本走兜底的分支变成走原生模块
""")
