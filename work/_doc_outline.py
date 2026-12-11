# -*- coding: utf-8 -*-
"""列出交接文档的标题结构，输出到 work/_doc_outline.txt（UTF-8）。"""
import io

src = 'docs/接力开发交接文档.md'
out = 'work/_doc_outline.txt'
lines = io.open(src, encoding='utf-8').read().split('\n')
buf = []
for i, l in enumerate(lines):
    if l.startswith('## ') or l.startswith('### '):
        buf.append('%4d  %s' % (i + 1, l))
buf.append('')
buf.append('total lines: %d, chars: %d' % (len(lines), sum(len(x) + 1 for x in lines)))
io.open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(buf))
print('ok', len(buf))
