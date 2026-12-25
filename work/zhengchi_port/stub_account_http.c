/* 証呔APP 3.4.0 — ARM32 占位 libjsapi_account_http.so
 *
 * 目的：让 `import ... from 'account_http'` 在 S6（ARMv7 / glibc 2.23）上能加载成功，
 * 避免 desktop / tools_settings 等页面因模块加载失败而黑屏。
 * 所有请求统一返回 NETWORK 错误，由 JS 侧走「网络不可用」降级。
 *
 * 导出：default / AccountRequest（可调用、可 new，返回句柄对象）
 *       AccountHTTP（常量对象）
 *       begin / poll / cancel（模块级空实现）
 *       NETWORK / TLS / REDIRECT / TIMEOUT / TOO_LARGE / GET / POST / PUT / PATCH / DELETE
 */
#include <string.h>
#include "quickjs/quickjs.h"
#include "jsmodules/JSCModuleExtension.h"

static JSValue make_result(JSContext *ctx)
{
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "ok", JS_FALSE);
    JS_SetPropertyStr(ctx, o, "done", JS_TRUE);
    JS_SetPropertyStr(ctx, o, "finished", JS_TRUE);
    JS_SetPropertyStr(ctx, o, "error", JS_NewString(ctx, "NETWORK"));
    JS_SetPropertyStr(ctx, o, "status", JS_NewInt32(ctx, 0));
    JS_SetPropertyStr(ctx, o, "statusCode", JS_NewInt32(ctx, 0));
    JS_SetPropertyStr(ctx, o, "headers", JS_NewObject(ctx));
    JS_SetPropertyStr(ctx, o, "body", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "data", JS_NewString(ctx, ""));
    return o;
}

static JSValue js_noop(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv)
{
    return make_result(ctx);
}

/* AccountRequest(options) / new AccountRequest(options) -> 句柄对象 */
static JSValue js_account_request(JSContext *ctx, JSValueConst this_val,
                                  int argc, JSValueConst *argv)
{
    JSValue o = make_result(ctx);
    JS_SetPropertyStr(ctx, o, "begin", JS_NewCFunction(ctx, js_noop, "begin", 0));
    JS_SetPropertyStr(ctx, o, "poll", JS_NewCFunction(ctx, js_noop, "poll", 0));
    JS_SetPropertyStr(ctx, o, "cancel", JS_NewCFunction(ctx, js_noop, "cancel", 0));
    JS_SetPropertyStr(ctx, o, "destroy", JS_NewCFunction(ctx, js_noop, "destroy", 0));
    JS_SetPropertyStr(ctx, o, "abort", JS_NewCFunction(ctx, js_noop, "abort", 0));
    return o;
}

static int account_http_init(JSContext *ctx, JSModuleDef *m)
{
    JSValue fn = JS_NewCFunction2(ctx, js_account_request, "AccountRequest", 1,
                                  JS_CFUNC_constructor_or_func, 0);
    JS_SetModuleExport(ctx, m, "default", JS_DupValue(ctx, fn));
    JS_SetModuleExport(ctx, m, "AccountRequest", fn);

    JSValue http = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, http, "NETWORK", JS_NewString(ctx, "NETWORK"));
    JS_SetPropertyStr(ctx, http, "TLS", JS_NewString(ctx, "TLS"));
    JS_SetPropertyStr(ctx, http, "REDIRECT", JS_NewString(ctx, "REDIRECT"));
    JS_SetPropertyStr(ctx, http, "TIMEOUT", JS_NewString(ctx, "TIMEOUT"));
    JS_SetPropertyStr(ctx, http, "TOO_LARGE", JS_NewString(ctx, "TOO_LARGE"));
    JS_SetPropertyStr(ctx, http, "GET", JS_NewString(ctx, "GET"));
    JS_SetPropertyStr(ctx, http, "POST", JS_NewString(ctx, "POST"));
    JS_SetPropertyStr(ctx, http, "PUT", JS_NewString(ctx, "PUT"));
    JS_SetPropertyStr(ctx, http, "PATCH", JS_NewString(ctx, "PATCH"));
    JS_SetPropertyStr(ctx, http, "DELETE", JS_NewString(ctx, "DELETE"));
    JS_SetModuleExport(ctx, m, "AccountHTTP", http);

    JS_SetModuleExport(ctx, m, "begin", JS_NewCFunction(ctx, js_noop, "begin", 0));
    JS_SetModuleExport(ctx, m, "poll", JS_NewCFunction(ctx, js_noop, "poll", 0));
    JS_SetModuleExport(ctx, m, "cancel", JS_NewCFunction(ctx, js_noop, "cancel", 0));
    JS_SetModuleExport(ctx, m, "NETWORK", JS_NewString(ctx, "NETWORK"));
    JS_SetModuleExport(ctx, m, "TLS", JS_NewString(ctx, "TLS"));
    JS_SetModuleExport(ctx, m, "REDIRECT", JS_NewString(ctx, "REDIRECT"));
    JS_SetModuleExport(ctx, m, "TIMEOUT", JS_NewString(ctx, "TIMEOUT"));
    JS_SetModuleExport(ctx, m, "TOO_LARGE", JS_NewString(ctx, "TOO_LARGE"));
    return 0;
}

static JSModuleDef *account_http_load(JSContext *ctx, const char *module_name)
{
    JSModuleDef *m = JS_NewCModule(ctx, module_name, account_http_init);
    if (!m)
        return NULL;
    JS_AddModuleExport(ctx, m, "default");
    JS_AddModuleExport(ctx, m, "AccountRequest");
    JS_AddModuleExport(ctx, m, "AccountHTTP");
    JS_AddModuleExport(ctx, m, "begin");
    JS_AddModuleExport(ctx, m, "poll");
    JS_AddModuleExport(ctx, m, "cancel");
    JS_AddModuleExport(ctx, m, "NETWORK");
    JS_AddModuleExport(ctx, m, "TLS");
    JS_AddModuleExport(ctx, m, "REDIRECT");
    JS_AddModuleExport(ctx, m, "TIMEOUT");
    JS_AddModuleExport(ctx, m, "TOO_LARGE");
    return m;
}

void custom_init_jsapis(void)
{
    registerCModuleLoader("account_http", account_http_load);
}
