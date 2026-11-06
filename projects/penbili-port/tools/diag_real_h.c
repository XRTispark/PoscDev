/*
 * 诊断版 3：使用仓库里真正的 quickjs.h，排除结构体/签名误差
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "quickjs.h"

int main(int argc, char **argv)
{
    const char *js = "var a = 1; a + 1;";

    fprintf(stderr, "[1] JS_NewRuntime\n");
    fflush(stderr);
    JSRuntime *rt = JS_NewRuntime();
    fprintf(stderr, "[2] rt=%p\n", (void *)rt);
    fflush(stderr);
    if (!rt) return 1;

    fprintf(stderr, "[3] JS_NewContext\n");
    fflush(stderr);
    JSContext *ctx = JS_NewContext(rt);
    fprintf(stderr, "[4] ctx=%p\n", (void *)ctx);
    fflush(stderr);
    if (!ctx) return 1;

    fprintf(stderr, "[5] JS_Eval\n");
    fflush(stderr);
    JSValue v = JS_Eval(ctx, js, strlen(js), "t.js",
                        JS_EVAL_TYPE_GLOBAL | JS_EVAL_FLAG_COMPILE_ONLY);
    fprintf(stderr, "[6] eval done, is_exc=%d\n", JS_IsException(v));
    fflush(stderr);
    if (JS_IsException(v)) {
        JSValue e = JS_GetException(ctx);
        const char *s = JS_ToCString(ctx, e);
        fprintf(stderr, "[6b] exception: %s\n", s ? s : "?");
        if (s) JS_FreeCString(ctx, s);
        JS_FreeContext(ctx);
        JS_FreeRuntime(rt);
        return 1;
    }

    fprintf(stderr, "[7] JS_WriteObject\n");
    fflush(stderr);
    size_t n = 0;
    uint8_t *bc = JS_WriteObject(ctx, &n, v, JS_WRITE_OBJ_BYTECODE);
    fprintf(stderr, "[8] bc=%p size=%zu tag=0x%02x\n",
            (void *)bc, n, bc ? bc[0] : 0);
    fflush(stderr);

    JS_FreeContext(ctx);
    JS_FreeRuntime(rt);
    fprintf(stderr, "[9] done\n");
    return 0;
}
