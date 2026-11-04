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

"""Document + verify the module-registration mismatch precisely.

CVI 9.4MB lib registers (rodata registration block @5322051):
    RimeIme: start, getStatus, createSession, processKey, selectCandidate,
             changePage, clearComposition, destroySession, syncUserData,
             importLegacyWords, clearLearning
X7 8.87MB lib registers (rodata @5805663):
    Spell:   init, search, searchT9, debug, dumpDict, reload, getStatus,
             createSession, processKey, selectCandidate, changePage,
             clearComposition, destroySession, syncUserData, importLegacyWords,
             clearLearning, setStateCallback
JS in every loli build requires ("Spell").
"""
import zipfile, re

libs = {
    'CVI arm32 9.4MB': r"libs/installed_cvi_original.so",
    'CVI arm32 2.2MB (v1.12.10x)': None,
    'X7  arm64 8.87MB (v1.17.10)': None,
}
z22 = zipfile.ZipFile(r"releases/cvi/loli_cvi_v1.12.103.amr")
libs['CVI arm32 2.2MB (v1.12.10x)'] = z22.read('libs/libjsapi_bridge.so')
libs['X7  arm64 8.87MB (v1.17.10)'] = zipfile.ZipFile(r"releases/x7p/loli_v1.17.10.amr").read('libs/libjsapi_bridge.so')

def block(d, name):
    """Extract the NUL-separated method table that follows the module name."""
    key = b'\x00' + name.encode() + b'\x00'
    i = d.find(key)
    if i < 0:
        return None
    j = i + len(key)
    out = []
    # read consecutive NUL-terminated printable tokens until a long gap of NULs
    while j < len(d) - 1:
        if d[j] == 0:
            j += 1
            continue
        e = d.find(b'\x00', j)
        if e < 0 or e - j > 24 or e - j < 2:
            break
        tok = d[j:e]
        if not re.fullmatch(rb'[A-Za-z_][A-Za-z0-9_]{1,20}', tok):
            break
        out.append(tok.decode())
        j = e
        if len(out) > 24:
            break
    return out

for lbl, path in libs.items():
    if path is None:
        continue
    d = path if isinstance(path, bytes) else open(path, 'rb').read()
    print("=" * 74)
    print(lbl, " size=%d" % len(d))
    for mod in ('RimeIme', 'Spell', 'Chaty', 'HttpServer'):
        tbl = block(d, mod)
        print("  %-11s %s" % (mod, tbl))
