# -*- coding: utf-8 -*-
"""在 Windows 侧用 libquickjs.dll 以 MODULE 模式编译，产出与设备一致的 tag=0x01。"""
import ctypes
import sys
import os

DLL = r'E:\A CODING\LoliCVi\vendor\quickjs-win64\lib\quickjs\libquickjs.dll'


class U(ctypes.Union):
    _fields_ = [('int32', ctypes.c_int32), ('float64', ctypes.c_double), ('ptr', ctypes.c_void_p)]


class JSValue(ctypes.Structure):
    _fields_ = [('u', U), ('tag', ctypes.c_int64)]


def main(src_path, out_path, modname):
    src = open(src_path, 'rb').read()
    lib = ctypes.CDLL(DLL)

    lib.JS_NewRuntime.restype = ctypes.c_void_p
    lib.JS_NewRuntime.argtypes = []
    lib.JS_NewContext.restype = ctypes.c_void_p
    lib.JS_NewContext.argtypes = [ctypes.c_void_p]
    lib.JS_Eval.restype = JSValue
    lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t,
                            ctypes.c_char_p, ctypes.c_int]
    lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
    lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
    lib.JS_GetException.restype = JSValue
    lib.JS_GetException.argtypes = [ctypes.c_void_p]
    lib.JS_ToCStringLen2.restype = ctypes.c_char_p
    lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                     JSValue, ctypes.c_int]
    lib.js_free.restype = None
    lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    rt = lib.JS_NewRuntime()
    ctx = lib.JS_NewContext(rt)

    # JS_EVAL_TYPE_MODULE = 1, JS_EVAL_FLAG_COMPILE_ONLY = 1<<5 = 32
    flags = 1 | 32
    res = lib.JS_Eval(ctx, src, len(src), modname.encode(), flags)
    if res.tag == 6:
        exc = lib.JS_GetException(ctx)
        s = lib.JS_ToCStringLen2(ctx, None, exc, 0)
        print('COMPILE ERROR: %s' % (s.decode('utf-8', 'replace') if s else '?'))
        return 1

    size = ctypes.c_size_t(0)
    buf = lib.JS_WriteObject(ctx, ctypes.byref(size), res, 1 << 0)
    if not buf:
        print('JS_WriteObject NULL')
        return 1
    bc = bytes(buf[:size.value])
    print('%-22s %6d B  tag=0x%02x  head=%s' % (modname, len(bc), bc[0], bc[:16].hex()))
    open(out_path, 'wb').write(bc)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'app.js'))
