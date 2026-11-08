/*
 * qjsc_cvi.c — 在设备上编译 JS 源码为设备可加载的字节码（tag=0x01）
 *
 * 使用设备自带 /usr/lib/libquickjs.so + 官方 quickjs.h
 * 交叉编译：zig cc -target arm-linux-gnueabihf.2.23
 *
 * 用法: qjsc_cvi <input.js> <output.bin>
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "quickjs.h"

static char *read_file(const char *path, int *plen)
{
    FILE *f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "cannot open %s\n", path);
        return NULL;
    }
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (n <= 0) {
        fclose(f);
        fprintf(stderr, "empty file\n");
        return NULL;
    }
    char *buf = (char *)malloc((size_t)n + 1);
    if (!buf) {
        fclose(f);
        return NULL;
    }
    if (fread(buf, 1, (size_t)n, f) != (size_t)n) {
        fprintf(stderr, "read error\n");
        free(buf);
        fclose(f);
        return NULL;
    }
    buf[n] = 0;
    fclose(f);
    *plen = (int)n;
    return buf;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s <input.js> <output.bin> [module.name]\n", argv[0]);
        return 2;
    }

    /* module name 必须与设备侧期望的模块文件名一致，
       否则 __loadPage 会报 "could not load module filename 'xxx.js'" */
    const char *modname = (argc >= 4) ? argv[3] : "app.js";

    int len = 0;
    char *src = read_file(argv[1], &len);
    if (!src)
        return 1;
    fprintf(stderr, "source: %d bytes, module: %s\n", len, modname);

    JSRuntime *rt = JS_NewRuntime();
    if (!rt) {
        fprintf(stderr, "JS_NewRuntime failed\n");
        free(src);
        return 1;
    }
    JS_SetMemoryLimit(rt, 256 * 1024 * 1024);
    JSContext *ctx = JS_NewContext(rt);
    if (!ctx) {
        fprintf(stderr, "JS_NewContext failed\n");
        free(src);
        JS_FreeRuntime(rt);
        return 1;
    }

    /* 设备侧模块字节码：用 MODULE 编译，才会把模块名写在 atom[0]，
       与设备 __loadPage 的查找方式一致 */
    JSValue val = JS_Eval(ctx, src, (size_t)len, modname,
                          JS_EVAL_TYPE_MODULE | JS_EVAL_FLAG_COMPILE_ONLY);
    free(src);

    if (JS_IsException(val)) {
        JSValue exc = JS_GetException(ctx);
        const char *msg = JS_ToCString(ctx, exc);
        fprintf(stderr, "COMPILE ERROR: %s\n", msg ? msg : "(null)");
        if (msg)
            JS_FreeCString(ctx, msg);
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }

    size_t bsize = 0;
    uint8_t *bc = JS_WriteObject(ctx, &bsize, val, JS_WRITE_OBJ_BYTECODE);
    if (!bc) {
        fprintf(stderr, "JS_WriteObject failed\n");
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }

    fprintf(stderr, "bytecode: %zu bytes, tag=0x%02x\n", bsize, bc[0]);

    FILE *out = fopen(argv[2], "wb");
    if (!out) {
        fprintf(stderr, "cannot write %s\n", argv[2]);
        js_free(ctx, bc);
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }
    fwrite(bc, 1, bsize, out);
    fclose(out);
    fprintf(stderr, "saved: %s\n", argv[2]);

    js_free(ctx, bc);
    JS_FreeContext(ctx);
    JS_FreeRuntime(rt);
    return 0;
}
