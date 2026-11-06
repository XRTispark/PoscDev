# -*- coding: utf-8 -*-
"""
用 ctypes 调用 libquickjs.dll，把 JS 编译成设备可用的字节码。

qjsc -c 产出 tag=0x02（MODULE），设备只认 tag=0x01（FUNCTION_BYTECODE）。
这里用 JS_Eval(COMPILE_ONLY) 得到函数对象，再 JS_WriteObject 写出，
得到与设备一致的结构。
"""
import ctypes
import os
import sys


DLL = r'E:\A CODING\LoliCVi\vendor\quickjs-win64\lib\quickjs\libquickjs.dll'


class JSValueUnion(ctypes.Union):
    _fields_ = [
        ('int32', ctypes.c_int32),
        ('float64', ctypes.c_double),
        ('ptr', ctypes.c_void_p),
    ]


class JSValue(ctypes.Structure):
    _fields_ = [
        ('u', JSValueUnion),
        ('tag', ctypes.c_int64),
    ]


def main(src_path, out_path):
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
    lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                   JSValue, ctypes.c_int]
    lib.JS_ToCStringLen2.restype = ctypes.c_char_p
    lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                     JSValue, ctypes.c_int]
    lib.JS_GetException.restype = JSValue
    lib.JS_GetException.argtypes = [ctypes.c_void_p]
    lib.js_free.restype = None
    lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    rt = lib.JS_NewRuntime()
    if not rt:
        raise SystemExit('JS_NewRuntime failed')
    ctx = lib.JS_NewContext(rt)
    if not ctx:
        raise SystemExit('JS_NewContext failed')

    JS_EVAL_TYPE_GLOBAL = 0
    JS_EVAL_FLAG_COMPILE_ONLY = 1 << 5
    flags = JS_EVAL_TYPE_GLOBAL | JS_EVAL_FLAG_COMPILE_ONLY

    res = lib.JS_Eval(ctx, src, len(src), b'app.js', flags)
    if res.tag == 6:  # JS_TAG_EXCEPTION
        exc = lib.JS_GetException(ctx)
        s = lib.JS_ToCStringLen2(ctx, None, exc, 0)
        print('COMPILE ERROR: %s' % (s.decode('utf-8', 'replace') if s else '?'))
        sys.exit(1)

    size = ctypes.c_size_t(0)
    # JS_WRITE_OBJ_BYTECODE = 1<<0：把函数对象写成字节码（设备需要这个）
    JS_WRITE_OBJ_BYTECODE = 1 << 0
    buf = lib.JS_WriteObject(ctx, ctypes.byref(size), res, JS_WRITE_OBJ_BYTECODE)
    if not buf:
        raise SystemExit('JS_WriteObject returned NULL')

    bc = bytes(buf[:size.value])
    lib.js_free(ctx, ctypes.cast(buf, ctypes.c_void_p))

    print('bytecode: %d bytes  tag=0x%02x  head=%s' % (len(bc), bc[0], bc[:12].hex()))
    open(out_path, 'wb').write(bc)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
