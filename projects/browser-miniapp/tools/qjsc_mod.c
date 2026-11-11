/*
 * qjsc_cvi.c — 在设备上编译 JS 源码为设备可加载的字节码（tag=0x01）
 *
 * 相对 penbili-port 版本的关键增强：
 *   QuickJS 在 COMPILE_ONLY 阶段也会解析 import 语句，必须提供
 *   JS_SetModuleLoaderFunc，否则报 "could not load module 'xxx.js'"。
 *
 * 交叉编译：
 *   zig cc -target arm-linux-gnueabihf.2.23 -Os \
 *     -I vendor/quickjs-win64/include/quickjs \
 *     -o projects/browser-miniapp/tools/qjsc_mod \
 *     projects/browser-miniapp/tools/qjsc_mod.c \
 *     libs/libquickjs_device.so
 *
 * 用法: qjsc_mod <input.js> <output.bin> [module.name]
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
    if (n <= 0) { fclose(f); return NULL; }
    char *buf = (char *)malloc((size_t)n + 1);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)n, f) != (size_t)n) {
        free(buf); fclose(f); return NULL;
    }
    buf[n] = 0;
    fclose(f);
    *plen = (int)n;
    return buf;
}

/* 模块加载器：把 "./xxx.js" 解析成同目录下的文件并读取源码 */
static JSModuleDef *module_loader(JSContext *ctx, const char *module_name, void *opaque)
{
    char path[1024];
    const char *name = module_name;

    /* 去掉 ./ 前缀，统一在 /tmp 下找 */
    while (name[0] == '.' && name[1] == '/')
        name += 2;

    snprintf(path, sizeof(path), "/tmp/%s", name);

    int len = 0;
    char *buf = read_file(path, &len);
    if (!buf) {
        fprintf(stderr, "loader: cannot read %s\n", path);
        return NULL;
    }

    JSValue func_val = JS_Eval(ctx, buf, (size_t)len, path,
                               JS_EVAL_TYPE_MODULE | JS_EVAL_FLAG_COMPILE_ONLY);
    free(buf);

    if (JS_IsException(func_val)) {
        JSValue exc = JS_GetException(ctx);
        const char *msg = JS_ToCString(ctx, exc);
        fprintf(stderr, "loader: compile error in %s: %s\n", path, msg ? msg : "?");
        if (msg) JS_FreeCString(ctx, msg);
        JS_FreeValue(ctx, exc);
        return NULL;
    }

    JSModuleDef *m = JS_VALUE_GET_PTR(func_val);
    JS_FreeValue(ctx, func_val);
    return m;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s <input.js> <output.bin> [module.name]\n", argv[0]);
        return 2;
    }

    const char *modname = (argc >= 4) ? argv[3] : "app.js";

    int len = 0;
    char *src = read_file(argv[1], &len);
    if (!src) return 1;
    fprintf(stderr, "source: %d bytes, module: %s\n", len, modname);

    JSRuntime *rt = JS_NewRuntime();
    if (!rt) { fprintf(stderr, "JS_NewRuntime failed\n"); free(src); return 1; }
    JS_SetMemoryLimit(rt, 256 * 1024 * 1024);

    /* 关键：注册模块加载器 */
    JS_SetModuleLoaderFunc(rt, NULL, module_loader, NULL);

    JSContext *ctx = JS_NewContext(rt);
    if (!ctx) { fprintf(stderr, "JS_NewContext failed\n"); free(src); JS_FreeRuntime(rt); return 1; }

    JSValue val = JS_Eval(ctx, src, (size_t)len, modname,
                          JS_EVAL_TYPE_MODULE | JS_EVAL_FLAG_COMPILE_ONLY);
    free(src);

    if (JS_IsException(val)) {
        JSValue exc = JS_GetException(ctx);
        const char *msg = JS_ToCString(ctx, exc);
        fprintf(stderr, "COMPILE ERROR: %s\n", msg ? msg : "(null)");
        if (msg) JS_FreeCString(ctx, msg);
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
