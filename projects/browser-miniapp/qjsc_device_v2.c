/*
 * qjsc_device_v2.c - Compile JS to bytecode using device's libquickjs.so
 *
 * Uses dlopen to avoid needing libquickjs at compile time.
 * Compiles for armv7 (32-bit, NAN boxing JSValue = uint64_t).
 *
 * Compile:
 *   arm-none-linux-gnueabihf-gcc -o qjsc_device_v2 qjsc_device_v2.c -ldl
 *
 * Run on device:
 *   ./qjsc_device_v2 input.js output.bin
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <stdint.h>

/* On 32-bit ARM, QuickJS uses NAN boxing: JSValue = uint64_t */
typedef uint64_t JSValue;
typedef struct JSRuntime JSRuntime;
typedef struct JSContext JSContext;

/* Eval flags */
#define JS_EVAL_FLAG_COMPILE_ONLY 32

/* Tags (positive tags are in upper 32 bits of NAN-boxed value) */
#define JS_TAG_EXCEPTION 6
#define JS_TAG_FUNCTION_BYTECODE (-2)
#define JS_TAG_MODULE (-3)

/* Get tag from NAN-boxed JSValue */
static inline int js_get_tag(JSValue v) {
    uint32_t upper = (uint32_t)(v >> 32);
    if (upper == 0) return 0;  /* JS_TAG_INT */
    if (upper >= 0xFFF0) return -(0x10000 - (int)(upper & 0xFFFF));
    return (int)upper;
}

/* Function pointer types */
typedef JSRuntime* (*fn_JS_NewRuntime)(void);
typedef JSContext* (*fn_JS_NewContext)(JSRuntime*);
typedef void (*fn_JS_SetMemoryLimit)(JSRuntime*, size_t);
typedef void (*fn_JS_SetMaxStackSize)(JSRuntime*, size_t);
typedef JSValue (*fn_JS_Eval)(JSContext*, const char*, size_t, const char*, int);
typedef uint8_t* (*fn_JS_WriteObject)(JSContext*, size_t*, JSValue, int);
typedef JSValue (*fn_JS_GetException)(JSContext*);
typedef const char* (*fn_JS_ToCStringLen2)(JSContext*, size_t*, JSValue, int);
typedef void (*fn_JS_FreeCString)(JSContext*, const char*);
typedef void (*fn_JS_FreeValue)(JSContext*, JSValue);
typedef void (*fn_JS_FreeContext)(JSContext*);
typedef void (*fn_JS_FreeRuntime)(JSRuntime*);

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s input.js output.bin\n", argv[0]);
        return 1;
    }

    /* Load QuickJS library */
    void *handle = dlopen("/usr/lib/libquickjs.so", RTLD_NOW | RTLD_GLOBAL);
    if (!handle) {
        fprintf(stderr, "dlopen failed: %s\n", dlerror());
        return 1;
    }
    printf("Loaded libquickjs.so\n");

    /* Load functions */
    fn_JS_NewRuntime JS_NewRuntime = (fn_JS_NewRuntime)dlsym(handle, "JS_NewRuntime");
    fn_JS_NewContext JS_NewContext = (fn_JS_NewContext)dlsym(handle, "JS_NewContext");
    fn_JS_SetMemoryLimit JS_SetMemoryLimit = (fn_JS_SetMemoryLimit)dlsym(handle, "JS_SetMemoryLimit");
    fn_JS_SetMaxStackSize JS_SetMaxStackSize = (fn_JS_SetMaxStackSize)dlsym(handle, "JS_SetMaxStackSize");
    fn_JS_Eval JS_Eval = (fn_JS_Eval)dlsym(handle, "JS_Eval");
    fn_JS_WriteObject JS_WriteObject = (fn_JS_WriteObject)dlsym(handle, "JS_WriteObject");
    fn_JS_GetException JS_GetException = (fn_JS_GetException)dlsym(handle, "JS_GetException");
    fn_JS_ToCStringLen2 JS_ToCStringLen2 = (fn_JS_ToCStringLen2)dlsym(handle, "JS_ToCStringLen2");
    fn_JS_FreeCString JS_FreeCString = (fn_JS_FreeCString)dlsym(handle, "JS_FreeCString");
    fn_JS_FreeValue JS_FreeValue = (fn_JS_FreeValue)dlsym(handle, "JS_FreeValue");
    fn_JS_FreeContext JS_FreeContext = (fn_JS_FreeContext)dlsym(handle, "JS_FreeContext");
    fn_JS_FreeRuntime JS_FreeRuntime = (fn_JS_FreeRuntime)dlsym(handle, "JS_FreeRuntime");

    if (!JS_NewRuntime || !JS_NewContext || !JS_Eval || !JS_WriteObject) {
        fprintf(stderr, "Missing required functions\n");
        return 1;
    }
    printf("All functions loaded\n");

    /* Read source file */
    FILE *f = fopen(argv[1], "rb");
    if (!f) {
        fprintf(stderr, "Cannot open %s\n", argv[1]);
        return 1;
    }
    fseek(f, 0, SEEK_END);
    long src_len = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *src = (char*)malloc(src_len + 1);
    if (!src) { fclose(f); return 1; }
    fread(src, 1, src_len, f);
    src[src_len] = 0;
    fclose(f);
    printf("Source: %ld bytes\n", src_len);

    /* Create runtime and context */
    JSRuntime *rt = JS_NewRuntime();
    if (!rt) {
        fprintf(stderr, "JS_NewRuntime failed\n");
        free(src);
        return 1;
    }
    if (JS_SetMemoryLimit) JS_SetMemoryLimit(rt, 256 * 1024 * 1024);
    if (JS_SetMaxStackSize) JS_SetMaxStackSize(rt, 1024 * 1024);

    JSContext *ctx = JS_NewContext(rt);
    if (!ctx) {
        fprintf(stderr, "JS_NewContext failed\n");
        free(src);
        return 1;
    }
    printf("Context created\n");

    /* Compile only (no execution) */
    JSValue val = JS_Eval(ctx, src, src_len, "app.js", JS_EVAL_FLAG_COMPILE_ONLY);
    free(src);

    /* Check for exception */
    int tag = js_get_tag(val);
    printf("Result tag: %d\n", tag);

    if (tag == JS_TAG_EXCEPTION) {
        fprintf(stderr, "Compilation error!\n");
        if (JS_GetException && JS_ToCStringLen2 && JS_FreeCString) {
            JSValue exc = JS_GetException(ctx);
            const char *err = JS_ToCStringLen2(ctx, NULL, exc, 0);
            if (err) {
                fprintf(stderr, "Error: %s\n", err);
                JS_FreeCString(ctx, err);
            }
            if (JS_FreeValue) JS_FreeValue(ctx, exc);
        }
        return 1;
    }

    if (tag == JS_TAG_FUNCTION_BYTECODE) {
        printf("Got FUNCTION_BYTECODE (correct!)\n");
    } else if (tag == JS_TAG_MODULE) {
        printf("Got MODULE (will try anyway)\n");
    } else {
        printf("Unexpected tag: %d\n", tag);
    }

    /* Write bytecode */
    size_t bsize = 0;
    uint8_t *bcode = JS_WriteObject(ctx, &bsize, val, 0);
    if (!bcode) {
        fprintf(stderr, "JS_WriteObject returned NULL\n");
        if (JS_FreeValue) JS_FreeValue(ctx, val);
        return 1;
    }

    printf("Bytecode: %zu bytes\n", bsize);
    if (bsize >= 4) {
        printf("First 4 bytes: %02x %02x %02x %02x\n",
               bcode[0], bcode[1], bcode[2], bcode[3]);
        printf("Tag: %s, Version: 0x%02x\n",
               bcode[0] == 1 ? "FUNCTION" : (bcode[0] == 2 ? "MODULE" : "UNKNOWN"),
               bcode[1]);
    }

    /* Write to file */
    FILE *out = fopen(argv[2], "wb");
    if (!out) {
        fprintf(stderr, "Cannot open %s for writing\n", argv[2]);
        return 1;
    }
    fwrite(bcode, 1, bsize, out);
    fclose(out);
    printf("Saved to %s (%zu bytes)\n", argv[2], bsize);

    /* Cleanup - skip freeing to avoid assertion issues */
    _exit(0);
    return 0;
}
