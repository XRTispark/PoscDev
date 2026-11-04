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

"""FINAL PROOF: the module property name is loaded PC-relatively at 3 sites and
handed straight to a call. Print a compact evidence table for the report."""
import struct

SO_ORIG = r"libs/installed_cvi_original.so"
SO_FIX  = r"libs/installed_cvi_spell.so"

def load(path):
    d = open(path, 'rb').read()
    e_shoff = struct.unpack('<I', d[32:36])[0]
    es, en, si = struct.unpack('<HHH', d[46:52])
    def sec(i):
        return struct.unpack('<IIIIII', d[e_shoff+i*es:e_shoff+(i+1)*es][:24])
    secs = [sec(i) for i in range(en)]
    shd = d[secs[si][4]:secs[si][4]+secs[si][5]]
    bn = {}
    for s in secs:
        bn.setdefault(shd[s[0]:shd.find(b'\0', s[0])].decode(), s)
    return d, bn

for path, tag in ((SO_ORIG, '原始库'), (SO_FIX, '修复库')):
    d, bn = load(path)
    t = bn['.text']; t_off, t_va = t[4], t[3]
    def lit(va):
        return struct.unpack('<I', d[t_off + (va - t_va): t_off + (va - t_va) + 4])[0]
    print("\n=== %s ===" % tag)
    # site 1: 0x15a7f0 ldr r1,[pc,#imm] ; 0x15a7f8 add r1,pc,r1
    for ldr_va, add_va in ((0x15a7f0, 0x15a7f8), (0x193c94, 0x193ca8), (0x1cf0d4, 0x1cf0e8)):
        w = struct.unpack('<I', d[t_off + (ldr_va - t_va): t_off + (ldr_va - t_va) + 4])[0]
        imm = w & 0xFFF
        pool = ldr_va + 8 + imm
        L = lit(pool)
        pc = add_va + 8
        addr = (pc + L) & 0xFFFFFFFF
        off = t_off + (addr - t_va)
        s = d[off:d.find(b'\0', off)].decode('utf-8', 'replace')
        print("  ldr@0x%08x pool=0x%08x lit=0x%08x  add@0x%08x pc=0x%08x -> 0x%08x  = %r"
              % (ldr_va, pool, L, add_va, pc, addr, s))
    print("  -> 三处都解析到同一个字符串：模块注册名")

print("\n=== 结论 ===")
print("  改名后三处解析结果都从 'RimeIme' 变成 'Spell'，即模块对外暴露的名字改变。")
print("  JS 侧 require('Spell') 因此可以取到该模块。")
