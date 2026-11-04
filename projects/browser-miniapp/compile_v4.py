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

"""Compile JS to QuickJS bytecode - try full context with error recovery."""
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
lib.JS_AddIntrinsicDate.restype = None; lib.JS_AddIntrinsicDate.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicEval.restype = None; lib.JS_AddIntrinsicEval.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicRegExp.restype = None; lib.JS_AddIntrinsicRegExp.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicJSON.restype = None; lib.JS_AddIntrinsicJSON.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicPromise.restype = None; lib.JS_AddIntrinsicPromise.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicMapSet.restype = None; lib.JS_AddIntrinsicMapSet.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicTypedArrays.restype = None; lib.JS_AddIntrinsicTypedArrays.argtypes = [ctypes.c_void_p]
lib.JS_AddIntrinsicBigInt.restype = None; lib.JS_AddIntrinsicBigInt.argtypes = [ctypes.c_void_p]
lib.JS_Eval.restype = JSValue
lib.JS_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int]
lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
lib.JS_WriteObject.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_ToCStringLen2.restype = ctypes.c_char_p
lib.JS_ToCStringLen2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int]
lib.JS_FreeCString.restype = None; lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lib.JS_GetException.restype = JSValue; lib.JS_GetException.argtypes = [ctypes.c_void_p]
lib.js_free.restype = None; lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
lib.JS_SetMemoryLimit.restype = None; lib.JS_SetMemoryLimit.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.JS_SetMaxStackSize.restype = None; lib.JS_SetMaxStackSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

rt = lib.JS_NewRuntime()
lib.JS_SetMemoryLimit(rt, 256 * 1024 * 1024)  # 256MB
lib.JS_SetMaxStackSize(rt, 1024 * 1024)  # 1MB stack

ctx = lib.JS_NewContextRaw(rt)
print('Raw context created')

# Add intrinsics one by one
for name, func in [
    ('BaseObjects', lib.JS_AddIntrinsicBaseObjects),
    ('Date', lib.JS_AddIntrinsicDate),
    ('Eval', lib.JS_AddIntrinsicEval),
    ('RegExp', lib.JS_AddIntrinsicRegExp),
    ('JSON', lib.JS_AddIntrinsicJSON),
    ('MapSet', lib.JS_AddIntrinsicMapSet),
    ('TypedArrays', lib.JS_AddIntrinsicTypedArrays),
    ('BigInt', lib.JS_AddIntrinsicBigInt),
    ('Promise', lib.JS_AddIntrinsicPromise),
]:
    try:
        func(ctx)
        print(f'  Added {name}')
    except Exception as e:
        print(f'  Failed {name}: {e}')

print('Context fully initialized')

with open('app_source.js', 'r', encoding='utf-8') as f:
    source = f.read()
print(f'Source: {len(source)} bytes')

# JS_EVAL_TYPE_GLOBAL=0, JS_EVAL_FLAG_COMPILE_ONLY=32
flags = 32  # JS_EVAL_FLAG_COMPILE_ONLY only (TYPE_GLOBAL is 0)
source_bytes = source.encode('utf-8')
print('Compiling...')
result = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b'app.js', flags)
print(f'Result tag: {result.tag}, u.int32: {result.u.int32}')

if result.tag == 6:  # JS_TAG_EXCEPTION
    print('Exception!')
    exc = lib.JS_GetException(ctx)
    err = lib.JS_ToCStringLen2(ctx, None, exc, 0)
    if err:
        msg = err.decode('utf-8', errors='replace')
        print(f'Error: {msg}')
        lib.JS_FreeCString(ctx, err)
    os._exit(1)
elif result.tag == -2:  # JS_TAG_FUNCTION_BYTECODE
    print('Got function bytecode!')
elif result.tag == -3:  # JS_TAG_MODULE
    print('Got module (will need tag patching)')
else:
    print(f'Unexpected tag: {result.tag}')
    # Try writing anyway
    pass

# Write bytecode
size = ctypes.c_size_t(0)
print('Writing bytecode...')
buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
if not buf:
    print('WriteObject returned NULL - trying with readable=1')
    buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 1)
    if not buf:
        print('Still NULL. Cannot get bytecode.')
        os._exit(1)
    print('Got readable bytecode')

bytecode = bytes(buf[:size.value])
print(f'Bytecode: {size.value} bytes')
print(f'First 4 bytes: {bytecode[:4].hex()}')
lib.js_free(ctx, ctypes.cast(buf, ctypes.c_void_p))

# Patch version 0xec -> 0xae
patched = bytearray(bytecode)
if len(patched) > 1:
    print(f'Original version: 0x{patched[1]:02x}')
    patched[1] = 0xae
    # If tag is 0x02 (module), change to 0x01 (bytecode)
    if patched[0] == 0x02:
        patched[0] = 0x01
        print('Changed tag 0x02->0x01')
    print(f'Patched: {bytes(patched[:4]).hex()}')

with open('app.js.bin', 'wb') as f:
    f.write(patched)
print(f'Saved app.js.bin: {len(patched)} bytes')
os._exit(0)
