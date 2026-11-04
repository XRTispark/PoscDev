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

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compiler
import translators

class FakeUI:
    class Var:
        def __init__(s, v): s.v = v
        def get(s): return s.v
        def set(s, v): s.v = v
    def __init__(s):
        s.var_out = FakeUI.Var(r'D:\有道词典笔&听力宝破解文件\projects/编译器工具\_test_out')
        s.var_aiot = FakeUI.Var(r'C:\Users\xzd13\AppData\Roaming\npm\aiot-cli.cmd')
        s.var_name = FakeUI.Var('X')
        s.var_appid = FakeUI.Var('8001793132491307')
        s.var_ver = FakeUI.Var('1.0.0')
        s.var_adb = FakeUI.Var(r'C:\platform-tools\adb.exe')
        s.var_dev = FakeUI.Var('')
        s.last_amr = None
    def update_idletasks(s): pass

ui = FakeUI()
compiler.log = lambda ui, msg: print(msg)

files = [
    (r'examples\primes.py', '素数计算'),
    (r'examples\factorial.cpp', '阶乘计算'),
    (r'examples\sum.java', '求和计算'),
]
for path, name in files:
    js, errs, warns = translators.translate_file(path)
    assert not errs, (path, errs)
    proj = compiler.prepare_js(ui, js, name)
    final = compiler.build_project(ui, proj, os.path.join(ui.var_out.get(), '_work_build_' + name), name, '8001793132491307', '1.0.0')
    print('RESULT %s: %s' % (name, final))