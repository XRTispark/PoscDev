# -*- coding: utf-8 -*-
"""修复「笔上DSH」黑屏：生成对照实验包 + 最终修复包。

根因（设备日志 20:23:11）：
  fpath(.../8001891010070002/a//app.js.bin) stat failed, errno 2
  read jsfm file failed: /etc/miniapp/resources/framework/js_modules/fs.js
  TypeError: bytecode function expected
  TypeError: not a function  at launchApp (jsfm-nvue.js:4807) / loadPage (4866)

即：
  1) manifest 声明 single-js-bundle:true，框架去找 app.js.bin(字节码)，但包里只有明文 app.js；
  2) app.js 顶部 `import fsMod from 'fs'` 是静态 import，设备 js_modules 里没有 fs，
     加载期就失败（即使 fsApi() 写了 fallback，静态 import 也到不了运行期）。
  3) launchApp 拿到的不是函数 → 黑屏。

修复：
  - 去掉两个静态 import（global / fs），改为运行时 require + try/catch 探测
    （源码 probeEnv() 本来就是这么做的，作者漏了顶部两行）；
  - 用 qjsc20200705 编译成 app.js.bin（与 manifest quickjs.version 一致）；
  - cert 改写 app.js.bin 的 size/md5。

本脚本生成 3 个变体（独立 appid，不覆盖设备上的原包）：
  C: 字节码 app.js.bin + single-js-bundle:true      ← 预期正确
  D: 明文 app.js       + 无 single-js-bundle         ← 对照（元宝路线）
  E: 字节码 app.js.bin + 无 single-js-bundle         ← 对照
"""
import os, re, sys, json, zipfile, hashlib, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC_JS = os.path.join(ROOT, 'work', 'dsh-miniapp-device', 'app.js')
SRC_ICON = os.path.join(ROOT, 'work', 'dsh-miniapp-device', 'ios_icon.png')
QJSC = os.path.join(ROOT, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                    'assets', 'bin', 'win32', 'qjsc20200705.exe')

ORIG_APPID = '8001891010070002'
TEST_APPIDS = {'C': '8001891010070091', 'D': '8001891010070092', 'E': '8001891010070093'}


def md5(data):
    return hashlib.md5(data).hexdigest()


def make_fixed_js():
    s = open(SRC_JS, 'r', encoding='utf-8').read()

    old_head = "import globalModule from 'global';\nimport fsMod from 'fs';\n"
    new_head = """/* [黑屏修复] 原来这里是两行静态 import：
 *   import globalModule from 'global';
 *   import fsMod from 'fs';
 * 设备 /etc/miniapp/resources/framework/js_modules/ 里只有
 * events / qjs-dbus / util，没有 fs；静态 import 在**模块加载期**就失败，
 * 导致 launchApp 拿到 undefined（TypeError: bytecode function expected /
 * not a function）→ 黑屏。改成运行时 require + try/catch 探测后，
 * 即使模块不存在也只是功能降级（缓存走 storage），应用照样能起来。
 * 注意：下面 probeEnv() 本来就是用 require() 动态探测的，作者漏了顶部两行。 */
var FS_CACHE;   /* undefined=未探测, null=不可用, 对象=可用 */
"""
    assert old_head in s, '静态 import 头未找到，源码可能变了'
    s = s.replace(old_head, new_head, 1)

    old_fsapi = """function fsApi() {
  try { return (fsMod && typeof fsMod.readFile === 'function') ? fsMod : null; } catch (e) { return null; }
}"""
    new_fsapi = """function fsApi() {
  if (FS_CACHE !== undefined) return FS_CACHE;
  var f = null;
  try {
    var m = require('fs');
    f = (m && m.default) || m;
    if (!f || typeof f.readFile !== 'function') f = null;
  } catch (e) { f = null; }
  if (!f) {
    /* 某些设备把文件能力挂在 $falcon.jsapi.fs 上 */
    try {
      var j = $falcon && $falcon.jsapi;
      if (j && j.fs && typeof j.fs.readFile === 'function') f = j.fs;
    } catch (e) {}
  }
  FS_CACHE = f;
  if (!f) diag('缓存: fs 模块不可用，降级到 storage');
  return f;
}"""
    assert old_fsapi in s, 'fsApi 未找到'
    s = s.replace(old_fsapi, new_fsapi, 1)

    old_getgm = """function getGM() {
  if (GM) return GM;
  try { GM = new globalModule.Global(); } catch (e) { GM = null; }
  return GM;
}"""
    new_getgm = """function getGM() {
  if (GM) return GM;
  try {
    var m = require('global');
    var G = (m && m.default) || m;
    if (G && G.Global) GM = new G.Global();
    else if (G && typeof G.startTextEdit === 'function') GM = G;
  } catch (e) { GM = null; }
  return GM;
}"""
    assert old_getgm in s, 'getGM 未找到'
    s = s.replace(old_getgm, new_getgm, 1)

    old_loadmod = """$falcon.__loadModuleDefault = async function (fileName) {
  if (App.__pages && App.__pages[fileName]) return App.__pages[fileName];
  return null;
};"""
    new_loadmod = """/* [黑屏修复] 原实现在 fileName 不匹配时返回 null，设备框架实际传入的
 * pageName 是 "--index"（miniapp_cli start --index）/ 可能是页面路径，
 * 于是 __loadPage 里 `PageClass.prototype` 直接抛
 * "cannot read property 'prototype' of null" → 黑屏。
 * 本应用只有 1 个页面，任何 fileName 都返回它即可。 */
$falcon.__loadModuleDefault = async function (fileName) {
  if (App.__pages && App.__pages[fileName]) return App.__pages[fileName];
  return _exports;
};"""
    assert old_loadmod in s, '__loadModuleDefault 未找到'
    s = s.replace(old_loadmod, new_loadmod, 1)

    # 确认没有残留的**静态 import 语句**（行首锚定；注释里提到的字符串不算）
    assert not re.search(r'^\s*import\s+globalModule', s, re.M), '仍残留静态 import globalModule'
    assert not re.search(r'^\s*import\s+fsMod', s, re.M), '仍残留静态 import fsMod'
    # fsMod / globalModule 只剩注释里的字面量；真正的使用点 fsApi/getGM 已替换
    return s


def qjsc_compile(js_path, bin_path):
    """qjsc -m -c 生成 C，再抽出 uint8_t 数组写成 .js.bin。"""
    cname = 'dshpen_fix'
    c_path = js_path + '.c'
    cmd = [QJSC, '-m', '-N', cname, '-o', os.path.basename(c_path), '-c', os.path.basename(js_path)]
    p = subprocess.run(cmd, cwd=os.path.dirname(js_path), capture_output=True)
    if p.returncode != 0 or not os.path.exists(c_path):
        print('qjsc FAILED', p.returncode, p.stdout.decode('utf-8', 'replace'),
              p.stderr.decode('utf-8', 'replace'))
        return False
    cpp = open(c_path, 'r', encoding='latin-1').read()
    m = re.search(r'const uint8_t ' + cname + r'\[\d+\] = \{([^}]+)\}', cpp)
    assert m, 'qjsc C 数组未找到'
    buf = bytearray()
    for item in m.group(1).split(','):
        h = item.strip()
        if h.startswith('0x'):
            buf.append(int(h[2:], 16))
    os.remove(c_path)
    open(bin_path, 'wb').write(buf)
    print('  qjsc -> %s  %d B  head=%s' %
          (os.path.basename(bin_path), len(buf), buf[:6].hex(' ')))
    return True


def build_amr(out_path, appid, main_name, main_data, single_bundle, icon_data):
    files = {main_name: main_data, 'ios_icon.png': icon_data}
    cert = {main_name: {'size': len(main_data), 'md5': md5(main_data)}}
    manifest = {
        'appName': '笔上DSH',
        'version': '1.1.2',
        'appid': appid,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': cert,
    }
    if single_bundle:
        manifest['single-js-bundle'] = True
    # 全平台 addDesktop，保证桌面图标链路完整（详见 docs/桌面点击黑屏根因.md）
    platforms = ['almond_platform','apollo_platform','cherry_platform','coco_platform',
        'd2_platform','d3_platform','exam_platform','hermes_platform','hermes_plus_platform',
        'kiwi_platform','mango_platform','melon_platform','olive_platform','orange_platform',
        'p6_platform','peach_platform','pear_platform','pineapple_platform','plum_platform',
        'popcorn_platform','x3s_platform','y02_1_platform','y02_platform','y03_platform',
        'y05_platform','y06_platform','y07_platform','y08_platform','y09_platform',
        'y09p_platform','y11_platform','y24_platform']
    manifest['props'] = {'addDesktop': {p: True for p in platforms}}

    with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        for k, v in files.items():
            z.writestr(k, v)
    print('  %s  %d B  main=%s  single=%s  cert=%s' %
          (os.path.basename(out_path), os.path.getsize(out_path), main_name,
           single_bundle, cert[main_name]))


def main():
    js = make_fixed_js()
    fixed_js = os.path.join(HERE, 'app.fixed.js')
    open(fixed_js, 'w', encoding='utf-8', newline='\n').write(js)
    print('fixed js: %s  %d B' % (fixed_js, len(js.encode('utf-8'))))

    bin_path = os.path.join(HERE, 'app.js.bin')
    if not qjsc_compile(fixed_js, bin_path):
        sys.exit(1)
    jsbin = open(bin_path, 'rb').read()
    icon = open(SRC_ICON, 'rb').read()

    print('\n生成对照实验包：')
    build_amr(os.path.join(HERE, 'dsh_C_bin_single.amr'), TEST_APPIDS['C'],
              'app.js.bin', jsbin, True, icon)
    build_amr(os.path.join(HERE, 'dsh_D_src_multi.amr'), TEST_APPIDS['D'],
              'app.js', js.encode('utf-8'), False, icon)
    build_amr(os.path.join(HERE, 'dsh_E_bin_multi.amr'), TEST_APPIDS['E'],
              'app.js.bin', jsbin, False, icon)


if __name__ == '__main__':
    main()
