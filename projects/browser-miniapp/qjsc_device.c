/*
 * qjsc_device.c - Compile JS to bytecode using device's libquickjs.so
 *
 * Compile for ARM:
 *   arm-linux-gnueabihf-gcc -o qjsc_device qjsc_device.c -ldl -I/path/to/quickjs.h
 *
 * Or use static linking:
 *   arm-linux-gnueabihf-gcc -o qjsc_device qjsc_device.c /path/to/libquickjs.a -lm
 *
 * Run on device:
 *   LD_LIBRARY_PATH=/usr/lib ./qjsc_device input.js output.bin
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "quickjs.h"

/* Read entire file into buffer */
static char *read_file(const char *filename, int *plen) {
    FILE *f = fopen(filename, "rb");
    if (!f) {
        fprintf(stderr, "Cannot open %s\n", filename);
        return NULL;
    }
    fseek(f, 0, SEEK_END);
    int len = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = malloc(len + 1);
    if (!buf) {
        fclose(f);
        return NULL;
    }
    fread(buf, 1, len, f);
    buf[len] = 0;
    fclose(f);
    *plen = len;
    return buf;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s input.js output.bin\n", argv[0]);
        return 1;
    }

    /* Read source */
    int src_len;
    char *src = read_file(argv[1], &src_len);
    if (!src) return 1;
    printf("Source: %d bytes\n", src_len);

    /* Create runtime and context */
    JSRuntime *rt = JS_NewRuntime();
    if (!rt) {
        fprintf(stderr, "JS_NewRuntime failed\n");
        free(src);
        return 1;
    }
    JS_SetMemoryLimit(rt, 256 * 1024 * 1024);
    JS_SetMaxStackSize(rt, 1024 * 1024);

    JSContext *ctx = JS_NewContext(rt);
    if (!ctx) {
        fprintf(stderr, "JS_NewContext failed\n");
        free(src);
        JS_FreeRuntime(rt);
        return 1;
    }

    /* Compile only (don't execute) */
    int flags = JS_EVAL_FLAG_COMPILE_ONLY;
    JSValue val = JS_Eval(ctx, src, src_len, argv[1], flags);
    free(src);

    if (JS_IsException(val)) {
        const char *err = JS_ToCString(ctx, val);
        fprintf(stderr, "Compilation error: %s\n", err ? err : "(null)");
        JS_FreeCString(ctx, err);
        JS_FreeValue(ctx, val);
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }

    printf("Compiled successfully\n");

    /* Write bytecode */
    size_t bsize;
    uint8_t *bcode = JS_WriteObject(ctx, &bsize, val, 0);
    JS_FreeValue(ctx, val);

    if (!bcode) {
        fprintf(stderr, "JS_WriteObject failed\n");
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }

    printf("Bytecode: %zu bytes\n", bsize);
    printf("First 4 bytes: %02x %02x %02x %02x\n",
           bcode[0], bcode[1], bcode[2], bcode[3]);

    /* Write to file */
    FILE *out = fopen(argv[2], "wb");
    if (!out) {
        fprintf(stderr, "Cannot open %s for writing\n", argv[2]);
        free(bcode);
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }
    fwrite(bcode, 1, bsize, out);
    fclose(out);
    printf("Saved to %s\n", argv[2]);

    free(bcode);
    JS_FreeContext(ctx);
    JS_FreeRuntime(rt);
    return 0;
}
