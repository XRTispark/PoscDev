/*
 * bcinspect_cvi.c — 在设备上读取字节码并打印模块导出表（带 falcon 桩）
 *
 * 与 bcdump 不同：这次真的执行，但 falcon 桩足够完整，不会段错误，
 * 目的是拿到模块命名空间的导出名，判断框架期望 __AppClazz 还是 default。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "quickjs.h"

static char *read_file(const char *path, int *plen)
{
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "cannot open %s\n", path); return NULL; }
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    char *buf = (char *)malloc((size_t)n);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)n, f) != (size_t)n) { free(buf); fclose(f); return NULL; }
    fclose(f); *plen = (int)n; return buf;
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: %s <file.bin>\n", argv[0]); return 2; }
    int len = 0;
    char *src = read_file(argv[1], &len);
    if (!src) return 1;

    printf("file: %s (%d bytes) tag=0x%02x\n", argv[1], len, (unsigned char)src[0]);

    JSRuntime *rt = JS_NewRuntime();
    JS_SetMemoryLimit(rt, 256 * 1024 * 1024);
    JSContext *ctx = JS_NewContext(rt);

    /* 足够健壮的桩：所有未知属性返回一个万能函数 */
    const char *stub =
        "var __any=function(){return __any;};"
        "var $falcon={App:function(){},Page:function(){},"
        "  env:{screenWidth:960,screenHeight:266},"
        "  jsapi:{},_modules:{},_pageMap:{},_serviceMap:{},eventMap:{},util:{},"
        "  $_appInfo:{},navTo:function(){},closeApp:function(){},"
        "  useDefaultBasePageClass:function(){},"
        "  on:function(){return 1},off:function(){},trigger:function(){},"
        "  launchApp:function(){},closePageByName:function(){},"
        "};"
        "var bridge=undefined;var require=undefined;"
        "if(typeof globalThis==='undefined'){var globalThis=this;}";
    JS_Eval(ctx, stub, strlen(stub), "<stub>", JS_EVAL_TYPE_GLOBAL);
    if (JS_IsException(JS_GetException(ctx))) { }

    JSValue obj = JS_ReadObject(ctx, (uint8_t *)src, (size_t)len, JS_READ_OBJ_BYTECODE);
    if (JS_IsException(obj)) {
        JSValue e = JS_GetException(ctx);
        const char *s = JS_ToCString(ctx, e);
        printf("READ ERROR: %s\n", s ? s : "?");
        return 1;
    }
    printf("read ok, is_func=%d\n", JS_IsFunction(ctx, obj));

    JSValue ns = JS_EvalFunction(ctx, obj);
    if (JS_IsException(ns)) {
        JSValue e = JS_GetException(ctx);
        const char *s = JS_ToCString(ctx, e);
        printf("EVAL ERROR: %s\n", s ? s : "?");
        return 1;
    }
    printf("eval ok, is_obj=%d\n", JS_IsObject(ns));

    JSPropertyEnum *tab = NULL;
    uint32_t n = 0;
    if (JS_GetOwnPropertyNames(ctx, &tab, &n, ns,
                               JS_GPN_STRING_MASK | JS_GPN_ENUM_ONLY) < 0) {
        printf("not enumerable\n");
    } else {
        printf("exports(%u):\n", n);
        for (uint32_t i = 0; i < n; i++) {
            const char *k = JS_AtomToCString(ctx, tab[i].atom);
            JSValue v = JS_GetProperty(ctx, ns, tab[i].atom);
            printf("   %-22s %s\n", k ? k : "?",
                   JS_IsFunction(ctx, v) ? "function" :
                   JS_IsObject(v) ? "object" : "other");
            if (k) JS_FreeCString(ctx, k);
            JS_FreeValue(ctx, v);
            JS_FreeAtom(ctx, tab[i].atom);
        }
        js_free(ctx, tab);
    }
    free(src);
    JS_FreeContext(ctx);
    JS_FreeRuntime(rt);
    return 0;
}
