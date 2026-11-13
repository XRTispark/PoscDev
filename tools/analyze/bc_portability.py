# -*- coding: utf-8 -*-
"""
用随仓库附带的 QuickJS 2020-07-05（libquickjs.dll）读取设备端字节码，
验证 .js.bin 是否属于标准 QuickJS bjson、能否跨架构复用。

实验内容：
  1. JS_ReadObject(buf, JS_READ_OBJ_BYTECODE) —— 能否解析
  2. 解析成功后 JS_WriteObject 回写 —— 与原文件逐字节比对，验证无损
  3. 解析失败时打印异常文本
"""
import ctypes, os, sys, io, hashlib

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DLL = r"E:\A CODING\LoliCVi\vendor\quickjs-win64\lib\quickjs\libquickjs.dll"

JS_READ_OBJ_BYTECODE = 1 << 0
JS_WRITE_OBJ_BYTECODE = 1 << 0


class U(ctypes.Union):
    _fields_ = [("int32", ctypes.c_int32),
                ("float64", ctypes.c_double),
                ("ptr", ctypes.c_void_p)]


class JSValue(ctypes.Structure):
    _fields_ = [("u", U), ("tag", ctypes.c_int64)]


lib = ctypes.CDLL(DLL)

lib.JS_NewRuntime.restype = ctypes.c_void_p
lib.JS_NewRuntime.argtypes = []
lib.JS_NewContext.restype = ctypes.c_void_p
lib.JS_NewContext.argtypes = [ctypes.c_void_p]
lib.JS_ReadObject.restype = JSValue
lib.JS_ReadObject.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int]
lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_GetException.restype = JSValue
lib.JS_GetException.argtypes = [ctypes.c_void_p]
lib.JS_ToCStringLen2.restype = ctypes.c_void_p
lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                 JSValue, ctypes.c_int]
lib.JS_FreeCString.restype = None
lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
lib.js_free.restype = None
lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

JS_EXCEPTION_TAG = 6


def read_exc(ctx):
    exc = lib.JS_GetException(ctx)
    n = ctypes.c_size_t(0)
    p = lib.JS_ToCStringLen2(ctx, ctypes.byref(n), exc, 0)
    msg = ctypes.string_at(p, n.value).decode("utf-8", "replace") if p else "<no message>"
    if p:
        lib.JS_FreeCString(ctx, p)
    return msg


def probe(ctx, path):
    d = open(path, "rb").read()
    val = lib.JS_ReadObject(ctx, d, len(d), JS_READ_OBJ_BYTECODE)
    if val.tag == JS_EXCEPTION_TAG:
        msg = read_exc(ctx)
        return False, "解析失败: " + msg.split("\n")[0][:90]
    size = ctypes.c_size_t(0)
    buf = lib.JS_WriteObject(ctx, ctypes.byref(size), val, JS_WRITE_OBJ_BYTECODE)
    if not buf:
        read_exc(ctx)
        return True, "解析成功（回写失败）"
    out = bytes(buf[:size.value])
    lib.js_free(ctx, ctypes.cast(buf, ctypes.c_void_p))
    same = out == d
    md5o = hashlib.md5(out).hexdigest()[:8]
    md5i = hashlib.md5(d).hexdigest()[:8]
    return True, "解析成功  回写=%d字节  一致=%s (in %s / out %s)" % (
        len(out), "是" if same else "否", md5i, md5o)


def main():
    targets = []
    base = r"E:\A CODING\LoliCVi\.analysis\8001687764241362.0_5_63"
    for f in sorted(os.listdir(base)):
        if f.endswith(".js.bin"):
            targets.append((f, os.path.join(base, f)))
    targets.insert(0, ("参考(自编)", r"E:\A CODING\LoliCVi\.analysis\probe_mod.js.bin"))

    rt = lib.JS_NewRuntime()
    ctx = lib.JS_NewContext(rt)
    ok_count = 0
    for name, path in targets:
        ok, msg = probe(ctx, path)
        if ok:
            ok_count += 1
        print("%-34s %s" % (name, msg))
    print()
    print("可解析 %d / %d" % (ok_count, len(targets)))


if __name__ == "__main__":
    main()
