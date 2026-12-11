# -*- coding: utf-8 -*-
"""把 vendor/penosext-aiot-vue-cli 加入 .gitignore（第 19 段），并删掉临时文件。

理由：该目录是 19MB 的 aiot-vue-cli 克隆（嵌套 git 仓库），内容与已入库的
vendor/aiot-vue-cli 逐文件 MD5 完全一致（155/155）。Loli3 的 file: 依赖已改指向
后者（work/loli3-rewrite/ui/package.json），所以它只是 git status 的噪音。
不删除磁盘副本（可随时 clone 回来），只忽略。幂等。
"""
import io
import os

marker = '# ---------- 19. '
block = """
# ---------- 19. vendor/ 里重复的 aiot-vue-cli 克隆 ------------
# vendor/penosext-aiot-vue-cli 是 19MB 的 aiot-vue-cli 克隆（自带 .git，
# origin = github.com/penosext/aiot-vue-cli），与已入库的 vendor/aiot-vue-cli
# 逐文件 MD5 完全一致（155/155）。Loli3 的 file: 依赖已指向后者，
# 这里仅忽略以保持 git status 干净；磁盘副本保留，随时可重新 clone。
vendor/penosext-aiot-vue-cli/
"""

p = '.gitignore'
s = io.open(p, encoding='utf-8').read()
if marker not in s:
    if not s.endswith('\n'):
        s += '\n'
    s += block
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('gitignore: added')
else:
    print('gitignore: already present')

tmp = 'work/_h_pkg.json'
if os.path.exists(tmp):
    os.remove(tmp)
    print('removed', tmp)
