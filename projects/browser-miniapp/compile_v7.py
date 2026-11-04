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

"""Compile JS to QuickJS bytecode - try NAN boxing (JSValue = uint64).

The Windows QuickJS DLL appears to use NAN boxing where JSValue is 8 bytes,
not 16 bytes. This means we need to decode the tag from the upper bits.
"""
import sys, os, ctypes

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
lib = ctypes.CDLL(DLL_PATH)
print("DLL loaded")

# Use uint64 for JSValue (NAN boxing mode)
lib.JS_NewRuntime.restype = ctypes.c_void_p; lib.JS_NewRuntime.argtypes = []
lib.JS_NewContext.restype = ctypes.c_void_p; lib.JS_NewContext.argtypes = [ctypes.c_void_p]
lib.JS_SetMemoryLimit.restype = None; lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_SetMaxStackSize.restype = None; lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

# JS_Eval returns JSValue (uint64 in NAN boxing)
lib.JS_Eval.restype = ctypes.c_uint64
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]

# JS_WriteObject takes JSValue as uint64
lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.c_uint64, ctypes.c_int]

lib.JS_GetException.restype = ctypes.c_uint64
lib.JS_GetException.argtypes = [ctypes.c_void_p]
lib.JS_ToCStringLen2.restype = ctypes.c_char_p
lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.c_uint64, ctypes.c_int]
lib.JS_FreeCString.restype = None; lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

def get_tag(v):
    """Extract tag from NAN-boxed JSValue."""
    upper32 = (v >> 32) & 0xFFFFFFFF
    if upper32 == 0:
        return 0  # JS_TAG_INT
    elif upper32 == 0x1:
        return 1  # JS_TAG_BOOL
    elif upper32 == 0x2:
        return 2  # JS_TAG_NULL
    elif upper32 == 0x3:
        return 3  # JS_TAG_UNDEFINED
    elif upper32 >= 0xFFFE:
        return (int(upper32) | 0xFFFF0000) & 0xFFFFFFFF  # negative tag
    return int(upper32) | (-(int(v) >> 63) << 32)  # handle sign

rt = lib.JS_NewRuntime()
lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)
lib.JS_SetMaxStackSize(rt, 1024 * 1024)
ctx = lib.JS_NewContext(rt)
print(f"Runtime: 0x{rt:x}, Context: 0x{ctx:x}")

# Read source
src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_source.js')
with open(src_path, 'r', encoding='utf-8') as f:
    source = f.read()
source_bytes = source.encode('utf-8')
print(f"Source: {len(source_bytes)} bytes")

# Compile - JS_EVAL_FLAG_COMPILE_ONLY = 32, TYPE_GLOBAL = 0
flags = 32
result = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b'app.js', flags)
print(f"Raw result: 0x{result:016x}")
print(f"  Upper 32: 0x{(result >> 32) & 0xFFFFFFFF:08x}")
print(f"  Lower 32: 0x{result & 0xFFFFFFFF:08x}")

# Decode tag
tag = get_tag(result)
print(f"  Decoded tag: {tag}")

# Try to write bytecode
size = ctypes.c_size_t(0)
buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
if buf:
    bc = bytes(buf[:size.value])
    print(f"\nBytecode: {size.value} bytes")
    print(f"  Tag: 0x{bc[0]:02x}, Version: 0x{bc[1]:02x}")
    print(f"  First 20: {bc[:20].hex()}")

    # Patch version 0xec -> 0xae
    patched = bytearray(bc)
    patched[1] = 0xae
    print(f"  Patched: tag=0x{patched[0]:02x}, ver=0x{patched[1]:02x}")

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_compiled_v7.bin')
    with open(out_path, 'wb') as f:
        f.write(patched)
    print(f"  Saved to: {out_path}")
else:
    print("\nJS_WriteObject returned NULL")
    # Check if it's an exception
    if tag == 6:  # JS_TAG_EXCEPTION
        exc = lib.JS_GetException(ctx)
        err = lib.JS_ToCStringLen2(ctx, None, exc, 0)
        if err:
            print(f"  Exception: {err.decode('utf-8', errors='replace')}")
            lib.JS_FreeCString(ctx, err)

sys.stdout.flush()
sys.exit(0)
