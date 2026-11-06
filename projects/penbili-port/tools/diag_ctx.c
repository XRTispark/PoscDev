/*
 * 诊断版：逐步打印，定位段错误发生在哪一步
 */
#include <stdio.h>
#include <stdlib.h>

extern void *JS_NewRuntime(void);
extern void JS_FreeRuntime(void *rt);
extern void *JS_NewContext(void *rt);
extern void JS_FreeContext(void *ctx);
extern void JS_SetMemoryLimit(void *rt, unsigned long limit);
extern void JS_SetMaxStackSize(void *rt, unsigned long size);

int main(int argc, char **argv)
{
    fprintf(stderr, "[1] before JS_NewRuntime\n");
    fflush(stderr);
    void *rt = JS_NewRuntime();
    fprintf(stderr, "[2] JS_NewRuntime = %p\n", rt);
    fflush(stderr);
    if (!rt) return 1;

    fprintf(stderr, "[3] JS_SetMemoryLimit\n");
    fflush(stderr);
    JS_SetMemoryLimit(rt, 256ul * 1024 * 1024);
    fprintf(stderr, "[4] JS_SetMaxStackSize\n");
    fflush(stderr);
    JS_SetMaxStackSize(rt, 1024ul * 1024);

    fprintf(stderr, "[5] before JS_NewContext\n");
    fflush(stderr);
    void *ctx = JS_NewContext(rt);
    fprintf(stderr, "[6] JS_NewContext = %p\n", ctx);
    fflush(stderr);

    if (ctx) JS_FreeContext(ctx);
    JS_FreeRuntime(rt);
    fprintf(stderr, "[7] done\n");
    return 0;
}
