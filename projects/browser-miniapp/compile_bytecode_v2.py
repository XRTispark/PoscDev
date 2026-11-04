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

"""Compile JS to QuickJS bytecode using ctypes with JS_NewContextRaw."""

import ctypes
import os
import sys
import struct

DLL_PATH = r"vendor/quickjs-win64\lib\quickjs\libquickjs.dll"

class JSValueUnion(ctypes.Union):
    _fields_ = [
        ("int32", ctypes.c_int32),
        ("float64", ctypes.c_double),
        ("ptr", ctypes.c_void_p),
    ]

class JSValue(ctypes.Structure):
    _fields_ = [
        ("tag", ctypes.c_int64),
        ("u", JSValueUnion),
    ]

DEVICE_BC_VERSION = 0xae

def patch_bytecode(bytecode):
    if len(bytecode) < 3:
        return bytecode
    patched = bytearray(bytecode)
    patched[1] = DEVICE_BC_VERSION
    tag = bytecode[0]
    version = bytecode[1]
    flags = bytecode[2]
    print(f"Original: tag=0x{tag:02x}, version=0x{version:02x}, flags=0x{flags:02x}")
    print(f"Patched:  tag=0x{patched[0]:02x}, version=0x{patched[1]:02x}, flags=0x{patched[2]:02x}")
    return bytes(patched)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(script_dir, "app_source.js")
    if not os.path.exists(source_path):
        print(f"Error: {source_path} not found.")
        sys.exit(1)

    with open(source_path, "r", encoding="utf-8") as f:
        source = f.read()
    print(f"Source: {len(source)} bytes")

    print(f"Loading: {DLL_PATH}")
    try:
        lib = ctypes.CDLL(DLL_PATH)
    except Exception as e:
        print(f"Failed to load DLL: {e}")
        sys.exit(1)

    # Setup all function signatures
    lib.JS_NewRuntime.restype = ctypes.c_void_p
    lib.JS_NewRuntime.argtypes = []

    lib.JS_NewContextRaw.restype = ctypes.c_void_p
    lib.JS_NewContextRaw.argtypes = [ctypes.c_void_p]

    lib.JS_AddIntrinsicBaseObjects.restype = None
    lib.JS_AddIntrinsicBaseObjects.argtypes = [ctypes.c_void_p]

    lib.JS_Eval.restype = JSValue
    lib.JS_Eval.argtypes = [
        ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t,
        ctypes.c_char_p, ctypes.c_int,
    ]

    lib.JS_WriteObject.restype = ctypes.POINTER(ctypes.c_uint8)
    lib.JS_WriteObject.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int,
    ]

    lib.JS_ToCStringLen2.restype = ctypes.c_char_p
    lib.JS_ToCStringLen2.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), JSValue, ctypes.c_int,
    ]

    lib.JS_FreeCString.restype = None
    lib.JS_FreeCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

    lib.JS_GetException.restype = JSValue
    lib.JS_GetException.argtypes = [ctypes.c_void_p]

    lib.js_free.restype = None
    lib.js_free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    # Create runtime
    print("Creating runtime...")
    rt = lib.JS_NewRuntime()
    if not rt:
        print("JS_NewRuntime failed")
        sys.exit(1)
    print(f"  Runtime: 0x{rt:x}")

    # Use JS_NewContextRaw instead of JS_NewContext to avoid crash
    print("Creating raw context...")
    ctx = lib.JS_NewContextRaw(rt)
    if not ctx:
        print("JS_NewContextRaw failed")
        sys.exit(1)
    print(f"  Context: 0x{ctx:x}")

    # Add only base intrinsics (avoid crash from full JS_NewContext)
    print("Adding base intrinsics...")
    try:
        lib.JS_AddIntrinsicBaseObjects(ctx)
        print("  Base objects added")
    except Exception as e:
        print(f"  Warning: {e}")

    # Compile JS
    JS_EVAL_TYPE_GLOBAL = 0
    JS_EVAL_FLAG_COMPILE_ONLY = (1 << 5)
    JS_TAG_EXCEPTION = 6

    flags = JS_EVAL_TYPE_GLOBAL | JS_EVAL_FLAG_COMPILE_ONLY
    source_bytes = source.encode('utf-8')

    print("Compiling JS...")
    try:
        result = lib.JS_Eval(ctx, source_bytes, len(source_bytes), b"app.js", flags)
    except Exception as e:
        print(f"JS_Eval crashed: {e}")
        os._exit(1)

    if result.tag == JS_TAG_EXCEPTION:
        print("JS_Eval returned exception!")
        exc = lib.JS_GetException(ctx)
        err_str = lib.JS_ToCStringLen2(ctx, None, exc, 0)
        if err_str:
            err_msg = err_str.decode('utf-8', errors='replace')
            print(f"Error: {err_msg}")
            lib.JS_FreeCString(ctx, err_str)
        os._exit(1)

    print(f"JS_Eval succeeded, tag={result.tag}")

    # Write bytecode
    print("Writing bytecode...")
    size = ctypes.c_size_t(0)
    try:
        buf = lib.JS_WriteObject(ctx, ctypes.byref(size), result, 0)
    except Exception as e:
        print(f"JS_WriteObject crashed: {e}")
        os._exit(1)

    if not buf:
        print("JS_WriteObject returned NULL!")
        os._exit(1)

    bytecode_size = size.value
    print(f"Bytecode size: {bytecode_size} bytes")
    bytecode = bytes(buf[:bytecode_size])
    lib.js_free(ctx, ctypes.cast(buf, ctypes.c_void_p))

    print(f"First 32 bytes: {bytecode[:32].hex()}")

    # Patch version
    patched = patch_bytecode(bytecode)

    # Save
    out_path = os.path.join(script_dir, "app.js.bin")
    with open(out_path, "wb") as f:
        f.write(patched)
    print(f"\nBytecode saved: {out_path}")
    print(f"Size: {len(patched)} bytes")
    print(f"First 4 bytes: {patched[:4].hex()}")

    os._exit(0)


if __name__ == "__main__":
    main()
