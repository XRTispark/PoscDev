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

"""Compile JS to QuickJS function bytecode (not module) via ctypes.

Key fix: Use JS_NewContext (full init) instead of JS_NewContextRaw + manual intrinsics.
This ensures the context is properly initialized before compilation.
"""
import sys, os, ctypes, struct as pystruct

# --- JSValue struct for 64-bit (no NAN boxing) ---
class JSValueUnion(ctypes.Union):
    _fields_ = [
        ('int32', ctypes.c_int32),
        ('float64', ctypes.c_double),
        ('ptr', ctypes.c_void_p),
    ]

class JSValue(ctypes.Structure):
    _fields_ = [
        ('tag', ctypes.c_int64),
        ('u', JSValueUnion),
    ]

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
print(f"Loading: {DLL_PATH}")
lib = ctypes.CDLL(DLL_PATH)
print("DLL loaded")

# --- Setup function signatures ---
lib.JS_NewRuntime.restype = ctypes.c_void_p
lib.JS_NewRuntime.argtypes = []

lib.JS_NewContext.restype = ctypes.c_void_p
lib.JS_NewContext.argtypes = [ctypes.c_void_p]

lib.JS_FreeContext.restype = None
lib.JS_FreeContext.argtypes = [ctypes.c_void_p]

lib.JS_FreeRuntime.restype = None
lib.JS_FreeRuntime.argtypes = [ctypes.c_void_p]

lib.JS_Eval.restype = JSValue
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]

lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]

lib.JS_FreeCString.restype = None
lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

lib.JS_GetException.restype = JSValue
lib.JS_GetException.argtypes = [ctypes.c_void_p]

lib.JS_ToCStringLen2.restype = ctypes.c_char_p
lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]

lib.JS_SetMemoryLimit.restype = None
lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

lib.JS_SetMaxStackSize.restype = None
lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

# Tags
JS_TAG_EXCEPTION = 6
JS_TAG_FUNCTION_BYTECODE = -2
JS_TAG_MODULE = -3

# Eval flags
JS_EVAL_FLAG_COMPILE_ONLY = 32
JS_EVAL_TYPE_GLOBAL = 0
JS_EVAL_TYPE_MODULE = 1

# --- Create runtime ---
print("Creating runtime...")
rt = lib.JS_NewRuntime()
if not rt:
    print("ERROR: JS_NewRuntime returned NULL")
    sys.exit(1)
print(f"  Runtime: 0x{rt:x}")

lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)
lib.JS_SetMaxStackSize(rt, 1024 * 1024)

# --- Create context (full init, not raw) ---
print("Creating context (full init)...")
ctx = lib.JS_NewContext(rt)
if not ctx:
    print("ERROR: JS_NewContext returned NULL")
    sys.exit(1)
print(f"  Context: 0x{ctx:x}")

# --- Read source ---
src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_source.js')
print(f"\nReading source: {src_path}")
with open(src_path, 'r', encoding='utf-8') as f:
    source = f.read()
print(f"  Source: {len(source)} chars")

source_bytes = source.encode('utf-8')

# --- Compile as SCRIPT (not module) ---
# JS_EVAL_TYPE_GLOBAL = 0, JS_EVAL_FLAG_COMPILE_ONLY = 32
# This should produce JS_TAG_FUNCTION_BYTECODE, not JS_TAG_MODULE
flags = JS_EVAL_FLAG_COMPILE_ONLY | JS_EVAL_TYPE_GLOBAL
print(f"\nCompiling with flags={flags} (COMPILE_ONLY | TYPE_GLOBAL)...")
result = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b'app.js', flags)
print(f"  Result tag: {result.tag}")

if result.tag == JS_TAG_EXCEPTION:
    print("  EXCEPTION during compilation!")
    exc = lib.JS_GetException(ctx)
    err = lib.JS_ToCStringLen2(ctx, None, exc, 0)
    if err:
        msg = err.decode('utf-8', errors='replace')
        print(f"  Error: {msg}")
        lib.JS_FreeCString(ctx, err)
    lib.JS_FreeContext(ctx)
    lib.JS_FreeRuntime(rt)
    sys.exit(1)
elif result.tag == JS_TAG_FUNCTION_BYTECODE:
    print("  Got FUNCTION_BYTECODE (tag -2) - correct!")
elif result.tag == JS_TAG_MODULE:
    print("  Got MODULE (tag -3) - will try to extract inner function")
else:
    print(f"  Unexpected tag: {result.tag}")

# --- Write bytecode ---
print("\nWriting bytecode...")
size = ctypes.c_size_t(0)
# JS_WRITE_OBJ_REFERENCE = 0, JS_WRITE_OBJ_READABLE = 1
buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
if not buf:
    print("  JS_WriteObject returned NULL - trying READABLE mode")
    buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 1)
    if not buf:
        print("  Still NULL. Cannot get bytecode.")
        lib.JS_FreeContext(ctx)
        lib.JS_FreeRuntime(rt)
        sys.exit(1)

bytecode = bytes(buf[:size.value])
print(f"  Bytecode: {size.value} bytes")
print(f"  First 16 bytes: {bytecode[:16].hex()}")
print(f"  Tag: 0x{bytecode[0]:02x}, Version: 0x{bytecode[1]:02x}")

# --- Patch version 0xec -> 0xae ---
patched = bytearray(bytecode)
orig_tag = patched[0]
orig_ver = patched[1]
print(f"\n  Original: tag=0x{orig_tag:02x}, version=0x{orig_ver:02x}")

if orig_tag == 0x02:
    print("  WARNING: Tag is MODULE (0x02). Cannot simply change to 0x01.")
    print("  Module and function bytecode have different binary structures.")
    print("  Saving as-is for now...")

# Patch version
patched[1] = 0xae
print(f"  Patched: tag=0x{patched[0]:02x}, version=0x{patched[1]:02x}")

# Save
out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_compiled.bin')
with open(out_path, 'wb') as f:
    f.write(patched)
print(f"\n  Saved to: {out_path}")
print(f"  Size: {len(patched)} bytes")

# Cleanup
# Note: can't free the buf because js_free might not be exported
# Just exit
lib.JS_FreeContext(ctx)
lib.JS_FreeRuntime(rt)
print("\nDone.")
