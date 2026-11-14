# -*- coding: utf-8 -*-
"""变体 F：在 C 基础上恢复系统中文输入法。

依据：同设备的「元素周期表」(8001749644971193) 用明文 app.js 里的
  import globalModule from 'global';
且能正常运行 → 说明设备确实注册了名为 global 的原生模块。
aiot-vue-cli 的 steps/qjsc.js + libs/qjsc.js 对这类 internal module
会传 `qjsc -M <module>`。所以 F：
  - 保留 `import globalModule from 'global';`（设备支持）
  - 删掉 `import fsMod from 'fs';`（设备 js_modules 只有 events/qjs-dbus/util，无 fs）
  - fsApi() 改为运行时探测 require / $falcon.jsapi.fs，全失败则降级 storage
  - getGM() 用静态导入的 globalModule
  - __loadModuleDefault 容错（任何 pageName 都返回唯一页面）
  - qjsc -m -M global 编译成 app.js.bin
"""
import os, re, sys, json, zipfile, hashlib, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC_JS = os.path.join(ROOT, 'work', 'dsh-miniapp-device', 'app.js')
SRC_ICON = os.path.join(ROOT, 'work', 'dsh-miniapp-device', 'ios_icon.png')
QJSC = os.path.join(ROOT, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                    'assets', 'bin', 'win32', 'qjsc20200705.exe')
APPID = '8001891010070094'


def md5(b):
    return hashlib.md5(b).hexdigest()


def make_js():
    s = open(SRC_JS, 'r', encoding='utf-8').read()

    # 只删 fs 的静态 import；保留 global
    old = "import globalModule from 'global';\nimport fsMod from 'fs';\n"
    new = """import globalModule from 'global';
/* [黑屏修复] 原 `import fsMod from 'fs';` 已删除：
 * 设备 /etc/miniapp/resources/framework/js_modules/ 只有
 * events / qjs-dbus / util，没有 fs；框架加载期找不到 fs.js →
 * "read jsfm file failed" → 整个 app.js 模块求值失败 → 黑屏。
 * 文件能力改为 fsApi() 运行时探测，全失败就降级 storage。 */
var FS_CACHE;   /* undefined=未探测, null=不可用, 对象=可用 */
"""
    assert old in s
    s = s.replace(old, new, 1)

    old_fsapi = """function fsApi() {
  try { return (fsMod && typeof fsMod.readFile === 'function') ? fsMod : null; } catch (e) { return null; }
}"""
    new_fsapi = """function fsApi() {
  if (FS_CACHE !== undefined) return FS_CACHE;
  var f = null;
  /* 模块模式下 require 可能不存在，故全程 try/catch */
  try {
    var m = (typeof require === 'function') ? require('fs') : null;
    f = (m && m.default) || m;
    if (!f || typeof f.readFile !== 'function') f = null;
  } catch (e) { f = null; }
  if (!f) {
    try {
      var j = $falcon && $falcon.jsapi;
      if (j && j.fs && typeof j.fs.readFile === 'function') f = j.fs;
    } catch (e) {}
  }
  FS_CACHE = f;
  if (!f) diag('缓存: fs 模块不可用，降级到 storage');
  return f;
}"""
    assert old_fsapi in s
    s = s.replace(old_fsapi, new_fsapi, 1)

    old_loadmod = """$falcon.__loadModuleDefault = async function (fileName) {
  if (App.__pages && App.__pages[fileName]) return App.__pages[fileName];
  return null;
};"""
    new_loadmod = """/* [黑屏修复] 设备 launcher 实际传入的 pageName 是 "--index"（不是 "index"），
 * 原实现未命中就返回 null → __loadPage 里 `PageClass.prototype` 抛
 * "cannot read property 'prototype' of null" → 黑屏。
 * 本应用只有 1 个页面，任何 fileName 都返回它。 */
$falcon.__loadModuleDefault = async function (fileName) {
  if (App.__pages && App.__pages[fileName]) return App.__pages[fileName];
  return _exports;
};"""
    assert old_loadmod in s
    s = s.replace(old_loadmod, new_loadmod, 1)

    # 校验
    assert not re.search(r'^\s*import\s+fsMod', s, re.M)
    assert re.search(r'^\s*import\s+globalModule\s+from\s+[\'"]global[\'"]', s, re.M)
    assert 'fsMod' not in re.sub(r'/\*.*?\*/', '', s, flags=re.S), 'fsMod 残留（非注释）'
    return s


def qjsc_compile(js_path, bin_path, extra):
    cname = 'dshpen_fix_f'
    c_path = js_path + '.c'
    cmd = [QJSC, '-m'] + extra + ['-N', cname, '-o', os.path.basename(c_path),
                                  '-c', os.path.basename(js_path)]
    p = subprocess.run(cmd, cwd=os.path.dirname(js_path), capture_output=True)
    if p.returncode != 0 or not os.path.exists(c_path):
        print('qjsc FAILED:', p.returncode, p.stdout.decode('utf-8', 'replace'),
              p.stderr.decode('utf-8', 'replace'))
        return False
    cpp = open(c_path, 'r', encoding='latin-1').read()
    print('--- qjsc -M 生成的 C 前 24 行 ---')
    print('\n'.join(cpp.splitlines()[:24]))
    m = re.search(r'const uint8_t ' + cname + r'\[\d+\] = \{([^}]+)\}', cpp)
    assert m
    buf = bytearray()
    for it in m.group(1).split(','):
        h = it.strip()
        if h.startswith('0x'):
            buf.append(int(h[2:], 16))
    os.remove(c_path)
    open(bin_path, 'wb').write(buf)
    print('qjsc -> %d B head=%s' % (len(buf), buf[:6].hex(' ')))
    return True


def build(out, jsbin, icon):
    cert = {'app.js.bin': {'size': len(jsbin), 'md5': md5(jsbin)}}
    plat = ['almond_platform','apollo_platform','cherry_platform','coco_platform',
        'd2_platform','d3_platform','exam_platform','hermes_platform','hermes_plus_platform',
        'kiwi_platform','mango_platform','melon_platform','olive_platform','orange_platform',
        'p6_platform','peach_platform','pear_platform','pineapple_platform','plum_platform',
        'popcorn_platform','x3s_platform','y02_1_platform','y02_platform','y03_platform',
        'y05_platform','y06_platform','y07_platform','y08_platform','y09_platform',
        'y09p_platform','y11_platform','y24_platform']
    manifest = {
        'appName': '笔上DSH', 'version': '1.1.2', 'appid': APPID,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'single-js-bundle': True,
        'props': {'addDesktop': {p: True for p in plat}},
        'cert': cert,
    }
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        z.writestr('app.js.bin', jsbin)
        z.writestr('ios_icon.png', icon)
    print('built %s %d B cert=%s' % (out, os.path.getsize(out), cert))


def main():
    js = make_js()
    fjs = os.path.join(HERE, 'app.fixed.F.js')
    open(fjs, 'w', encoding='utf-8', newline='\n').write(js)
    print('fixed F js %d B' % len(js.encode('utf-8')))
    binp = os.path.join(HERE, 'app.F.js.bin')
    if not qjsc_compile(fjs, binp, ['-M', 'global']):
        sys.exit(1)
    build(os.path.join(HERE, 'dsh_F_global.amr'),
          open(binp, 'rb').read(), open(SRC_ICON, 'rb').read())


if __name__ == '__main__':
    main()
