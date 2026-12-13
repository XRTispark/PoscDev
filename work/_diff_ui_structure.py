# -*- coding: utf-8 -*-
"""Diff style/render structure between HEAD and working copy of randompic index.js."""
import io
import re
import subprocess

NEW = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'


def blocks(s):
    i = s.index('var style_0')
    j = s.index('var render')
    k = s.index('var staticRenderFns')
    return s[i:j], s[j:k]


new = io.open(NEW, encoding='utf-8').read()
old = subprocess.run(['git', 'show', 'HEAD:projects/randompic/pages/index/index.js'],
                     cwd=r'E:\A CODING\LoliCVi', capture_output=True).stdout.decode('utf-8')

os_, orr = blocks(old)
ns, nr = blocks(new)

okeys = re.findall(r'\n  ([A-Za-z0-9_]+): \{', os_)
nkeys = re.findall(r'\n  ([A-Za-z0-9_]+): \{', ns)

print('old style keys', len(okeys), 'new', len(nkeys))
print('ADDED:', sorted(set(nkeys) - set(okeys)))
print('REMOVED:', sorted(set(okeys) - set(nkeys)))

om = set(re.findall(r'_vm\.([A-Za-z0-9_]+)', orr))
nm = set(re.findall(r'_vm\.([A-Za-z0-9_]+)', nr))
print('render members old', len(om), 'new', len(nm))
print('render ADDED refs', sorted(nm - om))
print('render REMOVED refs', sorted(om - nm))


def classes(txt):
    out = set()
    for g in re.findall(r"staticClass: (?:\w+ \? )?\[([^\]]+)\]|staticClass: '([A-Za-z0-9_]+)'", txt):
        for part in g:
            out.update(re.findall(r"'([A-Za-z0-9_]+)'", part))
            if part:
                out.add(part)
    return out


oc, nc = classes(orr), classes(nr)
print('render classes old', len(oc), 'new', len(nc))
print('classes ADDED', sorted(nc - oc))
print('classes REMOVED', sorted(oc - nc))
print('old style bytes', len(os_.encode()), 'render', len(orr.encode()))
print('new style bytes', len(ns.encode()), 'render', len(nr.encode()))
print('old total', len(old.encode()), 'new total', len(new.encode()))
