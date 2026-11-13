# -*- coding: utf-8 -*-
"""
安全探针：在独立子进程中尝试用标准 QuickJS 解析单个 .js.bin，
对 tag 做多种变体尝试。每个变体一个子进程，崩溃不影响主流程。

用法:
  python tools/analyze/bc_probe_one.py <file.js.bin> <tag0> <tag1>
"""
import ctypes, sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DLL = r"E:\A CODING\LoliCVi\vendor\quickjs-win64\lib\quickjs\libquickjs.dll"


class U(ctypes.Union):
    _fields_ = [("int32", ctypes.c_int32), ("float64", ctypes.c_double),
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
lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_FreeCString.restype = None
lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
lib.js_free.restype = None
lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]


def main():
    path = sys.argv[1]
    tag_bytes = sys.argv[2] if len(sys.argv) > 2 else "2"
    tag = int(tag_bytes, 0)
    d = open(path, "rb").read()
    dd = bytes([tag]) + d[1:]

    rt = lib.JS_NewRuntime()
    ctx = lib.JS_NewContext(rt)
    v = lib.JS_ReadObject(ctx, dd, len(dd), 1)
    if v.tag == 6:
        e = lib.JS_GetException(ctx)
        n = ctypes.c_size_t(0)
        p = lib.JS_ToCStringLen2(ctx, ctypes.byref(n), e, 0)
        m = ctypes.string_at(p, n.value).decode("utf-8", "replace") if p else "?"
        if p:
            lib.JS_FreeCString(ctx, p)
        print("ERR %s" % m.split("\n")[0][:100])
        return 0

    n = ctypes.c_size_t(0)
    buf = lib.JS_WriteObject(ctx, ctypes.byref(n), v, 1)
    if not buf:
        print("ERR 回写失败")
        return 0
    out = bytes(buf[:n.value])
    lib.js_free(ctx, ctypes.cast(buf, ctypes.c_void_p))
    print("OK out=%d tag=%d" % (len(out), out[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
