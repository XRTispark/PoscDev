/* 証呔APP 3.4.0 — ARM32 占位 libjsapi_pstore_license.so
 *
 * 背景：pstore-glibc-S 里的 ARM32 真实现是旧版同步 API（checkUpdate 直接返回对象），
 * 而 証呔 的 JS（desktop.js execPstoreUpdateCheck）按新版 API 调用 `.then(...)`，
 * 导致 "TypeError: not a function"。这里用纯 C 占位库返回 Promise，让页面走
 * 「检查失败 / 无更新」降级；不联网、不执行升级。
 *
 * 导出：checkUpdate / applyUpdate / decryptContent / clearCache /
 *       getSponsors / setSponsors / clearSponsors / checkLicense / default
 */
#include "quickjs/quickjs.h"
#include "jsmodules/JSCModuleExtension.h"

static JSValue resolved(JSContext *ctx, JSValue value)
{
    JSValue funcs[2];
    JSValue p = JS_NewPromiseCapability(ctx, funcs);
    if (JS_IsException(p)) {
        JS_FreeValue(ctx, value);
        return p;
    }
    JSValue r = JS_Call(ctx, funcs[0], JS_UNDEFINED, 1, &value);
    JS_FreeValue(ctx, r);
    JS_FreeValue(ctx, funcs[0]);
    JS_FreeValue(ctx, funcs[1]);
    JS_FreeValue(ctx, value);
    return p;
}

static JSValue obj_no_update(JSContext *ctx)
{
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "ok", JS_TRUE);
    JS_SetPropertyStr(ctx, o, "reason", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "hasUpdate", JS_FALSE);
    JS_SetPropertyStr(ctx, o, "has_update", JS_FALSE);
    JS_SetPropertyStr(ctx, o, "version", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "forceUpdate", JS_FALSE);
    JS_SetPropertyStr(ctx, o, "force_update", JS_FALSE);
    JS_SetPropertyStr(ctx, o, "min_required_version", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "description", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "checksum", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "size", JS_NewInt32(ctx, 0));
    JS_SetPropertyStr(ctx, o, "download_url", JS_NewString(ctx, ""));
    JS_SetPropertyStr(ctx, o, "local_version", JS_NewString(ctx, "3.4.0"));
    return o;
}

static JSValue obj_fail(JSContext *ctx, const char *reason)
{
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "ok", JS_FALSE);
    JS_SetPropertyStr(ctx, o, "reason", JS_NewString(ctx, reason));
    JS_SetPropertyStr(ctx, o, "hasUpdate", JS_FALSE);
    return o;
}

static JSValue js_check_update(JSContext *ctx, JSValueConst this_val,
                               int argc, JSValueConst *argv)
{
    return resolved(ctx, obj_no_update(ctx));
}

static JSValue js_apply_update(JSContext *ctx, JSValueConst this_val,
                               int argc, JSValueConst *argv)
{
    return resolved(ctx, obj_fail(ctx, "unavailable"));
}

static JSValue js_check_license(JSContext *ctx, JSValueConst this_val,
                                int argc, JSValueConst *argv)
{
    return resolved(ctx, obj_fail(ctx, "unavailable"));
}

static JSValue js_decrypt_content(JSContext *ctx, JSValueConst this_val,
                                  int argc, JSValueConst *argv)
{
    return JS_NULL;
}

static JSValue js_clear_cache(JSContext *ctx, JSValueConst this_val,
                              int argc, JSValueConst *argv)
{
    return JS_TRUE;
}

static JSValue js_get_sponsors(JSContext *ctx, JSValueConst this_val,
                               int argc, JSValueConst *argv)
{
    return JS_NewArray(ctx);
}

static JSValue js_set_sponsors(JSContext *ctx, JSValueConst this_val,
                               int argc, JSValueConst *argv)
{
    return resolved(ctx, obj_fail(ctx, "unavailable"));
}

static JSValue js_clear_sponsors(JSContext *ctx, JSValueConst this_val,
                                 int argc, JSValueConst *argv)
{
    return resolved(ctx, JS_NewObject(ctx));
}

static int pstore_license_init(JSContext *ctx, JSModuleDef *m)
{
    JSValue f;
#define EXPORT_FN(name, fn)                                        \
    f = JS_NewCFunction2(ctx, fn, name, 1, JS_CFUNC_generic, 0);   \
    JS_SetModuleExport(ctx, m, name, f)

    EXPORT_FN("checkUpdate", js_check_update);
    EXPORT_FN("applyUpdate", js_apply_update);
    EXPORT_FN("decryptContent", js_decrypt_content);
    EXPORT_FN("clearCache", js_clear_cache);
    EXPORT_FN("getSponsors", js_get_sponsors);
    EXPORT_FN("setSponsors", js_set_sponsors);
    EXPORT_FN("clearSponsors", js_clear_sponsors);
    EXPORT_FN("checkLicense", js_check_license);
#undef EXPORT_FN

    JSValue def = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, def, "checkUpdate",
                      JS_NewCFunction2(ctx, js_check_update, "checkUpdate", 1, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "applyUpdate",
                      JS_NewCFunction2(ctx, js_apply_update, "applyUpdate", 1, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "decryptContent",
                      JS_NewCFunction2(ctx, js_decrypt_content, "decryptContent", 1, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "clearCache",
                      JS_NewCFunction2(ctx, js_clear_cache, "clearCache", 0, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "getSponsors",
                      JS_NewCFunction2(ctx, js_get_sponsors, "getSponsors", 0, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "setSponsors",
                      JS_NewCFunction2(ctx, js_set_sponsors, "setSponsors", 1, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "clearSponsors",
                      JS_NewCFunction2(ctx, js_clear_sponsors, "clearSponsors", 0, JS_CFUNC_generic, 0));
    JS_SetPropertyStr(ctx, def, "checkLicense",
                      JS_NewCFunction2(ctx, js_check_license, "checkLicense", 1, JS_CFUNC_generic, 0));
    JS_SetModuleExport(ctx, m, "default", def);
    return 0;
}

static JSModuleDef *pstore_license_load(JSContext *ctx, const char *module_name)
{
    JSModuleDef *m = JS_NewCModule(ctx, module_name, pstore_license_init);
    if (!m)
        return NULL;
    JS_AddModuleExport(ctx, m, "checkUpdate");
    JS_AddModuleExport(ctx, m, "applyUpdate");
    JS_AddModuleExport(ctx, m, "decryptContent");
    JS_AddModuleExport(ctx, m, "clearCache");
    JS_AddModuleExport(ctx, m, "getSponsors");
    JS_AddModuleExport(ctx, m, "setSponsors");
    JS_AddModuleExport(ctx, m, "clearSponsors");
    JS_AddModuleExport(ctx, m, "checkLicense");
    JS_AddModuleExport(ctx, m, "default");
    return m;
}

void custom_init_jsapis(void)
{
    registerCModuleLoader("pstore_license", pstore_license_load);
}
