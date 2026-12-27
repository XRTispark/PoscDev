// 証呔 APP account_http 原生模块（ARM32 glibc + libcurl）
// 行为对齐原版 AArch64 libjsapi_account_http.so：
//   begin(url, method, body, auth, idempotencyKey) -> handle | null
//   beginRouter(url, method, body, authorization, cookie, newApiUser, xAuthSession) -> handle | null
//   poll(handle) -> undefined(进行中) | null(失效) | {status, body, headers, error?}
//   cancel(handle)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <stdint.h>
#include <curl/curl.h>
#include "quickjs.h"

extern void registerCModuleLoader(const char *name,
                                  JSModuleDef *(*loader)(JSContext *ctx, const char *name));

#define MODULE_NAME "account_http"
#define MAX_URL_LEN 16384
#define MAX_BODY_POSC (64 * 1024 * 1024)
#define MAX_BODY_ORIGIN (64 * 1024)
#define MAX_RESP_ORIGIN (256 * 1024)
#define MAX_RESP_POSC (64 * 1024 * 1024)
#define MAX_HDR_BUF (256 * 1024)
#define MAX_AUTH_LEN 128
#define MAX_ROUTER_HDR_LEN 8192

#define ORIGIN_STR "https://39.105.231.60"
#define POSC_ORIGIN_STR "https://chat.1232rve.icu"
#define ROUTER_ORIGIN_STR "https://tokenrouter.best"

static JSClassID g_handle_class = 0;

typedef struct AccountHandle {
    CURLM *multi;
    CURL *easy;
    struct curl_slist *headers;
    char *body;          // 响应体
    size_t body_len;
    size_t body_cap;
    char *hdr;           // 原始响应头
    size_t hdr_len;
    size_t hdr_cap;
    int is_router;       // 是否解析 set-cookie
    int added;
} AccountHandle;

static void free_handle(AccountHandle *h) {
    if (!h) return;
    if (h->multi && h->easy && h->added) {
        curl_multi_remove_handle(h->multi, h->easy);
    }
    if (h->easy) curl_easy_cleanup(h->easy);
    if (h->multi) curl_multi_cleanup(h->multi);
    if (h->headers) curl_slist_free_all(h->headers);
    free(h->body);
    free(h->hdr);
    free(h);
}

static void handle_finalizer(JSRuntime *rt, JSValue val) {
    AccountHandle *h = JS_GetOpaque(val, g_handle_class);
    if (h) {
        JS_SetOpaque(val, NULL);
        free_handle(h);
    }
}

static const JSClassDef g_handle_class_def = {
    "AccountRequest",
    .finalizer = handle_finalizer,
};

static int ensure_class(JSContext *ctx) {
    JSRuntime *rt = JS_GetRuntime(ctx);
    if (g_handle_class == 0) {
        JS_NewClassID(&g_handle_class);
    }
    if (!JS_IsRegisteredClass(rt, g_handle_class)) {
        if (JS_NewClass(rt, g_handle_class, &g_handle_class_def) < 0)
            return -1;
    }
    return 0;
}

static size_t write_cb(char *ptr, size_t size, size_t nmemb, void *userdata) {
    AccountHandle *h = (AccountHandle *)userdata;
    size_t total = size * nmemb;
    if (total == 0) return 0;
    if (h->body_len + total > h->body_cap) return 0; // -> CURLE_WRITE_ERROR -> TOO_LARGE
    if (h->body_len + total + 1 > h->body_cap + 1) return 0;
    char *nb = (char *)realloc(h->body, h->body_len + total + 1);
    if (!nb) return 0;
    h->body = nb;
    memcpy(h->body + h->body_len, ptr, total);
    h->body_len += total;
    h->body[h->body_len] = 0;
    return total;
}

static size_t header_cb(char *ptr, size_t size, size_t nmemb, void *userdata) {
    AccountHandle *h = (AccountHandle *)userdata;
    size_t total = size * nmemb;
    if (total == 0) return 0;
    if (h->hdr_len + total > MAX_HDR_BUF) return 0; // -> TOO_LARGE
    char *nb = (char *)realloc(h->hdr, h->hdr_len + total + 1);
    if (!nb) return 0;
    h->hdr = nb;
    memcpy(h->hdr + h->hdr_len, ptr, total);
    h->hdr_len += total;
    h->hdr[h->hdr_len] = 0;
    return total;
}

static int is_valid_method(const char *m) {
    return !strcmp(m, "GET") || !strcmp(m, "POST") || !strcmp(m, "PUT") ||
           !strcmp(m, "PATCH") || !strcmp(m, "DELETE");
}

static int has_crlf(const char *s) {
    for (; *s; s++) {
        if (*s == '\r' || *s == '\n') return 1;
    }
    return 0;
}

static int is_printable_ascii(const char *s, size_t len) {
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)s[i];
        if (c < 0x20 || c > 0x7e) return 0;
    }
    return 1;
}

static int cookie_name_allowed(const char *s, size_t len) {
    // 仅允许 session / new_api_has_session / new_api_refresh 三种 cookie
    static const char *names[] = {"session=", "new_api_has_session=", "new_api_refresh="};
    for (int i = 0; i < 3; i++) {
        size_t n = strlen(names[i]);
        if (len >= n && strncmp(s, names[i], n) == 0) {
            // 值必须非空且为可见 ASCII（不含控制字符/分号）
            for (size_t k = n; k < len; k++) {
                unsigned char c = (unsigned char)s[k];
                if (c < 0x21 || c > 0x7e) return 0;
            }
            return len > n;
        }
    }
    return 0;
}

static JSValue make_error(JSContext *ctx, const char *err) {
    JSValue obj = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, obj, "status", JS_NewInt32(ctx, 0));
    JS_SetPropertyStr(ctx, obj, "body", JS_NewStringLen(ctx, "", 0));
    JS_SetPropertyStr(ctx, obj, "headers", JS_NewObject(ctx));
    JS_SetPropertyStr(ctx, obj, "error", JS_NewString(ctx, err));
    return obj;
}

static JSValue make_success(JSContext *ctx, AccountHandle *h, long status) {
    JSValue obj = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, obj, "status", JS_NewInt32(ctx, (int32_t)status));
    JS_SetPropertyStr(ctx, obj, "body",
                      JS_NewStringLen(ctx, h->body ? h->body : "", h->body ? h->body_len : 0));
    JSValue hdrs = JS_NewObject(ctx);
    if (h->is_router && h->hdr && h->hdr_len) {
        // 解析 set-cookie，仅保留三种会话 cookie，按换行拼接
        char *out = (char *)malloc(h->hdr_len + 2);
        size_t out_len = 0;
        if (out) {
            char *p = h->hdr;
            while (p < h->hdr + h->hdr_len) {
                char *nl = (char *)memchr(p, '\n', (size_t)(h->hdr + h->hdr_len - p));
                char *line = p;
                size_t line_len = nl ? (size_t)(nl - p) : (size_t)(h->hdr + h->hdr_len - p);
                p = nl ? nl + 1 : h->hdr + h->hdr_len;
                if (line_len && line[line_len - 1] == '\r') line_len--;
                if (line_len >= 12 && strncasecmp(line, "set-cookie:", 11) == 0) {
                    char *v = line + 11;
                    size_t vlen = line_len - 11;
                    while (vlen && (*v == ' ' || *v == '\t')) { v++; vlen--; }
                    char *semi = (char *)memchr(v, ';', vlen);
                    size_t clen = semi ? (size_t)(semi - v) : vlen;
                    while (clen && (v[clen - 1] == ' ' || v[clen - 1] == '\t')) clen--;
                    if (cookie_name_allowed(v, clen)) {
                        if (out_len) out[out_len++] = '\n';
                        memcpy(out + out_len, v, clen);
                        out_len += clen;
                    }
                }
            }
            if (out_len) {
                JS_SetPropertyStr(ctx, hdrs, "set-cookie",
                                  JS_NewStringLen(ctx, out, out_len));
            }
            free(out);
        }
    }
    JS_SetPropertyStr(ctx, obj, "headers", hdrs);
    return obj;
}

static JSValue build_result(JSContext *ctx, AccountHandle *h, CURLcode code) {
    if (code == CURLE_OK) {
        long status = 0;
        if (curl_easy_getinfo(h->easy, CURLINFO_RESPONSE_CODE, &status) != CURLE_OK) {
            return make_error(ctx, "NETWORK");
        }
        if (status >= 300 && status < 400) {
            return make_error(ctx, "REDIRECT");
        }
        return make_success(ctx, h, status);
    }
    if (code == CURLE_WRITE_ERROR) return make_error(ctx, "TOO_LARGE");
    if (code == CURLE_OPERATION_TIMEDOUT) return make_error(ctx, "TIMEOUT");
    if (code == CURLE_SSL_CONNECT_ERROR || code == CURLE_PEER_FAILED_VERIFICATION ||
        code == 77 /* CURLE_SSL_CACERT_BADFILE */) {
        return make_error(ctx, "TLS");
    }
    return make_error(ctx, "NETWORK");
}

// 把 JS 参数转为 C 字符串；返回 malloc 的副本（调用者 free），失败返回 NULL
static char *dup_arg(JSContext *ctx, JSValueConst *argv, int argc, int i, int optional) {
    if (i >= argc || JS_IsUndefined(argv[i]) || JS_IsNull(argv[i])) {
        if (optional) return strdup("");
        return NULL;
    }
    size_t len = 0;
    const char *s = JS_ToCStringLen(ctx, &len, argv[i]);
    if (!s) return NULL;
    char *r = (char *)malloc(len + 1);
    if (r) {
        memcpy(r, s, len);
        r[len] = 0;
    }
    JS_FreeCString(ctx, s);
    return r;
}

static JSValue begin_common(JSContext *ctx, int argc, JSValueConst *argv, int is_router) {
    JSValue ret = JS_NULL;
    char *url = NULL, *method = NULL, *body = NULL, *auth = NULL;
    char *arg4 = NULL, *arg5 = NULL, *arg6 = NULL;
    struct curl_slist *slist = NULL;
    AccountHandle *h = NULL;
    int need = is_router ? 7 : 5;
    if (argc < need) return JS_NULL;

    url = dup_arg(ctx, argv, argc, 0, 0);
    method = dup_arg(ctx, argv, argc, 1, 0);
    body = dup_arg(ctx, argv, argc, 2, 1);
    auth = dup_arg(ctx, argv, argc, 3, 1);
    arg4 = dup_arg(ctx, argv, argc, 4, 1);
    if (is_router) {
        arg5 = dup_arg(ctx, argv, argc, 5, 1);
        arg6 = dup_arg(ctx, argv, argc, 6, 1);
    }
    if (!url || !method || !body || !auth || !arg4 ||
        (is_router && (!arg5 || !arg6))) {
        goto fail;
    }
    size_t url_len = strlen(url);
    size_t body_len = strlen(body);
    if (url_len == 0 || url_len > MAX_URL_LEN) goto fail;
    if (has_crlf(url) || strstr(url, "/../") != NULL) goto fail;
    if (!is_valid_method(method)) goto fail;

    int is_posc = 0;
    size_t resp_cap = MAX_RESP_ORIGIN;
    size_t hdr_cap = MAX_HDR_BUF;

    if (!is_router) {
        if (strncmp(url, POSC_ORIGIN_STR, strlen(POSC_ORIGIN_STR)) == 0) {
            is_posc = 1;
            if (arg4[0] != 0) goto fail; // posc 不支持幂等键
            if (strcmp(method, "GET") != 0 && strcmp(method, "POST") != 0) goto fail;
            if (body_len > MAX_BODY_POSC) goto fail;
            resp_cap = MAX_RESP_POSC;
        } else if (strncmp(url, ORIGIN_STR "/v1/", strlen(ORIGIN_STR "/v1/")) == 0 ||
                   strcmp(url, ORIGIN_STR "/healthz") == 0) {
            if (body_len > MAX_BODY_ORIGIN) goto fail;
            resp_cap = MAX_RESP_ORIGIN;
        } else {
            goto fail;
        }
        if (auth[0]) {
            if (strlen(auth) > MAX_AUTH_LEN || has_crlf(auth)) goto fail;
        }
        if (!is_posc && arg4[0]) {
            if (strlen(arg4) > MAX_AUTH_LEN || has_crlf(arg4)) goto fail;
        }
    } else {
        if (strncmp(url, ROUTER_ORIGIN_STR, strlen(ROUTER_ORIGIN_STR)) != 0) goto fail;
        if (url[strlen(ROUTER_ORIGIN_STR)] != '/') goto fail;
        if (body_len > MAX_BODY_ORIGIN) goto fail;
        // 校验头部参数：非空时长度 <= 8192 且为可打印 ASCII
        const char *hv[4] = {auth, arg4, arg5, arg6};
        for (int i = 0; i < 4; i++) {
            size_t l = strlen(hv[i]);
            if (l == 0) continue;
            if (l > MAX_ROUTER_HDR_LEN || !is_printable_ascii(hv[i], l)) goto fail;
        }
        if (auth[0] && strncmp(auth, "Bearer ", 7) != 0) goto fail;
        if (arg4[0]) {
            // /v1/ 路径禁止携带 cookie
            if (strncmp(url, ROUTER_ORIGIN_STR "/v1/", strlen(ROUTER_ORIGIN_STR "/v1/")) == 0) goto fail;
        }
    }

    // 构造请求头
    slist = curl_slist_append(slist, "Accept: application/json");
    slist = curl_slist_append(slist, "Content-Type: application/json");
    slist = curl_slist_append(slist, "Expect:");
    char hbuf[1024];
    if (!is_router) {
        if (auth[0]) {
            snprintf(hbuf, sizeof(hbuf), "%s: %s",
                     is_posc ? "X-Chat-Token" : "Authorization", auth);
            slist = curl_slist_append(slist, hbuf);
        }
        if (!is_posc && arg4[0]) {
            snprintf(hbuf, sizeof(hbuf), "Idempotency-Key: %s", arg4);
            slist = curl_slist_append(slist, hbuf);
        }
    } else {
        if (auth[0]) {
            snprintf(hbuf, sizeof(hbuf), "Authorization: %s", auth);
            slist = curl_slist_append(slist, hbuf);
        }
        if (arg4[0]) {
            snprintf(hbuf, sizeof(hbuf), "Cookie: %s", arg4);
            slist = curl_slist_append(slist, hbuf);
        }
        if (arg5[0]) {
            snprintf(hbuf, sizeof(hbuf), "New-Api-User: %s", arg5);
            slist = curl_slist_append(slist, hbuf);
        }
        if (arg6[0]) {
            snprintf(hbuf, sizeof(hbuf), "X-Auth-Session: %s", arg6);
            slist = curl_slist_append(slist, hbuf);
        }
        slist = curl_slist_append(slist, "Origin: " ROUTER_ORIGIN_STR);
        slist = curl_slist_append(slist, "Referer: " ROUTER_ORIGIN_STR "/");
    }

    h = (AccountHandle *)calloc(1, sizeof(AccountHandle));
    if (!h) goto fail;
    h->is_router = is_router;
    h->headers = slist;
    slist = NULL;
    h->body_cap = resp_cap;
    h->hdr_cap = hdr_cap;
    h->multi = curl_multi_init();
    h->easy = curl_easy_init();
    if (!h->multi || !h->easy) goto fail;

    curl_easy_setopt(h->easy, CURLOPT_URL, url);
    curl_easy_setopt(h->easy, CURLOPT_PROTOCOLS, 2L);          // HTTPS only
    curl_easy_setopt(h->easy, CURLOPT_SSLVERSION, 6L);         // TLSv1.2
    curl_easy_setopt(h->easy, CURLOPT_FOLLOWLOCATION, 0L);
    curl_easy_setopt(h->easy, CURLOPT_SSL_VERIFYPEER, 1L);
    curl_easy_setopt(h->easy, CURLOPT_SSL_VERIFYHOST, 2L);
    curl_easy_setopt(h->easy, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(h->easy, CURLOPT_TIMEOUT, 20L);
    curl_easy_setopt(h->easy, CURLOPT_CONNECTTIMEOUT, 12L);
    curl_easy_setopt(h->easy, CURLOPT_HTTPHEADER, h->headers);
    curl_easy_setopt(h->easy, CURLOPT_WRITEFUNCTION, write_cb);
    curl_easy_setopt(h->easy, CURLOPT_WRITEDATA, h);
    if (is_router) {
        curl_easy_setopt(h->easy, CURLOPT_HEADERFUNCTION, header_cb);
        curl_easy_setopt(h->easy, CURLOPT_HEADERDATA, h);
    }
    if (body_len > 0) {
        curl_easy_setopt(h->easy, CURLOPT_POSTFIELDSIZE, (long)body_len);
        curl_easy_setopt(h->easy, CURLOPT_COPYPOSTFIELDS, body);
    }
    curl_easy_setopt(h->easy, CURLOPT_CUSTOMREQUEST, method);
    if (curl_multi_add_handle(h->multi, h->easy) != CURLM_OK) goto fail;
    h->added = 1;

    if (ensure_class(ctx) < 0) goto fail;
    JSValue obj = JS_NewObjectClass(ctx, (int)g_handle_class);
    if (JS_IsException(obj)) goto fail;
    JS_SetOpaque(obj, h);
    ret = obj;
    h = NULL; // 所有权转移
    goto cleanup;

fail:
    free_handle(h);
cleanup:
    if (slist) curl_slist_free_all(slist);
    free(url); free(method); free(body); free(auth); free(arg4); free(arg5); free(arg6);
    return ret;
}

static JSValue js_begin(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return begin_common(ctx, argc, argv, 0);
}

static JSValue js_begin_router(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return begin_common(ctx, argc, argv, 1);
}

static JSValue js_poll(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (argc != 1) return JS_NULL;
    AccountHandle *h = JS_GetOpaque(argv[0], g_handle_class);
    if (!h) return JS_NULL;
    int running = 0;
    if (curl_multi_perform(h->multi, &running) != CURLM_OK) {
        JS_SetOpaque(argv[0], NULL);
        free_handle(h);
        return JS_NULL;
    }
    if (running != 0) return JS_UNDEFINED;
    int queued = 0;
    CURLMsg *msg = curl_multi_info_read(h->multi, &queued);
    if (!msg || msg->msg != CURLMSG_DONE) {
        return JS_NULL;
    }
    JSValue result = build_result(ctx, h, msg->data.result);
    JS_SetOpaque(argv[0], NULL);
    free_handle(h);
    return result;
}

static JSValue js_cancel(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (argc != 1) return JS_UNDEFINED;
    AccountHandle *h = JS_GetOpaque(argv[0], g_handle_class);
    if (h) {
        JS_SetOpaque(argv[0], NULL);
        free_handle(h);
    }
    return JS_UNDEFINED;
}

static int account_http_init(JSContext *ctx, JSModuleDef *m) {
    JSValue obj = JS_NewObject(ctx);
    if (JS_IsException(obj)) return -1;
    JS_SetPropertyStr(ctx, obj, "origin", JS_NewString(ctx, ORIGIN_STR));
    JS_SetPropertyStr(ctx, obj, "poscOrigin", JS_NewString(ctx, POSC_ORIGIN_STR));
    JS_SetPropertyStr(ctx, obj, "routerOrigin", JS_NewString(ctx, ROUTER_ORIGIN_STR));
    JS_SetPropertyStr(ctx, obj, "TIMEOUT", JS_NewString(ctx, "TIMEOUT"));
    JS_SetPropertyStr(ctx, obj, "TLS", JS_NewString(ctx, "TLS"));
    JS_SetPropertyStr(ctx, obj, "NETWORK", JS_NewString(ctx, "NETWORK"));
    JS_SetPropertyStr(ctx, obj, "TOO_LARGE", JS_NewString(ctx, "TOO_LARGE"));
    JS_SetPropertyStr(ctx, obj, "REDIRECT", JS_NewString(ctx, "REDIRECT"));
    JS_SetPropertyStr(ctx, obj, "begin",
                      JS_NewCFunction(ctx, js_begin, "begin", 5));
    JS_SetPropertyStr(ctx, obj, "poll",
                      JS_NewCFunction(ctx, js_poll, "poll", 1));
    JS_SetPropertyStr(ctx, obj, "beginRouter",
                      JS_NewCFunction(ctx, js_begin_router, "beginRouter", 7));
    JS_SetPropertyStr(ctx, obj, "cancel",
                      JS_NewCFunction(ctx, js_cancel, "cancel", 1));
    if (JS_SetModuleExport(ctx, m, "default", obj) < 0) return -1;
    if (JS_SetModuleExport(ctx, m, "AccountHTTP", JS_DupValue(ctx, obj)) < 0) return -1;
    if (JS_SetModuleExport(ctx, m, "AccountRequest", JS_DupValue(ctx, obj)) < 0) return -1;
    return 0;
}

static JSModuleDef *account_http_load(JSContext *ctx, const char *name) {
    if (strcmp(name, MODULE_NAME) != 0) return NULL;
    JSModuleDef *m = JS_NewCModule(ctx, name, account_http_init);
    if (!m) return NULL;
    JS_AddModuleExport(ctx, m, "default");
    JS_AddModuleExport(ctx, m, "AccountHTTP");
    JS_AddModuleExport(ctx, m, "AccountRequest");
    return m;
}

void custom_init_jsapis(void) {
    registerCModuleLoader(MODULE_NAME, account_http_load);
}
