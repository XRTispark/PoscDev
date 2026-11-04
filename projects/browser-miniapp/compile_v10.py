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

"""Compile JS to QuickJS bytecode - try different argument orders for WriteObject."""
import sys, os, ctypes

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
lib = ctypes.CDLL(DLL_PATH)

class JSValueUnion(ctypes.Union):
    _fields_ = [('int32', ctypes.c_int32), ('float64', ctypes.c_double), ('ptr', ctypes.c_void_p)]

class JSValue(ctypes.Structure):
    _fields_ = [('u', JSValueUnion), ('tag', ctypes.c_int64)]

lib.JS_NewRuntime.restype = ctypes.c_void_p; lib.JS_NewRuntime.argtypes = []
lib.JS_NewContext.restype = ctypes.c_void_p; lib.JS_NewContext.argtypes = [ctypes.c_void_p]
lib.JS_SetMemoryLimit.restype = None; lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_SetMaxStackSize.restype = None; lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_Eval.restype = JSValue
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]

rt = lib.JS_NewRuntime()
lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)
lib.JS_SetMaxStackSize(rt, 1024 * 1024)
ctx = lib.JS_NewContext(rt)
print(f"Context: 0x{ctx:x}")

# Test with simple source
src = b'var x = 1 + 2;'
result = lib.JS_Eval(ctx, src, len(src), b'test.js', 32)
print(f"Result: tag={result.tag}, u.ptr=0x{result.u.ptr:x}")

# Extract values
arr = (ctypes.c_uint64 * 2).from_buffer(result)
val_u = arr[0]
val_tag = arr[1]
print(f"  val_u=0x{val_u:016x}, val_tag=0x{val_tag:016x}")

size = ctypes.c_size_t(0)

# Try 4 different orderings for WriteObject
for name, lib_obj, order in [
    ("u,tag", ctypes.CDLL(DLL_PATH), (val_u, val_tag)),
    ("tag,u", ctypes.CDLL(DLL_PATH), (val_tag, val_u)),
]:
    try:
        lib_obj.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
        lib_obj.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                            ctypes.c_uint64, ctypes.c_uint64, ctypes.c_int]
        sz = ctypes.c_size_t(0)
        buf = lib_obj.JS_WriteObject(ctx, ctypes.byref(sz), order[0], order[1], 0)
        if buf:
            bc = bytes(buf[:sz.value])
            print(f"\n{name}: {sz.value} bytes")
            if sz.value >= 4:
                print(f"  tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
                print(f"  first 20: {bc[:20].hex()}")
            else:
                print(f"  hex: {bc.hex()}")
        else:
            print(f"\n{name}: NULL")
    except Exception as e:
        print(f"\n{name}: ERROR - {e}")

# Also try with the readable flag (last arg = 1)
print("\n--- With READABLE flag ---")
for name, lib_obj, order in [
    ("u,tag", ctypes.CDLL(DLL_PATH), (val_u, val_tag)),
    ("tag,u", ctypes.CDLL(DLL_PATH), (val_tag, val_u)),
]:
    try:
        lib_obj.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
        lib_obj.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                            ctypes.c_uint64, ctypes.c_uint64, ctypes.c_int]
        sz = ctypes.c_size_t(0)
        buf = lib_obj.JS_WriteObject(ctx, ctypes.byref(sz), order[0], order[1], 1)
        if buf:
            bc = bytes(buf[:sz.value])
            print(f"\n{name} (readable): {sz.value} bytes")
            if sz.value >= 4:
                print(f"  tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
                print(f"  first 20: {bc[:20].hex()}")
            else:
                print(f"  hex: {bc.hex()}")
        else:
            print(f"\n{name} (readable): NULL")
    except Exception as e:
        print(f"\n{name} (readable): ERROR - {e}")

sys.stdout.flush()
sys.exit(0)
