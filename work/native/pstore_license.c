// 証呔 APP pstore_license 原生模块（ARM32 glibc）
// 提供与 pstore 商店/授权/赞助/内容解密相关的 JS 接口。
// 设备/虚拟机缺少有道 pstore 设备密钥与云端服务时，返回结构化失败原因，保证上层降级可用。
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdarg.h>
#include <dirent.h>
#include <sys/stat.h>
#include <unistd.h>
#include "quickjs.h"

extern void registerCModuleLoader(const char *name,
                                  JSModuleDef *(*loader)(JSContext *ctx, const char *name));

#define MODULE_NAME "pstore_license"

#ifndef PL_DEBUG
#define PL_DEBUG 0
#endif

static void pl_log(const char *fmt, ...) {
#if PL_DEBUG
    FILE *f = fopen("/tmp/pl.log", "a");
    if (!f) return;
    fprintf(f, "[pl] ");
    va_list ap;
    va_start(ap, fmt);
    vfprintf(f, fmt, ap);
    va_end(ap);
    fprintf(f, "\n");
    fclose(f);
#else
    (void)fmt;
#endif
}

static int read_file_text(const char *path, char *buf, size_t bufsz) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    size_t n = fread(buf, 1, bufsz - 1, f);
    fclose(f);
    buf[n] = 0;
    return (int)n;
}

// 从 manifest.json 文本中提取 "version" 字段
static int extract_version(const char *json, char *out, size_t outsz) {
    const char *p = strstr(json, "\"version\"");
    if (!p) return -1;
    p = strchr(p, ':');
    if (!p) return -1;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r') p++;
    if (*p != '"') return -1;
    p++;
    const char *e = strchr(p, '"');
    if (!e) return -1;
    size_t len = (size_t)(e - p);
    if (len >= outsz) len = outsz - 1;
    memcpy(out, p, len);
    out[len] = 0;
    return 0;
}

static int find_manifest_version(const char *appid, char *out, size_t outsz) {
    char path[512];
    char buf[16384];
    const char *roots[] = {
        "/userdisk/miniapp/data/mini_app/pkg",
        "/userdata/miniapp/data/mini_app/pkg",
    };
    for (int i = 0; i < 2; i++) {
        // 直接 <pkg>/<appid>/manifest.json
        snprintf(path, sizeof(path), "%s/%s/manifest.json", roots[i], appid);
        if (read_file_text(path, buf, sizeof(buf)) > 0 && extract_version(buf, out, outsz) == 0)
            return 0;
        // 扫描 <pkg>/<appid> 下一层目录
        snprintf(path, sizeof(path), "%s/%s", roots[i], appid);
        DIR *d = opendir(path);
        if (!d) continue;
        struct dirent *de;
        while ((de = readdir(d))) {
            if (de->d_name[0] == '.') continue;
            char p2[768];
            snprintf(p2, sizeof(p2), "%s/%s/manifest.json", path, de->d_name);
            if (read_file_text(p2, buf, sizeof(buf)) > 0 && extract_version(buf, out, outsz) == 0) {
                closedir(d);
                return 0;
            }
        }
        closedir(d);
    }
    return -1;
}

// 构造结果对象（不含 then）
static JSValue make_obj(JSContext *ctx) {
    return JS_NewObject(ctx);
}

static void set_bool(JSContext *ctx, JSValue obj, const char *k, int v) {
    JS_SetPropertyStr(ctx, obj, k, JS_NewBool(ctx, v));
}
static void set_str(JSContext *ctx, JSValue obj, const char *k, const char *v) {
    JS_SetPropertyStr(ctx, obj, k, JS_NewString(ctx, v ? v : ""));
}
static void set_int(JSContext *ctx, JSValue obj, const char *k, int64_t v) {
    JS_SetPropertyStr(ctx, obj, k, JS_NewInt32(ctx, (int32_t)v));
}

// 把结果对象包成已 resolve 的 Promise，同时把结果字段挂在 Promise 自身上，
// 兼容 await / .then 与同步读取两种调用方式。
static JSValue wrap_result(JSContext *ctx, JSValue result) {
    JSValue funcs[2];
    JSValue promise = JS_NewPromiseCapability(ctx, funcs);
    if (JS_IsException(promise)) {
        pl_log("wrap_result: JS_NewPromiseCapability exception");
        JS_FreeValue(ctx, result);
        return JS_EXCEPTION;
    }
    JSValue args[1] = { result };
    JS_Call(ctx, funcs[0], JS_UNDEFINED, 1, args);
    JS_FreeValue(ctx, funcs[0]);
    JS_FreeValue(ctx, funcs[1]);
    // 把结果字段复制到 promise 上，便于同步访问
    uint32_t copied = 0;
    if (JS_IsObject(result)) {
        JSPropertyEnum *tab = NULL;
        uint32_t len = 0;
        if (JS_GetOwnPropertyNames(ctx, &tab, &len, result,
                                   JS_GPN_STRING_MASK | JS_GPN_ENUM_ONLY) == 0) {
            for (uint32_t i = 0; i < len; i++) {
                const char *key = JS_AtomToCString(ctx, tab[i].atom);
                if (key) {
                    JSValue val = JS_GetProperty(ctx, result, tab[i].atom);
                    JS_SetPropertyStr(ctx, promise, key, val);
                    JS_FreeCString(ctx, key);
                    copied++;
                }
            }
            for (uint32_t i = 0; i < len; i++) JS_FreeAtom(ctx, tab[i].atom);
            js_free(ctx, tab);
        }
    }
    pl_log("wrap_result: copied=%u", copied);
    JS_FreeValue(ctx, result);
    return promise;
}

static JSValue make_fail(JSContext *ctx, const char *reason) {
    JSValue o = make_obj(ctx);
    set_bool(ctx, o, "ok", 0);
    set_str(ctx, o, "reason", reason);
    return wrap_result(ctx, o);
}

static char *get_appid(JSContext *ctx, int argc, JSValueConst *argv) {
    if (argc < 1 || JS_IsUndefined(argv[0]) || JS_IsNull(argv[0])) return NULL;
    const char *s = JS_ToCString(ctx, argv[0]);
    if (!s) return NULL;
    size_t len = strlen(s);
    if (len == 0 || len > 128) { JS_FreeCString(ctx, s); return NULL; }
    for (size_t i = 0; i < len; i++) {
        if (s[i] < '0' || s[i] > '9') { JS_FreeCString(ctx, s); return NULL; }
    }
    char *r = strdup(s);
    JS_FreeCString(ctx, s);
    return r;
}

static JSValue js_check_update(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    pl_log("checkUpdate argc=%d", argc);
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) { pl_log("checkUpdate invalid-appid"); return make_fail(ctx, "invalid-appid"); }
    char local[64] = "0.0.0";
    find_manifest_version(appid, local, sizeof(local));
    pl_log("checkUpdate appid=%s local=%s", appid, local);
    free(appid);
    JSValue o = make_obj(ctx);
    set_bool(ctx, o, "ok", 1);
    set_str(ctx, o, "reason", "up-to-date");
    set_bool(ctx, o, "has_update", 0);
    set_bool(ctx, o, "hasUpdate", 0);
    set_bool(ctx, o, "force_update", 0);
    set_bool(ctx, o, "forceUpdate", 0);
    set_str(ctx, o, "version", local);
    set_str(ctx, o, "local_version", local);
    set_str(ctx, o, "localVersion", local);
    set_str(ctx, o, "notes", "");
    set_str(ctx, o, "description", "");
    set_str(ctx, o, "download_url", "");
    set_str(ctx, o, "checksum", "");
    set_int(ctx, o, "size", 0);
    set_str(ctx, o, "notice", "");
    return wrap_result(ctx, o);
}

static JSValue js_apply_update(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) return make_fail(ctx, "invalid-appid");
    fprintf(stderr, "[pstore_license] applyUpdate appid=%s\n", appid);
    free(appid);
    return make_fail(ctx, "not-entitled");
}

static JSValue js_check_license(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) return make_fail(ctx, "invalid-appid");
    fprintf(stderr, "[pstore_license] checkLicense appid=%s\n", appid);
    free(appid);
    JSValue o = make_obj(ctx);
    set_bool(ctx, o, "ok", 0);
    set_str(ctx, o, "reason", "no-device-key");
    set_bool(ctx, o, "has_record", 0);
    JS_SetPropertyStr(ctx, o, "data", JS_NULL);
    return wrap_result(ctx, o);
}

static JSValue js_decrypt_content(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (argc < 2) return make_fail(ctx, "invalid-appid");
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) return make_fail(ctx, "invalid-appid");
    const char *content = JS_ToCString(ctx, argv[1]);
    if (!content) { free(appid); return make_fail(ctx, "empty-content"); }
    int empty = (content[0] == 0);
    JS_FreeCString(ctx, content);
    free(appid);
    if (empty) return make_fail(ctx, "empty-content");
    return make_fail(ctx, "no-content-key");
}

static JSValue js_clear_cache(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    JSValue o = make_obj(ctx);
    set_bool(ctx, o, "ok", 1);
    return wrap_result(ctx, o);
}

static JSValue js_get_sponsors(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) return make_fail(ctx, "invalid-appid");
    fprintf(stderr, "[pstore_license] getSponsors appid=%s\n", appid);
    free(appid);
    JSValue o = make_obj(ctx);
    set_bool(ctx, o, "ok", 1);
    set_bool(ctx, o, "installed", 0);
    JS_SetPropertyStr(ctx, o, "sponsors", JS_NewArray(ctx));
    return wrap_result(ctx, o);
}

static JSValue js_set_sponsors(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) return make_fail(ctx, "invalid-appid");
    free(appid);
    if (argc < 2 || JS_IsUndefined(argv[1]) || JS_IsNull(argv[1]))
        return make_fail(ctx, "unavailable");
    return make_fail(ctx, "unavailable");
}

static JSValue js_clear_sponsors(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    char *appid = get_appid(ctx, argc, argv);
    if (!appid) return make_fail(ctx, "invalid-appid");
    free(appid);
    JSValue o = make_obj(ctx);
    set_bool(ctx, o, "ok", 1);
    JS_SetPropertyStr(ctx, o, "sponsors", JS_NewArray(ctx));
    return wrap_result(ctx, o);
}

static int pstore_init(JSContext *ctx, JSModuleDef *m) {
    pl_log("module init ctx=%p", (void*)ctx);
    JSValue obj = JS_NewObject(ctx);
    if (JS_IsException(obj)) return -1;
    struct { const char *name; JSCFunction *fn; int arity; } defs[] = {
        {"checkUpdate", js_check_update, 1},
        {"applyUpdate", js_apply_update, 1},
        {"decryptContent", js_decrypt_content, 2},
        {"clearCache", js_clear_cache, 1},
        {"getSponsors", js_get_sponsors, 1},
        {"setSponsors", js_set_sponsors, 2},
        {"clearSponsors", js_clear_sponsors, 1},
        {"checkLicense", js_check_license, 1},
    };
    for (size_t i = 0; i < sizeof(defs) / sizeof(defs[0]); i++) {
        JSValue fn = JS_NewCFunction(ctx, defs[i].fn, defs[i].name, defs[i].arity);
        JS_SetPropertyStr(ctx, obj, defs[i].name, JS_DupValue(ctx, fn));
        JS_SetModuleExport(ctx, m, defs[i].name, fn);
    }
    JS_SetModuleExport(ctx, m, "default", obj);
    return 0;
}

static JSModuleDef *pstore_load(JSContext *ctx, const char *name) {
    if (strcmp(name, MODULE_NAME) != 0) return NULL;
    JSModuleDef *m = JS_NewCModule(ctx, name, pstore_init);
    if (!m) return NULL;
    JS_AddModuleExport(ctx, m, "default");
    JS_AddModuleExport(ctx, m, "checkUpdate");
    JS_AddModuleExport(ctx, m, "applyUpdate");
    JS_AddModuleExport(ctx, m, "decryptContent");
    JS_AddModuleExport(ctx, m, "clearCache");
    JS_AddModuleExport(ctx, m, "getSponsors");
    JS_AddModuleExport(ctx, m, "setSponsors");
    JS_AddModuleExport(ctx, m, "clearSponsors");
    JS_AddModuleExport(ctx, m, "checkLicense");
    return m;
}

void custom_init_jsapis(void) {
    registerCModuleLoader(MODULE_NAME, pstore_load);
}
