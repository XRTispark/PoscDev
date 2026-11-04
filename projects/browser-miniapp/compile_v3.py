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

"""Compile JS to QuickJS bytecode using JS_NewContextRaw."""
import sys, os, ctypes

class JSValueUnion(ctypes.Union):
    _fields_ = [('int32', ctypes.c_int32), ('float64', ctypes.c_double), ('ptr', ctypes.c_void_p)]

class JSValue(ctypes.Structure):
    _fields_ = [('tag', ctypes.c_int64), ('u', JSValueUnion)]

DLL_PATH = r'vendor/quickjs-win64\lib\quickjs\libquickjs.dll'
lib = ctypes.CDLL(DLL_PATH)

lib.JS_NewRuntime.restype = ctypes.c_void_p; lib.JS_NewRuntime.argtypes = []
lib.JS_NewContextRaw.restype = ctypes.c_void_p; lib.JS_NewContextRaw.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicBaseObjects.restype = None; lib.JS_AddIntrinsicBaseObjects.argtypes = [ctypes.c_void_p]
lib.JS_Eval.restype = JSValue
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]
lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_ToCStringLen2.restype = ctypes.c_char_p
lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_FreeCString.restype = None; lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lib.JS_GetException.restype = JSValue; lib.JS_GetException.argtypes = [ctypes.c_void_p]
lib.js_free.restype = None; lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

rt = lib.JS_NewRuntime()
ctx = lib.JS_NewContextRaw(rt)
lib.JS_AddIntrinsicBaseObjects(ctx)
print('Context ready')

with open('app_source.js', 'r', encoding='utf-8') as f:
    source = f.read()
print(f'Source: {len(source)} bytes')

JS_EVAL_FLAG_COMPILE_ONLY = 32
flags = JS_EVAL_FLAG_COMPILE_ONLY
source_bytes = source.encode('utf-8')
print('Compiling...')
result = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b'app.js', flags)
print(f'Result tag: {result.tag}')

if result.tag == 6:
    exc = lib.JS_GetException(ctx)
    err = lib.JS_ToCStringLen2(ctx, None, exc, 0)
    if err:
        msg = err.decode('utf-8', errors='replace')
        print(f'Error: {msg}')
        lib.JS_FreeCString(ctx, err)
    os._exit(1)

size = ctypes.c_size_t(0)
buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
if not buf:
    print('WriteObject returned NULL')
    os._exit(1)

bytecode = bytes(buf[:size.value])
print(f'Bytecode: {size.value} bytes')
print(f'First 4 bytes: {bytecode[:4].hex()}')
lib.js_free(ctx, ctypes.cast(buf, ctypes.c_void_p))

# Patch version 0xec -> 0xae to match device
patched = bytearray(bytecode)
patched[1] = 0xae
print(f'Patched: {bytes(patched[:4]).hex()}')

with open('app.js.bin', 'wb') as f:
    f.write(patched)
print(f'Saved app.js.bin: {len(patched)} bytes')
os._exit(0)
