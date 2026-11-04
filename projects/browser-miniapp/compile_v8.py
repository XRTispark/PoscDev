#!/usr/bin/env python3

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""Compile JS to QuickJS bytecode - try different JSValue layouts."""
import sys, os, ctypes

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
lib = ctypes.CDLL(DLL_PATH)

class JSValueUnion(ctypes.Union):
    _fields_ = [
        ('int32', ctypes.c_int32),
        ('float64', ctypes.c_double),
        ('ptr', ctypes.c_void_p),
    ]

# Try BOTH layouts
class JSValue_TagFirst(ctypes.Structure):
    _fields_ = [('tag', ctypes.c_int64), ('u', JSValueUnion)]

class JSValue_UnionFirst(ctypes.Structure):
    _fields_ = [('u', JSValueUnion), ('tag', ctypes.c_int64)]

lib.JS_NewRuntime.restype = ctypes.c_void_p; lib.JS_NewRuntime.argtypes = []
lib.JS_NewContext.restype = ctypes.c_void_p; lib.JS_NewContext.argtypes = [ctypes.c_void_p]
lib.JS_SetMemoryLimit.restype = None; lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_SetMaxStackSize.restype = None; lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

# Try tag-first layout
print("=== Layout 1: tag first ===")
lib.JS_Eval.restype = JSValue_TagFirst
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]
lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue_TagFirst, ctypes.c_int]

rt = lib.JS_NewRuntime()
lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)
lib.JS_SetMaxStackSize(rt, 1024 * 1024)
ctx = lib.JS_NewContext(rt)
print(f"Context: 0x{ctx:x}")

src = b'var x = 1;'
result1 = lib.JS_Eval(ctx, src, len(src), b'test.js', 32)
ptr_val = result1.u.ptr if result1.u.ptr else 0
print(f"  tag={result1.tag}, u.ptr=0x{ptr_val:x}, u.int32={result1.u.int32}")

# Try union-first layout
print("\n=== Layout 2: union first ===")
lib2 = ctypes.CDLL(DLL_PATH)
lib2.JS_NewRuntime.restype = ctypes.c_void_p; lib2.JS_NewRuntime.argtypes = []
lib2.JS_NewContext.restype = ctypes.c_void_p; lib2.JS_NewContext.argtypes = [ctypes.c_void_p]
lib2.JS_SetMemoryLimit.restype = None; lib2.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib2.JS_SetMaxStackSize.restype = None; lib2.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib2.JS_Eval.restype = JSValue_UnionFirst
lib2.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]
lib2.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib2.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue_UnionFirst, ctypes.c_int]

rt2 = lib2.JS_NewRuntime()
lib2.JS_SetMemoryLimit(rt2, 256 * 1024 * 1024)
lib2.JS_SetMaxStackSize(rt2, 1024 * 1024)
ctx2 = lib2.JS_NewContext(rt2)
print(f"Context: 0x{ctx2:x}")

result2 = lib2.JS_Eval(ctx2, src, len(src), b'test.js', 32)
ptr_val2 = result2.u.ptr if result2.u.ptr else 0
print(f"  tag={result2.tag}, u.ptr=0x{ptr_val2:x}, u.int32={result2.u.int32}")

# Write bytecode with whichever looks correct
for name, lib_used, ctx_used, result in [("tag-first", lib, ctx, result1), ("union-first", lib2, ctx2, result2)]:
    if result.tag in (-2, -3, 6, 0):  # valid JS tags
        print(f"\n=== {name} looks valid (tag={result.tag}) ===")
        size = ctypes.c_size_t(0)
        buf = lib_used.JS_WriteObject(ctx_used, ctypes.byref(size), result, 0)
        if buf:
            bc = bytes(buf[:size.value])
            print(f"  Bytecode: {size.value} bytes, tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
            print(f"  First 20: {bc[:20].hex()}")
        else:
            print("  WriteObject returned NULL")

sys.stdout.flush()
sys.exit(0)
