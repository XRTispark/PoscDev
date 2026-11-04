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

"""Debug: Check if JS_DetectModule is the cause of module bytecode."""
import sys, os, ctypes

class JSValueUnion(ctypes.Union):
    _fields_ = [('int32', ctypes.c_int32), ('float64', ctypes.c_double), ('ptr', ctypes.c_void_p)]

class JSValue(ctypes.Structure):
    _fields_ = [('tag', ctypes.c_int64), ('u', JSValueUnion)]

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
lib = ctypes.CDLL(DLL_PATH)

# Setup signatures
lib.JS_NewRuntime.restype = ctypes.c_void_p; lib.JS_NewRuntime.argtypes = []
lib.JS_NewContext.restype = ctypes.c_void_p; lib.JS_NewContext.argtypes = [ctypes.c_void_p]
lib.JS_Eval.restype = JSValue
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]
lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_SetMemoryLimit.restype = None; lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_SetMaxStackSize.restype = None; lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

# Check if JS_DetectModule is exported
try:
    lib.JS_DetectModule.restype = ctypes.c_int
    lib.JS_DetectModule.argtypes = [ctypes.c_char_p, ctypes.c_int]
    print("JS_DetectModule is exported!")
except AttributeError:
    print("JS_DetectModule NOT exported")

rt = lib.JS_NewRuntime()
lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)
lib.JS_SetMaxStackSize(rt, 1024 * 1024)
ctx = lib.JS_NewContext(rt)
print(f"Runtime: 0x{rt:x}, Context: 0x{ctx:x}")

# Test 1: Check JS_DetectModule on various sources
sources = [
    (b'var x = 1;', "var x = 1;"),
    (b'function f() { return 1; }', "function f() {...}"),
    (b'var DEBUG = false;', "var DEBUG = false;"),
]

for src, desc in sources:
    try:
        result = lib.JS_DetectModule(src, len(src))
        print(f"JS_DetectModule({desc}): {result}")
    except Exception as e:
        print(f"JS_DetectModule({desc}): ERROR - {e}")

# Test 2: Compile with different flag combinations
print("\n--- Compilation tests ---")
src_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_source.js')
with open(src_file, 'r', encoding='utf-8') as f:
    source = f.read()
source_bytes = source.encode('utf-8')

# Try detecting module
try:
    is_mod = lib.JS_DetectModule(source_bytes, len(source_bytes))
    print(f"JS_DetectModule(app_source.js): {is_mod}")
except Exception as e:
    print(f"JS_DetectModule(app_source.js): ERROR - {e}")

# Test with explicit COMPILE_ONLY (no MODULE type)
flags = 32  # JS_EVAL_FLAG_COMPILE_ONLY only
result = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b'app.js', flags)
print(f"\nEval with flags=32 (COMPILE_ONLY): tag={result.tag}")
# tag -2 = FUNCTION_BYTECODE, -3 = MODULE

# Try with explicit TYPE_GLOBAL
flags2 = 32 | 0  # COMPILE_ONLY | TYPE_GLOBAL
result2 = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b'app.js', flags2)
print(f"Eval with flags=32|0 (COMPILE_ONLY|GLOBAL): tag={result2.tag}")

# Write bytecode from result
size = ctypes.c_size_t(0)
buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
if buf:
    bc = bytes(buf[:size.value])
    print(f"\nBytecode: {size.value} bytes, tag=0x{bc[0]:02x}, ver=0x{bc[1]:02x}")
else:
    print("\nJS_WriteObject returned NULL")

import sys; sys.stdout.flush(); sys.exit(0)
