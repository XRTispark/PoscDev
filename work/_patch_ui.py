# -*- coding: utf-8 -*-
"""把 work/_ui_style.js / work/_ui_render.js 精确替换进 pages/index/index.js"""
import io, os, sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'projects', 'randompic')
IDX = os.path.join(BASE, 'pages', 'index', 'index.js')

def rd(p):
    with io.open(p, 'r', encoding='utf-8', newline='') as f:
        return f.read()

src = rd(IDX)
style_new = rd(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_ui_style.js'))
render_new = rd(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_ui_render.js'))

# ---- 1. 换样式块 ----
S = src.find("var style_0 = { '_': {")
E = src.find('var render = function () {')
assert S > 0 and E > S, 'style anchors'
old_style = src[S:E]
print('[style] old block %d bytes' % len(old_style.encode('utf-8')))
src = src[:S] + style_new + '\n' + src[E:]

# ---- 2. 换 render 块 ----
S2 = src.find('var render = function () {')
E2 = src.find('var staticRenderFns = [];')
assert S2 > 0 and E2 > S2, 'render anchors'
old_render = src[S2:E2]
print('[render] old block %d bytes' % len(old_render.encode('utf-8')))
src = src[:S2] + render_new + src[E2:]

# ---- 3. 写回 ----
out = src
with io.open(IDX, 'w', encoding='utf-8', newline='') as f:
    f.write(out)
print('[ok] index.js = %d bytes, %d lines' % (len(out.encode('utf-8')), out.count('\n') + 1))

# ---- 4. 自检：render 里引用的方法是否都存在 ----
import re
methods = re.findall(r'^    ([a-zA-Z_][a-zA-Z0-9_]*): function', out, re.M)
used = set(re.findall(r'_vm\.([a-zA-Z_][a-zA-Z0-9_]*)\(', render_new))
missing = sorted(used - set(methods))
print('[check] methods=%d used=%d missing=%s' % (len(methods), len(used), missing or 'none'))
