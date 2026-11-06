/*
 * 诊断版 2：定位 JS_Eval / JS_WriteObject 的崩溃点
 * 使用极其保守的结构体定义与逐步打印
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned char u8;
typedef int i32;
typedef long long i64;

typedef union {
    i32 int32;
    double f64;
    void *ptr;
} JSValueU;

typedef struct {
    JSValueU u;
    i64 tag;
} JSValue;

extern void *JS_NewRuntime(void);
extern void JS_FreeRuntime(void *rt);
extern void *JS_NewContext(void *rt);
extern void JS_FreeContext(void *ctx);
extern JSValue JS_Eval(void *ctx, const char *input, unsigned long len,
                       const char *filename, int flags);
extern u8 *JS_WriteObject(void *ctx, unsigned long *psize, JSValue obj, int flags);

int main(int argc, char **argv)
{
    const char *js = "var a = 1; a + 1;";

    void *rt = JS_NewRuntime();
    if (!rt) { fprintf(stderr, "no rt\n"); return 1; }
    void *ctx = JS_NewContext(rt);
    if (!ctx) { fprintf(stderr, "no ctx\n"); return 1; }

    fprintf(stderr, "[A] calling JS_Eval (GLOBAL|COMPILE_ONLY)\n");
    fflush(stderr);
    JSValue v = JS_Eval(ctx, js, (unsigned long)strlen(js), "t.js",
                        0 | (1 << 5));
    fprintf(stderr, "[B] JS_Eval returned: tag=%lld  u.ptr=%p u.int=%d\n",
            (long long)v.tag, v.u.ptr, v.u.int32);
    fflush(stderr);

    fprintf(stderr, "[C] calling JS_WriteObject\n");
    fflush(stderr);
    unsigned long n = 0;
    u8 *bc = JS_WriteObject(ctx, &n, v, 1);
    fprintf(stderr, "[D] write = %p size=%lu\n", (void *)bc, n);
    fflush(stderr);
    if (bc) {
        fprintf(stderr, "[E] first bytes: %02x %02x %02x %02x\n",
                bc[0], bc[1], bc[2], bc[3]);
    }

    JS_FreeContext(ctx);
    JS_FreeRuntime(rt);
    fprintf(stderr, "[F] done\n");
    return 0;
}
