# -*- coding: utf-8 -*-
"""Pair each package's keyboard JS module names with the module names its native lib exposes."""
import glob, os, zipfile, re, json, hashlib, struct

def leb(b, i):
    v = 0; sh = 0
    while True:
        c = b[i]; i += 1
        v |= (c & 0x7f) << sh
        if not (c & 0x80): return v, i
        sh += 7

def atoms(b):
    try:
        i = 1
        n, i = leb(b, i)
        out = []
        for _ in range(n):
            val, i = leb(b, i)
            w = val & 1; L = val >> 1
            if w:
                s = b[i:i+2*L].decode('utf-16-le', 'replace'); i += 2*L
            else:
                s = b[i:i+L].decode('utf-8', 'replace'); i += L
            out.append(s)
        return out
    except Exception:
        return []

def toks(d):
    return set(m.group()[:-1].decode('ascii', 'replace') for m in re.finditer(rb'(?:[ -~]{2,40})\x00', d))

MODS = ['Spell', 'RimeIme', 'Chaty', 'HttpServer', 'clipboard', 'Files', 'Global', 'audio', 'Audio']
METHODS = ['init', 'start', 'reload', 'search', 'searchT9', 'debug', 'dumpDict',
           'createSession', 'destroySession', 'processKey', 'selectCandidate', 'getStatus',
           'changePage', 'clearComposition', 'syncUserData', 'importLegacyWords', 'clearLearning',
           'setStateCallback', 'ForceReleaseAll']

root = r"..\.."
rows = []
for f in sorted(glob.glob(os.path.join(root, '**', '*.amr'), recursive=True)):
    try:
        z = zipfile.ZipFile(f)
    except Exception:
        continue
    kb = None
    for n in z.namelist():
        if n.endswith('tools_keyboard.js.bin'):
            kb = atoms(z.read(n))
            break
    if not kb:
        continue
    s = set(kb)
    somd5 = None
    sot = set()
    for n in z.namelist():
        if n.endswith('.so'):
            d = z.read(n)
            if d[:4] == b'\x7fELF' and d[4] == 1:
                somd5 = hashlib.md5(d).hexdigest()[:12]
                sot = toks(d)
    if not somd5:
        continue
    rows.append((os.path.basename(f), len(kb), s, somd5, sot))

print("%-34s %5s %-13s %-30s %-30s" % ("package", "atoms", "cvi-lib", "JS uses(module)", "lib exposes(module)"))
for name, n, s, md5, sot in rows:
    js_mods = [m for m in MODS if m in s]
    lib_mods = [m for m in MODS if m in sot]
    print("%-34s %5d %-13s %-30s %-30s" % (name, n, md5, ','.join(js_mods), ','.join(lib_mods)))

print("\n\n### method availability: JS atoms vs lib tokens (32-bit libs) ###")
for name, n, s, md5, sot in rows:
    miss = [m for m in METHODS if m in s and m not in sot]
    if miss:
        print("%-34s lib=%s  JS calls but lib lacks: %s" % (name, md5, miss))
