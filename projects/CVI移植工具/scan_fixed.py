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

"""Corrected scanner. Earlier mask was wrong for `add Rd,pc,Rm`.

`add Rd, pc, Rm` encodes as 0xE08F_rd_00_rm  (bits 16-19 == 0xF, bits 4-11 == 0).
My previous check `(w & 0xFFFFF000) == 0xE08F0000` only matched Rd==0.

Pattern for loading a rodata string in this lib:
    ldr  Rn, [pc, #imm]     -> Rn = literal
    ...
    add  Rm, pc, Rn         -> Rm = pc + literal     (string address)
"""
import struct

def analyse(path, label, interesting):
    d = open(path, 'rb').read()
    is32 = d[4] == 1
    e_shoff = struct.unpack('<I', d[32:36])[0]
    es, en, si = struct.unpack('<HHH', d[46:52])
    def sec(i):
        return struct.unpack('<IIIIII', d[e_shoff+i*es:e_shoff+(i+1)*es][:24])
    secs = [sec(i) for i in range(en)]
    shd = d[secs[si][4]:secs[si][4]+secs[si][5]]
    bn = {}
    for s in secs:
        bn.setdefault(shd[s[0]:shd.find(b'\0', s[0])].decode(), s)
    t = bn['.text']
    t_off, t_va, t_sz = t[4], t[3], t[5]

    def w_at(va):
        o = t_off + (va - t_va)
        if 0 <= o <= len(d) - 4:
            return struct.unpack('<I', d[o:o+4])[0]
        return None

    got = {}
    va = t_va
    while va < t_va + t_sz - 12:
        w = w_at(va)
        if w is None:
            break
        # add Rd, pc, Rm  : 0xE08F_Rd_00_Rm  (bits19-16 = 0xF, bits11-4 = 0)
        if (w & 0xFFFF0FF0) == 0xE08F0000:
            rd = (w >> 12) & 0xF
            rm = w & 0xF
            # look back up to 24 bytes for ldr rm,[pc,#imm]
            for back in (4, 8, 12, 16, 20, 24):
                pw = w_at(va - back)
                if pw is None:
                    continue
                if (pw & 0xFFFF0000) == 0xE59F0000 and ((pw >> 12) & 0xF) == rm:
                    imm = pw & 0xFFF
                    pool = (va - back) + 8 + imm
                    litw = w_at(pool)
                    if litw is None:
                        continue
                    tgt = ((va + 8) + litw) & 0xFFFFFFFF
                    got.setdefault(tgt, []).append(va)
                    break
        va += 4

    print("\n" + "=" * 74)
    print("%s : %d distinct PC-relative string addresses resolved" % (label, len(got)))
    for tgt, label2 in interesting:
        hits = got.get(tgt, [])
        print("   %-28s vaddr=0x%06x  referenced by %d insn(s) %s" % (
            label2, tgt, len(hits), [hex(x) for x in hits[:4]]))
    return got, bn, d


MOD = 0x513544          # "RimeIme" property name in the bridge property table
int_list = [
    (MOD, 'PROPERTY "RimeIme"'),
    (0x51354b, 'method "start"'),
    (0x513553, 'method "getStatus"'),
    (0x5180d0, 'log custom_init_jsapis'),
    (0x5181f0, 'log [bridge] RimeIme'),
    (0x5180c8, 'module name "bridge"'),
]
analyse(r"libs/installed_cvi_original.so", 'CVI ARM32', int_list)
analyse(r"libs/installed_cvi_spell.so", 'CVI ARM32 (patched)', int_list)
