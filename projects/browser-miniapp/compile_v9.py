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

"""Compile JS to QuickJS bytecode - union-first layout, try different WriteObject calling."""
import sys, os, ctypes

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
lib = ctypes.CDLL(DLL_PATH)

class JSValueUnion(ctypes.Union):
    _fields_ = [('int32', ctypes.c_int32), ('float64', ctypes.c_double), ('ptr', ctypes.c_void_p)]

class JSValue(ctypes.Structure):
    """Union FIRST, tag SECOND - this is what the DLL uses."""
    _fields_ = [('u', JSValueUnion), ('tag', ctypes.c_int64)]

lib.JS_NewRuntime.restype = ctypes.c_void_p; lib.JS_NewRuntime.argtypes = []
lib.JS_NewContext.restype = ctypes.c_void_p; lib.JS_NewContext.argtypes = [ctypes.c_void_p]
lib.JS_SetMemoryLimit.restype = None; lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_SetMaxStackSize.restype = None; lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

# JS_Eval - returns 16-byte struct, ctypes handles hidden pointer
lib.JS_Eval.restype = JSValue
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]

rt = lib.JS_NewRuntime()
lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)
lib.JS_SetMaxStackSize(rt, 1024 * 1024)
ctx = lib.JS_NewContext(rt)
print(f"Context: 0x{ctx:x}")

# Compile a simple test first
src = b'var x = 1;'
result = lib.JS_Eval(ctx, src, len(src), b'test.js', 32)
print(f"Simple test: tag={result.tag}, u.ptr={result.u.ptr}")
# tag=-2 means FUNCTION_BYTECODE

# Now try different approaches to call JS_WriteObject
size = ctypes.c_size_t(0)

# Approach 1: Define WriteObject with struct argtype (ctypes handles struct-by-value)
print("\n--- Approach 1: struct argtype ---")
try:
    lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
    lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
    buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
    if buf:
        bc = bytes(buf[:size.value])
        print(f"  SUCCESS: {size.value} bytes, tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
    else:
        print("  WriteObject returned NULL")
except Exception as e:
    print(f"  Error: {e}")

# Approach 2: Pass as two uint64 values (struct in two registers)
print("\n--- Approach 2: two uint64 values ---")
try:
    lib2 = ctypes.CDLL(DLL_PATH)
    lib2.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
    lib2.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                     ctypes.c_uint64, ctypes.c_uint64, ctypes.c_int]
    # Extract the two uint64 values from the struct
    arr = (ctypes.c_uint64 * 2).from_buffer(result)
    val_u = arr[0]  # union value
    val_tag = arr[1]  # tag value
    print(f"  val_u=0x{val_u:016x}, val_tag=0x{val_tag:016x}")
    buf = lib2.JS_WriteObject(ctx, ctypes.byref(size), val_u, val_tag, 0)
    if buf:
        bc = bytes(buf[:size.value])
        print(f"  SUCCESS: {size.value} bytes, tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
    else:
        print("  WriteObject returned NULL")
except Exception as e:
    print(f"  Error: {e}")

# Approach 3: Pass struct pointer (hidden pointer convention)
print("\n--- Approach 3: struct pointer ---")
try:
    lib3 = ctypes.CDLL(DLL_PATH)
    lib3.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
    lib3.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                     ctypes.c_void_p, ctypes.c_int]
    buf = lib3.JS_WriteObject(ctx, ctypes.byref(size), ctypes.byref(result), 0)
    if buf:
        bc = bytes(buf[:size.value])
        print(f"  SUCCESS: {size.value} bytes, tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
    else:
        print("  WriteObject returned NULL")
except Exception as e:
    print(f"  Error: {e}")

sys.stdout.flush()
sys.exit(0)
