#!/usr/bin/env python3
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

"""
cvi_ime_fix.py — 修复 LoliCVi 系列 CVI(ARM32) 包「输入法不可用」

原理
----
CVI 版原生库 libjsapi_bridge.so 把输入法模块注册为 "RimeIme"，
但 loli 所有版本的 JS（tools_keyboard.js.bin）都用 require("Spell") 取这个模块。
名字对不上 -> 取到 undefined -> 键盘走 "找不到 Spell" 兜底分支 -> 输入法失效。

修复
----
把该 .so 里的模块名字符串 "RimeIme" 就地改成 "Spell"（等长区域，8 字节对齐），
. 文件大小不变、符号表不变、代码段不变，只有 7 个字节被改写。
JS 一个字节都不用动，因此所有 loli 版本（1.12.106 ~ 2.0.41）同样有效。

用法
----
    python cvi_ime_fix.py <输入.amr> [输出.amr]

    # 例：
    python cvi_ime_fix.py releases/cvi/loli_v1.17.10_cvi.amr
    # -> releases/cvi/loli_v1.17.10_cvi_imefix.amr

    # 也可直接修库文件：
    python cvi_ime_fix.py --so libs/installed_cvi_original.so

安装
----
    adb push out_imefix.amr /tmp/tool_install.amr
    adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"
"""
import sys, os, json, zipfile, hashlib, struct, re

SO_KEY = 'libs/libjsapi_bridge.so'
OLD = b'RimeIme\x00'          # 8 bytes
NEW = b'Spell\x00\x00\x00'    # 8 bytes, same span


# ---------------------------------------------------------------- .so patching

def find_span(data):
    """定位注册表里的模块名字符串（NUL 分隔、后面紧跟方法名列表）"""
    hits = []
    start = 0
    while True:
        p = data.find(OLD, start)
        if p < 0:
            break
        # 必须是一整条 NUL 分隔的字符串：前一个字节也得是 NUL
        if p > 0 and data[p-1] == 0:
            hits.append(p)
        start = p + 1
    return hits


def patch_so(data, verbose=True):
    hits = find_span(data)
    if not hits:
        if verbose:
            print("  [skip] 未找到 'RimeIme' 模块名（可能已是 'Spell' 或不是 CVI 库）")
        return None
    if len(hits) > 1:
        raise SystemExit("发现 %d 处 'RimeIme'，请人工确认后再改" % len(hits))
    p = hits[0]
    # 校验结构：名字后面应当是方法名，确认这是注册表而非别处
    tail = data[p + len(OLD): p + len(OLD) + 40]
    if not re.match(rb'(start|getStatus|createSession)\x00', tail):
        if verbose:
            print("  [skip] 该字符串后方不是方法表，判定为普通文本，不修改")
        return None
    out = bytearray(data)
    out[p:p+len(OLD)] = NEW
    if verbose:
        print("  [fix ] 模块名 RimeIme -> Spell  @0x%x" % p)
    return bytes(out)


# ------------------------------------------------------------- amr repackaging

def fix_amr(src, dst=None):
    if dst is None:
        base, ext = os.path.splitext(src)
        dst = base + '_imefix' + ext

    zin = zipfile.ZipFile(src)
    manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))

    if SO_KEY not in zin.namelist():
        raise SystemExit("包里没有 %s" % SO_KEY)

    # 一次性把内容读进内存，避免同一句柄交错读取触发 BadZipFile
    payload = {}
    order = []
    for item in zin.infolist():
        data = zin.read(item.filename)
        payload[item.filename] = data
        order.append(item)

    so = payload[SO_KEY]
    if so[:4] != b'\x7fELF':
        raise SystemExit("原生库不是 ELF 文件")
    bits = 32 if so[4] == 1 else 64
    mach = struct.unpack('<H', so[18:20])[0]
    print("输入 : %s (%d B)" % (src, os.path.getsize(src)))
    print("原生库: %d-bit mach=0x%x  %d B  md5=%s" % (
        bits, mach, len(so), hashlib.md5(so).hexdigest()))

    new_so = patch_so(so)
    if new_so is None:
        print("\n无需修改。")
        return None

    assert len(new_so) == len(so), "大小必须不变"
    changed = sum(1 for a, b in zip(so, new_so) if a != b)
    print("       改写 %d 个字节，大小不变，md5=%s" % (changed, hashlib.md5(new_so).hexdigest()))

    manifest['cert'][SO_KEY] = {
        'size': len(new_so),
        'md5': hashlib.md5(new_so).hexdigest(),
    }
    new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

    if os.path.exists(dst):
        os.remove(dst)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in order:
            if item.filename == SO_KEY:
                zout.writestr(item.filename, new_so)
            elif item.filename == 'manifest.json':
                zout.writestr(item.filename, new_manifest)
            else:
                zout.writestr(item.filename, payload[item.filename])

    # verify (reopen fresh handles)
    zf = zipfile.ZipFile(dst)
    m = json.loads(zf.read('manifest.json').decode('utf-8-sig'))
    bad = []
    for f, c in m['cert'].items():
        if f not in zf.namelist():
            bad.append(f + ' (缺失)')
            continue
        d = zf.read(f)
        if len(d) != c['size'] or hashlib.md5(d).hexdigest() != c['md5']:
            bad.append(f)
    js_changed = [n for n in payload
                  if n.endswith('.js.bin') and payload[n] != zf.read(n)]
    other_changed = [n for n in payload
                     if not n.endswith(('.js.bin',)) and n not in (SO_KEY, 'manifest.json')
                     and payload[n] != zf.read(n)]

    print("\n输出 : %s (%d B)" % (dst, os.path.getsize(dst)))
    print("条目 : %d   CRC: %s" % (len(zf.namelist()), zf.testzip() or 'OK'))
    print("校验 : %s" % ('全部 %d 项通过' % len(m['cert']) if not bad else '失败 %s' % bad[:5]))
    print("JS   : %s" % ('完全未改动' if not js_changed else '被改动 %s' % js_changed))
    print("其它 : %s" % ('完全未改动' if not other_changed else '被改动 %s' % other_changed[:5]))
    return dst


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1

    if args[0] == '--so':
        if len(args) < 2:
            print("请指定 .so 文件")
            return 1
        src = args[1]
        dst = args[2] if len(args) > 2 else src.replace('.so', '_spell.so')
        data = open(src, 'rb').read()
        out = patch_so(data)
        if out is None:
            return 0
        open(dst, 'wb').write(out)
        print("输出 :", dst)
        return 0

    out = fix_amr(args[0], args[1] if len(args) > 1 else None)
    return 0 if out else 0


if __name__ == '__main__':
    sys.exit(main())
