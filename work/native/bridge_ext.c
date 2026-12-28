// 証呔 APP bridge 扩展模块（ARM32 glibc）
// 替换 loli CVI bridge 的 "bridge" 模块（原 bridge 改名 "lolib"），
// 复用原 Shell/Video/Audio/Files/Fetch/Spell/Dbase，并补充：
//   Camera / Chaty / HttpServer
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <stdint.h>
#include <stdarg.h>
#include <errno.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <dirent.h>
#include <pthread.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/socket.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/select.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <linux/videodev2.h>
#include "quickjs.h"

extern void registerCModuleLoader(const char *name,
                                  JSModuleDef *(*loader)(JSContext *ctx, const char *name));

static JSContext *g_ctx = NULL;
static int g_ctx_inited = 0;

#ifndef BE_DEBUG
#define BE_DEBUG 0
#endif

static void be_log(const char *fmt, ...) {
#if BE_DEBUG
    FILE *f = fopen("/tmp/bridge_ext.log", "a");
    if (!f) return;
    fprintf(f, "[be] ");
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

// 供 JS 侧调试输出（仅 BE_DEBUG 生效）
static JSValue js_be_log_fn(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    (void)this_val;
    if (argc > 0) {
        const char *s = JS_ToCString(ctx, argv[0]);
        if (s) {
            be_log("js: %s", s);
            JS_FreeCString(ctx, s);
        }
    }
    return JS_UNDEFINED;
}

// ===================== 通用工具 =====================

static char *js_str_dup(JSContext *ctx, JSValueConst v, int optional) {
    if (JS_IsUndefined(v) || JS_IsNull(v)) {
        if (optional) return strdup("");
        return NULL;
    }
    size_t len = 0;
    const char *s = JS_ToCStringLen(ctx, &len, v);
    if (!s) return NULL;
    char *r = (char *)malloc(len + 1);
    if (r) {
        memcpy(r, s, len);
        r[len] = 0;
    }
    JS_FreeCString(ctx, s);
    return r;
}

static int js_get_int(JSContext *ctx, JSValueConst obj, const char *key, int def) {
    JSValue v = JS_GetPropertyStr(ctx, obj, key);
    int32_t r = def;
    if (!JS_IsUndefined(v) && !JS_IsNull(v)) JS_ToInt32(ctx, &r, v);
    JS_FreeValue(ctx, v);
    return r;
}

static char *js_get_str(JSContext *ctx, JSValueConst obj, const char *key, const char *def) {
    JSValue v = JS_GetPropertyStr(ctx, obj, key);
    char *r = js_str_dup(ctx, v, 1);
    JS_FreeValue(ctx, v);
    if (!r) r = strdup(def ? def : "");
    return r;
}

static void hex_dump_append(char *dst, size_t cap, size_t *len, const void *src, size_t n) {
    static const char hx[] = "0123456789abcdef";
    const unsigned char *p = (const unsigned char *)src;
    for (size_t i = 0; i < n && *len + 2 < cap; i++) {
        dst[(*len)++] = hx[p[i] >> 4];
        dst[(*len)++] = hx[p[i] & 15];
    }
    dst[*len] = 0;
}

// ===================== HttpServer =====================

typedef struct HttpReq {
    int id;
    int fd;
    char *method;
    char *path;
    char *query;
    char *headers;
    char *body;
    size_t body_len;
    int dispatched;
    time_t created;
    struct HttpReq *next;
} HttpReq;

static struct {
    int running;
    int listen_fd;
    int port;
    char host[64];
    int next_id;
    pthread_t accept_thread;
    volatile int stop;
    pthread_mutex_t mu;
    HttpReq *reqs;
    JSValue event_cb;
    JSValue interval_id;
    int interval_set;
} g_http = {
    .running = 0, .listen_fd = -1, .port = 0, .next_id = 1, .stop = 1,
    .mu = PTHREAD_MUTEX_INITIALIZER, .reqs = NULL, .interval_set = 0
};

static void http_req_free(HttpReq *r) {
    if (!r) return;
    if (r->fd >= 0) close(r->fd);
    free(r->method); free(r->path); free(r->query); free(r->headers); free(r->body);
    free(r);
}

static void http_clear_all_reqs(void) {
    pthread_mutex_lock(&g_http.mu);
    HttpReq *r = g_http.reqs;
    g_http.reqs = NULL;
    pthread_mutex_unlock(&g_http.mu);
    while (r) {
        HttpReq *n = r->next;
        http_req_free(r);
        r = n;
    }
}

static char *url_decode(const char *s, size_t len) {
    char *out = (char *)malloc(len + 1);
    if (!out) return NULL;
    size_t o = 0;
    for (size_t i = 0; i < len; i++) {
        char c = s[i];
        if (c == '+') {
            out[o++] = ' ';
        } else if (c == '%' && i + 2 < len) {
            int hi = -1, lo = -1;
            char a = s[i + 1], b = s[i + 2];
            if (a >= '0' && a <= '9') hi = a - '0';
            else if (a >= 'a' && a <= 'f') hi = a - 'a' + 10;
            else if (a >= 'A' && a <= 'F') hi = a - 'A' + 10;
            if (b >= '0' && b <= '9') lo = b - '0';
            else if (b >= 'a' && b <= 'f') lo = b - 'a' + 10;
            else if (b >= 'A' && b <= 'F') lo = b - 'A' + 10;
            if (hi >= 0 && lo >= 0) {
                out[o++] = (char)((hi << 4) | lo);
                i += 2;
            } else {
                out[o++] = c;
            }
        } else {
            out[o++] = c;
        }
    }
    out[o] = 0;
    return out;
}

static void *http_conn_thread(void *arg) {
    int fd = (int)(intptr_t)arg;
    struct timeval tv = {10, 0};
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
    size_t cap = 8192, len = 0;
    char *buf = (char *)malloc(cap);
    if (!buf) { close(fd); return NULL; }
    char *hdr_end = NULL;
    while (len < 65536) {
        if (len + 4096 + 1 > cap) {
            cap *= 2;
            char *nb = (char *)realloc(buf, cap);
            if (!nb) { free(buf); close(fd); return NULL; }
            buf = nb;
        }
        ssize_t n = recv(fd, buf + len, 4096, 0);
        if (n <= 0) break;
        len += (size_t)n;
        buf[len] = 0;
        hdr_end = strstr(buf, "\r\n\r\n");
        if (hdr_end) break;
    }
    if (!hdr_end) { free(buf); close(fd); return NULL; }
    size_t header_len = (size_t)(hdr_end - buf) + 4;
    // 解析请求行
    char *line_end = strstr(buf, "\r\n");
    if (!line_end) { free(buf); close(fd); return NULL; }
    char *sp1 = memchr(buf, ' ', (size_t)(line_end - buf));
    if (!sp1) { free(buf); close(fd); return NULL; }
    char *sp2 = memchr(sp1 + 1, ' ', (size_t)(line_end - sp1 - 1));
    if (!sp2) { free(buf); close(fd); return NULL; }
    char *method = strndup(buf, (size_t)(sp1 - buf));
    char *target = strndup(sp1 + 1, (size_t)(sp2 - sp1 - 1));
    // 解析 Content-Length
    size_t content_len = 0;
    {
        char *p = line_end + 2;
        while (p < hdr_end) {
            char *e = strstr(p, "\r\n");
            if (!e || e > hdr_end) break;
            if ((size_t)(e - p) > 15 && strncasecmp(p, "Content-Length:", 15) == 0) {
                content_len = (size_t)strtoul(p + 15, NULL, 10);
            }
            p = e + 2;
        }
    }
    if (content_len > 16 * 1024 * 1024) { free(method); free(target); free(buf); close(fd); return NULL; }
    size_t total_needed = header_len + content_len;
    if (total_needed + 1 > cap) {
        char *nb = (char *)realloc(buf, total_needed + 1);
        if (!nb) { free(method); free(target); free(buf); close(fd); return NULL; }
        buf = nb;
        cap = total_needed + 1;
    }
    while (len < total_needed) {
        ssize_t n = recv(fd, buf + len, total_needed - len, 0);
        if (n <= 0) break;
        len += (size_t)n;
    }
    if (len < total_needed) { free(method); free(target); free(buf); close(fd); return NULL; }
    buf[len] = 0;
    // 拆 path / query
    char *qmark = strchr(target, '?');
    char *query = NULL;
    if (qmark) {
        *qmark = 0;
        query = strdup(qmark + 1);
    } else {
        query = strdup("");
    }
    char *headers = strndup(line_end + 2, header_len - 4 - (size_t)((line_end + 2) - buf));
    char *body = (char *)malloc(content_len + 1);
    if (body) {
        memcpy(body, buf + header_len, content_len);
        body[content_len] = 0;
    }
    free(buf);
    if (!body) { free(method); free(target); free(query); free(headers); close(fd); return NULL; }
    HttpReq *r = (HttpReq *)calloc(1, sizeof(HttpReq));
    if (!r) { free(method); free(target); free(query); free(headers); free(body); close(fd); return NULL; }
    r->fd = fd;
    r->method = method;
    r->path = target;
    r->query = query;
    r->headers = headers;
    r->body = body;
    r->body_len = content_len;
    r->created = time(NULL);
    pthread_mutex_lock(&g_http.mu);
    r->id = g_http.next_id++;
    r->next = g_http.reqs;
    g_http.reqs = r;
    pthread_mutex_unlock(&g_http.mu);
    be_log("enqueue id=%d %s %s body=%zu", r->id, r->method, r->path, r->body_len);
    return NULL;
}

static void *http_accept_loop(void *arg) {
    (void)arg;
    while (!g_http.stop) {
        struct sockaddr_in cli;
        socklen_t clen = sizeof(cli);
        int fd = accept(g_http.listen_fd, (struct sockaddr *)&cli, &clen);
        if (fd < 0) {
            if (errno == EINTR) continue;
            if (g_http.stop) break;
            usleep(20000);
            continue;
        }
        pthread_t th;
        if (pthread_create(&th, NULL, http_conn_thread, (void *)(intptr_t)fd) == 0) {
            pthread_detach(th);
        } else {
            close(fd);
        }
    }
    return NULL;
}

static void http_send_response(int fd, int status, const char *ctype, const char *body, size_t body_len) {
    const char *reason = "OK";
    if (status == 400) reason = "Bad Request";
    else if (status == 404) reason = "Not Found";
    else if (status == 405) reason = "Method Not Allowed";
    else if (status == 500) reason = "Internal Server Error";
    else if (status == 504) reason = "Gateway Timeout";
    else if (status == 204) reason = "No Content";
    if (!ctype) ctype = "application/json";
    char head[1024];
    int n = snprintf(head, sizeof(head),
                     "HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %zu\r\n"
                     "Connection: close\r\nAccess-Control-Allow-Origin: *\r\n"
                     "Access-Control-Allow-Headers: *\r\nAccess-Control-Allow-Methods: GET,POST,OPTIONS\r\n\r\n",
                     status, reason, ctype, body_len);
    size_t off = 0;
    while (off < (size_t)n) {
        ssize_t w = send(fd, head + off, (size_t)n - off, MSG_NOSIGNAL);
        if (w <= 0) break;
        off += (size_t)w;
    }
    off = 0;
    while (off < body_len) {
        ssize_t w = send(fd, body + off, body_len - off, MSG_NOSIGNAL);
        if (w <= 0) break;
        off += (size_t)w;
    }
}

static JSValue http_build_event(JSContext *ctx, HttpReq *r) {
    JSValue ev = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, ev, "type", JS_NewString(ctx, "request"));
    JS_SetPropertyStr(ctx, ev, "id", JS_NewInt32(ctx, r->id));
    JS_SetPropertyStr(ctx, ev, "method", JS_NewString(ctx, r->method ? r->method : "GET"));
    JS_SetPropertyStr(ctx, ev, "path", JS_NewString(ctx, r->path ? r->path : "/"));
    JS_SetPropertyStr(ctx, ev, "body", JS_NewStringLen(ctx, r->body ? r->body : "", r->body_len));
    // query 对象
    JSValue q = JS_NewObject(ctx);
    if (r->query && r->query[0]) {
        char *qcopy = strdup(r->query);
        char *save = NULL;
        for (char *tok = strtok_r(qcopy, "&", &save); tok; tok = strtok_r(NULL, "&", &save)) {
            char *eq = strchr(tok, '=');
            char *k, *v;
            if (eq) {
                k = strndup(tok, (size_t)(eq - tok));
                v = url_decode(eq + 1, strlen(eq + 1));
            } else {
                k = strdup(tok);
                v = strdup("");
            }
            char *dk = url_decode(k, strlen(k));
            JS_SetPropertyStr(ctx, q, dk ? dk : k, JS_NewString(ctx, v ? v : ""));
            free(k); free(v); free(dk);
        }
        free(qcopy);
    }
    JS_SetPropertyStr(ctx, ev, "query", q);
    // headers 对象（key 小写）
    JSValue hs = JS_NewObject(ctx);
    if (r->headers) {
        char *hcopy = strdup(r->headers);
        char *save = NULL;
        for (char *line = strtok_r(hcopy, "\n", &save); line; line = strtok_r(NULL, "\n", &save)) {
            size_t l = strlen(line);
            while (l && (line[l - 1] == '\r' || line[l - 1] == ' ')) line[--l] = 0;
            char *colon = strchr(line, ':');
            if (!colon) continue;
            *colon = 0;
            char *k = line;
            for (char *p = k; *p; p++) if (*p >= 'A' && *p <= 'Z') *p = (char)(*p - 'A' + 'a');
            char *v = colon + 1;
            while (*v == ' ' || *v == '\t') v++;
            JS_SetPropertyStr(ctx, hs, k, JS_NewString(ctx, v));
        }
        free(hcopy);
    }
    JS_SetPropertyStr(ctx, ev, "headers", hs);
    return ev;
}

static void http_emit_abort(JSContext *ctx, JSValue cb, int id) {
    JSValue ev = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, ev, "type", JS_NewString(ctx, "abort"));
    JS_SetPropertyStr(ctx, ev, "id", JS_NewInt32(ctx, id));
    // 应用侧回调按事件数组批量处理
    JSValue arr = JS_NewArray(ctx);
    JS_SetPropertyUint32(ctx, arr, 0, ev);
    JSValue r = JS_Call(ctx, cb, JS_UNDEFINED, 1, &arr);
    JS_FreeValue(ctx, arr);
    if (JS_IsException(r)) {
        JSValue exc = JS_GetException(ctx);
        JS_FreeValue(ctx, exc);
    }
    JS_FreeValue(ctx, r);
}

static JSValue js_http_pump(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (!JS_IsFunction(ctx, g_http.event_cb)) return JS_UNDEFINED;
    for (int rounds = 0; rounds < 16; rounds++) {
        HttpReq *r = NULL;
        pthread_mutex_lock(&g_http.mu);
        // 先处理超时
        time_t now = time(NULL);
        HttpReq **pp = &g_http.reqs;
        while (*pp) {
            HttpReq *cur = *pp;
            if (cur->dispatched && now - cur->created > 30) {
                *pp = cur->next;
                int fd = cur->fd;
                int id = cur->id;
                cur->fd = -1;
                pthread_mutex_unlock(&g_http.mu);
                const char *to = "{\"error\":\"timeout\"}";
                http_send_response(fd, 504, "application/json", to, strlen(to));
                close(fd);
                http_req_free(cur);
                http_emit_abort(ctx, g_http.event_cb, id);
                pthread_mutex_lock(&g_http.mu);
                pp = &g_http.reqs;
                now = time(NULL);
                continue;
            }
            pp = &cur->next;
        }
        // 找未派发的请求
        for (HttpReq *cur = g_http.reqs; cur; cur = cur->next) {
            if (!cur->dispatched) { r = cur; break; }
        }
        if (r) r->dispatched = 1;
        pthread_mutex_unlock(&g_http.mu);
        if (!r) break;
        be_log("pump dispatch id=%d %s %s", r->id, r->method, r->path);
        JSValue ev = http_build_event(ctx, r);
        // 应用侧回调按事件数组批量处理
        JSValue arr = JS_NewArray(ctx);
        JS_SetPropertyUint32(ctx, arr, 0, ev);
        JSValue ret = JS_Call(ctx, g_http.event_cb, JS_UNDEFINED, 1, &arr);
        JS_FreeValue(ctx, arr);
        if (JS_IsException(ret)) {
            JSValue exc = JS_GetException(ctx);
            const char *es = JS_ToCString(ctx, exc);
            be_log("pump JS_Call exc: %s", es ? es : "?");
            if (es) JS_FreeCString(ctx, es);
            JS_FreeValue(ctx, exc);
        }
        JS_FreeValue(ctx, ret);
    }
    return JS_UNDEFINED;
}

static JSValue js_http_start(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    int port = 0;
    char *host = strdup("127.0.0.1");
    if (argc >= 1 && JS_IsObject(argv[0])) {
        port = js_get_int(ctx, argv[0], "port", 0);
        char *h = js_get_str(ctx, argv[0], "bind", "127.0.0.1");
        if (h && h[0]) { free(host); host = h; } else free(h);
        char *h2 = js_get_str(ctx, argv[0], "host", "");
        if (h2 && h2[0]) { free(host); host = h2; } else free(h2);
    }
    if (port <= 0 || port > 65535) { free(host); return JS_FALSE; }
    if (g_http.running) {
        // 已运行
        free(host);
        return JS_TRUE;
    }
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) { free(host); return JS_FALSE; }
    int one = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons((uint16_t)port);
    if (inet_pton(AF_INET, host, &addr.sin_addr) != 1) {
        addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    }
    if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        be_log("start bind failed port=%d errno=%d", port, errno);
        close(fd); free(host);
        return JS_FALSE;
    }
    if (listen(fd, 32) < 0) {
        close(fd); free(host);
        return JS_FALSE;
    }
    g_http.listen_fd = fd;
    g_http.port = port;
    snprintf(g_http.host, sizeof(g_http.host), "%s", host);
    g_http.stop = 0;
    g_http.running = 1;
    free(host);
    if (pthread_create(&g_http.accept_thread, NULL, http_accept_loop, NULL) != 0) {
        close(fd);
        g_http.listen_fd = -1;
        g_http.running = 0;
        return JS_FALSE;
    }
    be_log("start port=%d host=%s", port, g_http.host);
    return JS_TRUE;
}

static JSValue js_http_stop(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (g_http.running) {
        g_http.stop = 1;
        if (g_http.listen_fd >= 0) {
            shutdown(g_http.listen_fd, SHUT_RDWR);
            close(g_http.listen_fd);
            g_http.listen_fd = -1;
        }
        pthread_join(g_http.accept_thread, NULL);
        g_http.running = 0;
        http_clear_all_reqs();
    }
    return JS_UNDEFINED;
}

static JSValue js_http_get_state(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    int pending = 0, queued = 0;
    pthread_mutex_lock(&g_http.mu);
    for (HttpReq *r = g_http.reqs; r; r = r->next) {
        pending++;
        if (!r->dispatched) queued++;
    }
    pthread_mutex_unlock(&g_http.mu);
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "running", JS_NewBool(ctx, g_http.running));
    JS_SetPropertyStr(ctx, o, "port", JS_NewInt32(ctx, g_http.port));
    JS_SetPropertyStr(ctx, o, "host", JS_NewString(ctx, g_http.host));
    JS_SetPropertyStr(ctx, o, "pending", JS_NewInt32(ctx, pending));
    JS_SetPropertyStr(ctx, o, "queued", JS_NewInt32(ctx, queued));
    return o;
}

static JSValue js_http_set_event_callback(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (g_ctx != ctx) { g_ctx = ctx; g_http.event_cb = JS_UNDEFINED; g_http.interval_id = JS_UNDEFINED; g_http.interval_set = 0; }
    if (g_http.interval_set) {
        // 清理旧定时器
        JSValue global = JS_GetGlobalObject(ctx);
        JSValue ci = JS_GetPropertyStr(ctx, global, "clearInterval");
        if (JS_IsFunction(ctx, ci) && !JS_IsUndefined(g_http.interval_id)) {
            JSValue r = JS_Call(ctx, ci, global, 1, &g_http.interval_id);
            JS_FreeValue(ctx, r);
        }
        JS_FreeValue(ctx, ci);
        JS_FreeValue(ctx, global);
        g_http.interval_set = 0;
    }
    JS_FreeValue(ctx, g_http.event_cb);
    g_http.event_cb = JS_UNDEFINED;
    if (argc >= 1 && JS_IsFunction(ctx, argv[0])) {
        g_http.event_cb = JS_DupValue(ctx, argv[0]);
        JSValue global = JS_GetGlobalObject(ctx);
        JSValue si = JS_GetPropertyStr(ctx, global, "setInterval");
        be_log("setEventCallback ctx=%p setInterval=%s", (void*)ctx, JS_IsFunction(ctx, si) ? "func" : "missing");
        if (JS_IsFunction(ctx, si)) {
            JSValue fn = JS_NewCFunction(ctx, js_http_pump, "httpPump", 0);
            JSValue ms = JS_NewInt32(ctx, 80);
            JSValue args[2] = { fn, ms };
            JSValue id = JS_Call(ctx, si, global, 2, args);
            JS_FreeValue(ctx, fn);
            JS_FreeValue(ctx, ms);
            if (!JS_IsException(id)) {
                g_http.interval_id = id;
                g_http.interval_set = 1;
                be_log("setInterval ok");
            } else {
                JSValue exc = JS_GetException(ctx);
                const char *es = JS_ToCString(ctx, exc);
                be_log("setInterval exc: %s", es ? es : "?");
                if (es) JS_FreeCString(ctx, es);
                JS_FreeValue(ctx, exc);
                JS_FreeValue(ctx, id);
            }
        }
        JS_FreeValue(ctx, si);
        JS_FreeValue(ctx, global);
    }
    return JS_UNDEFINED;
}

static JSValue js_http_respond(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (argc < 2) return JS_FALSE;
    int32_t id = 0;
    if (JS_ToInt32(ctx, &id, argv[0]) != 0) return JS_FALSE;
    // 实际调用约定（desktop）：respond(id, status, bodyString, contentType)
    // 兼容旧约定：respond(id, bodyString, status, contentType)
    JSValueConst v_body, v_status, v_ctype;
    if (JS_IsNumber(argv[1])) {
        v_status = argv[1];
        v_body = (argc >= 3) ? argv[2] : JS_UNDEFINED;
        v_ctype = (argc >= 4) ? argv[3] : JS_UNDEFINED;
    } else {
        v_body = argv[1];
        v_status = (argc >= 3) ? argv[2] : JS_UNDEFINED;
        v_ctype = (argc >= 4) ? argv[3] : JS_UNDEFINED;
    }
    size_t body_len = 0;
    const char *body = JS_ToCStringLen(ctx, &body_len, v_body);
    int body_from_js = (body != NULL);
    if (!body) body = "";
    int32_t status = 200;
    if (!JS_IsUndefined(v_status) && !JS_IsNull(v_status)) {
        if (JS_ToInt32(ctx, &status, v_status) != 0) status = 200;
    }
    if (status < 100 || status > 999) status = 200;
    char *ctype = NULL;
    if (!JS_IsUndefined(v_ctype) && !JS_IsNull(v_ctype)) {
        size_t l = 0;
        const char *s = JS_ToCStringLen(ctx, &l, v_ctype);
        if (s) { ctype = strndup(s, l); JS_FreeCString(ctx, s); }
    }
    if (!ctype) ctype = strdup("application/json");
    HttpReq *found = NULL;
    pthread_mutex_lock(&g_http.mu);
    HttpReq **pp = &g_http.reqs;
    while (*pp) {
        if ((*pp)->id == id) {
            found = *pp;
            *pp = found->next;
            break;
        }
        pp = &(*pp)->next;
    }
    pthread_mutex_unlock(&g_http.mu);
    int ok = 0;
    be_log("respond id=%d status=%d body_len=%zu ctype=%s found=%d", (int)id, (int)status, body_len, ctype, found ? 1 : 0);
    if (found) {
        if (found->fd >= 0) {
            http_send_response(found->fd, status, ctype, body, body_len);
            close(found->fd);
            found->fd = -1;
            ok = 1;
        }
        http_req_free(found);
    }
    free(ctype);
    if (body_from_js) JS_FreeCString(ctx, body);
    return JS_NewBool(ctx, ok);
}

static JSValue make_httpserver(JSContext *ctx) {
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "start", JS_NewCFunction(ctx, js_http_start, "start", 1));
    JS_SetPropertyStr(ctx, o, "stop", JS_NewCFunction(ctx, js_http_stop, "stop", 0));
    JS_SetPropertyStr(ctx, o, "getState", JS_NewCFunction(ctx, js_http_get_state, "getState", 0));
    JS_SetPropertyStr(ctx, o, "setEventCallback", JS_NewCFunction(ctx, js_http_set_event_callback, "setEventCallback", 1));
    JS_SetPropertyStr(ctx, o, "respond", JS_NewCFunction(ctx, js_http_respond, "respond", 4));
    return o;
}

// ===================== Chaty（离线状态机） =====================

static struct {
    int enabled, connected, connecting, authed;
    char url[512], mac[128], nickname[128], lastProxyError[256];
    int pendingRequests, proxyJobs, proxyJobsDone;
    JSValue event_cb;
    JSValue last_seq;
    int has_seq;
} g_chaty = {0};

static void chaty_reset_ctx(JSContext *ctx) {
    if (g_ctx != ctx) {
        g_ctx = ctx;
        g_chaty.event_cb = JS_UNDEFINED;
        g_chaty.last_seq = JS_UNDEFINED;
        g_chaty.has_seq = 0;
    }
}

static JSValue js_chaty_start(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    chaty_reset_ctx(ctx);
    if (argc >= 1 && JS_IsObject(argv[0])) {
        char *u = js_get_str(ctx, argv[0], "url", "");
        snprintf(g_chaty.url, sizeof(g_chaty.url), "%s", u);
        free(u);
        char *m = js_get_str(ctx, argv[0], "mac", "");
        snprintf(g_chaty.mac, sizeof(g_chaty.mac), "%s", m);
        free(m);
        char *n = js_get_str(ctx, argv[0], "nickname", "");
        snprintf(g_chaty.nickname, sizeof(g_chaty.nickname), "%s", n);
        free(n);
        JSValue ls = JS_GetPropertyStr(ctx, argv[0], "lastSeq");
        if (!JS_IsUndefined(ls) && !JS_IsNull(ls)) {
            JS_FreeValue(ctx, g_chaty.last_seq);
            g_chaty.last_seq = JS_DupValue(ctx, ls);
            g_chaty.has_seq = 1;
        }
        JS_FreeValue(ctx, ls);
    }
    g_chaty.enabled = 1;
    g_chaty.connected = 0;
    g_chaty.connecting = 0;
    g_chaty.authed = 0;
    g_chaty.lastProxyError[0] = 0;
    return JS_TRUE;
}

static JSValue js_chaty_stop(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    g_chaty.enabled = 0;
    g_chaty.connected = 0;
    g_chaty.connecting = 0;
    g_chaty.authed = 0;
    return JS_UNDEFINED;
}

static JSValue js_chaty_get_state(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    chaty_reset_ctx(ctx);
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "enabled", JS_NewBool(ctx, g_chaty.enabled));
    JS_SetPropertyStr(ctx, o, "connected", JS_NewBool(ctx, g_chaty.connected));
    JS_SetPropertyStr(ctx, o, "connecting", JS_NewBool(ctx, g_chaty.connecting));
    JS_SetPropertyStr(ctx, o, "authed", JS_NewBool(ctx, g_chaty.authed));
    JS_SetPropertyStr(ctx, o, "url", JS_NewString(ctx, g_chaty.url));
    JS_SetPropertyStr(ctx, o, "mac", JS_NewString(ctx, g_chaty.mac));
    JS_SetPropertyStr(ctx, o, "nickname", JS_NewString(ctx, g_chaty.nickname));
    JS_SetPropertyStr(ctx, o, "lastProxyError", JS_NewString(ctx, g_chaty.lastProxyError));
    JS_SetPropertyStr(ctx, o, "pendingRequests", JS_NewInt32(ctx, g_chaty.pendingRequests));
    JS_SetPropertyStr(ctx, o, "proxyJobs", JS_NewInt32(ctx, g_chaty.proxyJobs));
    JS_SetPropertyStr(ctx, o, "proxyJobsDone", JS_NewInt32(ctx, g_chaty.proxyJobsDone));
    return o;
}

static JSValue js_chaty_request(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    chaty_reset_ctx(ctx);
    JSValue funcs[2];
    JSValue promise = JS_NewPromiseCapability(ctx, funcs);
    if (JS_IsException(promise)) return promise;
    JSValue err = JS_NewError(ctx);
    JS_SetPropertyStr(ctx, err, "message", JS_NewString(ctx, "socket closed"));
    JSValue args[1] = { err };
    JS_Call(ctx, funcs[1], JS_UNDEFINED, 1, args);
    JS_FreeValue(ctx, err);
    JS_FreeValue(ctx, funcs[0]);
    JS_FreeValue(ctx, funcs[1]);
    return promise;
}

static JSValue js_chaty_send(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_FALSE;
}

static JSValue js_chaty_update_config(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    chaty_reset_ctx(ctx);
    if (argc >= 1 && JS_IsObject(argv[0])) {
        JSValue v;
        v = JS_GetPropertyStr(ctx, argv[0], "url");
        if (JS_IsString(v)) { char *u = js_str_dup(ctx, v, 1); if (u) { snprintf(g_chaty.url, sizeof(g_chaty.url), "%s", u); free(u); } }
        JS_FreeValue(ctx, v);
        v = JS_GetPropertyStr(ctx, argv[0], "mac");
        if (JS_IsString(v)) { char *u = js_str_dup(ctx, v, 1); if (u) { snprintf(g_chaty.mac, sizeof(g_chaty.mac), "%s", u); free(u); } }
        JS_FreeValue(ctx, v);
        v = JS_GetPropertyStr(ctx, argv[0], "nickname");
        if (JS_IsString(v)) { char *u = js_str_dup(ctx, v, 1); if (u) { snprintf(g_chaty.nickname, sizeof(g_chaty.nickname), "%s", u); free(u); } }
        JS_FreeValue(ctx, v);
    }
    return JS_TRUE;
}

static JSValue js_chaty_noop(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_UNDEFINED;
}

static JSValue js_chaty_heartbeat(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_FALSE;
}

static JSValue js_chaty_set_event_cb(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    chaty_reset_ctx(ctx);
    JS_FreeValue(ctx, g_chaty.event_cb);
    g_chaty.event_cb = JS_UNDEFINED;
    if (argc >= 1 && JS_IsFunction(ctx, argv[0])) {
        g_chaty.event_cb = JS_DupValue(ctx, argv[0]);
    }
    return JS_UNDEFINED;
}

static JSValue js_chaty_update_activity(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_UNDEFINED;
}

static JSValue make_chaty(JSContext *ctx) {
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "start", JS_NewCFunction(ctx, js_chaty_start, "start", 1));
    JS_SetPropertyStr(ctx, o, "stop", JS_NewCFunction(ctx, js_chaty_stop, "stop", 0));
    JS_SetPropertyStr(ctx, o, "getState", JS_NewCFunction(ctx, js_chaty_get_state, "getState", 0));
    JS_SetPropertyStr(ctx, o, "request", JS_NewCFunction(ctx, js_chaty_request, "request", 2));
    JS_SetPropertyStr(ctx, o, "send", JS_NewCFunction(ctx, js_chaty_send, "send", 1));
    JS_SetPropertyStr(ctx, o, "updateConfig", JS_NewCFunction(ctx, js_chaty_update_config, "updateConfig", 1));
    JS_SetPropertyStr(ctx, o, "forceReconnect", JS_NewCFunction(ctx, js_chaty_noop, "forceReconnect", 0));
    JS_SetPropertyStr(ctx, o, "sendHeartbeatNow", JS_NewCFunction(ctx, js_chaty_heartbeat, "sendHeartbeatNow", 0));
    JS_SetPropertyStr(ctx, o, "setEventCallback", JS_NewCFunction(ctx, js_chaty_set_event_cb, "setEventCallback", 1));
    JS_SetPropertyStr(ctx, o, "updateActivityStatus", JS_NewCFunction(ctx, js_chaty_update_activity, "updateActivityStatus", 1));
    return o;
}

// ===================== Camera（V4L2 + fb0 预览 + ffmpeg 编码） =====================

typedef struct CamBuf {
    void *start;
    size_t length;
} CamBuf;

typedef struct CamStream {
    int fd;
    int w, h, bpl, fmt;
    CamBuf bufs[4];
    unsigned nbufs;
    int streaming;
} CamStream;

typedef struct CamPrevCfg {
    char dev[64];
    int rot;
    int l, t, w, h;
} CamPrevCfg;

typedef struct CamRecCfg {
    char dev[64];
    char file[512];
    int w, h, fps;
} CamRecCfg;

static struct {
    int preview_on;
    pthread_t prev_thread;
    volatile int prev_stop;
    int rec_on;
    pthread_t rec_thread;
    volatile int rec_stop;
    char rec_file[512];
    char dev[64];
    int fb_fd;
    unsigned char *fb_map;
    size_t fb_size;
    int screen_w, screen_h;
} g_cam = { .fb_fd = -1, .screen_w = 640, .screen_h = 260 };

static int cam_try_open(const char *path, int *out_w, int *out_h, int *out_fmt, int *out_bpl) {
    int fd = open(path, O_RDWR | O_NONBLOCK);
    if (fd < 0) return -1;
    struct v4l2_capability cap;
    memset(&cap, 0, sizeof(cap));
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap) < 0) { close(fd); return -1; }
    if (!(cap.device_caps & V4L2_CAP_VIDEO_CAPTURE)) { close(fd); return -1; }
    struct v4l2_format fmt;
    memset(&fmt, 0, sizeof(fmt));
    fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_G_FMT, &fmt) < 0) { close(fd); return -1; }
    int w = fmt.fmt.pix.width, h = fmt.fmt.pix.height;
    uint32_t pix = fmt.fmt.pix.pixelformat;
    int bpl = fmt.fmt.pix.bytesperline;
    if (out_w && *out_w > 0 && (*out_w != w || *out_h != h)) {
        fmt.fmt.pix.width = (uint32_t)*out_w;
        fmt.fmt.pix.height = (uint32_t)*out_h;
        fmt.fmt.pix.field = V4L2_FIELD_NONE;
        if (ioctl(fd, VIDIOC_S_FMT, &fmt) == 0) {
            w = fmt.fmt.pix.width; h = fmt.fmt.pix.height; pix = fmt.fmt.pix.pixelformat;
            bpl = fmt.fmt.pix.bytesperline;
        }
    }
    if (pix != V4L2_PIX_FMT_YUYV && pix != V4L2_PIX_FMT_UYVY && pix != V4L2_PIX_FMT_NV12 && pix != V4L2_PIX_FMT_MJPEG) {
        memset(&fmt, 0, sizeof(fmt));
        fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
        fmt.fmt.pix.width = (uint32_t)(out_w && *out_w > 0 ? *out_w : 640);
        fmt.fmt.pix.height = (uint32_t)(out_h && *out_h > 0 ? *out_h : 480);
        fmt.fmt.pix.pixelformat = V4L2_PIX_FMT_YUYV;
        fmt.fmt.pix.field = V4L2_FIELD_NONE;
        if (ioctl(fd, VIDIOC_S_FMT, &fmt) == 0) {
            w = fmt.fmt.pix.width; h = fmt.fmt.pix.height; pix = fmt.fmt.pix.pixelformat;
            bpl = fmt.fmt.pix.bytesperline;
        } else {
            close(fd);
            return -1;
        }
    }
    if (out_w) *out_w = w;
    if (out_h) *out_h = h;
    if (out_fmt) *out_fmt = (int)pix;
    if (out_bpl) {
        if (bpl <= 0) bpl = (pix == V4L2_PIX_FMT_NV12) ? w : w * 2;
        *out_bpl = bpl;
    }
    return fd;
}

// 选择实际摄像头设备：/dev/video29 -> 第一个可用，/dev/video30 -> 第二个可用
static int cam_open_mapped(const char *req, int *w, int *h, int *fmt, int *bpl) {
    if (req && req[0] == '/') {
        int fd = cam_try_open(req, w, h, fmt, bpl);
        if (fd >= 0) return fd;
    }
    int idx = 0;
    if (req && strstr(req, "video30")) idx = 1;
    int found = 0;
    for (int i = 0; i <= 9; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/dev/video1%02d", i);
        int fd = cam_try_open(path, w, h, fmt, bpl);
        if (fd < 0) continue;
        if (found == idx) return fd;
        found++;
        close(fd);
    }
    return -1;
}

static void cam_stream_close(CamStream *cs) {
    if (cs && cs->fd >= 0) {
        if (cs->streaming) {
            int type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
            ioctl(cs->fd, VIDIOC_STREAMOFF, &type);
            cs->streaming = 0;
        }
        for (unsigned i = 0; i < 4; i++) {
            if (cs->bufs[i].start) {
                munmap(cs->bufs[i].start, cs->bufs[i].length);
                cs->bufs[i].start = NULL;
            }
        }
        close(cs->fd);
        cs->fd = -1;
    }
}

static int cam_stream_open(CamStream *cs, const char *req, int want_w, int want_h) {
    memset(cs, 0, sizeof(*cs));
    cs->fd = -1;
    int w = want_w, h = want_h, fmt = 0, bpl = 0;
    int fd = cam_open_mapped(req, &w, &h, &fmt, &bpl);
    if (fd < 0) return -1;
    cs->fd = fd;
    cs->w = w;
    cs->h = h;
    cs->fmt = fmt;
    cs->bpl = bpl > 0 ? bpl : ((fmt == V4L2_PIX_FMT_NV12) ? w : w * 2);
    struct v4l2_requestbuffers rb;
    memset(&rb, 0, sizeof(rb));
    rb.count = 4;
    rb.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    rb.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &rb) < 0 || rb.count < 1) { cam_stream_close(cs); return -1; }
    for (unsigned i = 0; i < rb.count && i < 4; i++) {
        struct v4l2_buffer b;
        memset(&b, 0, sizeof(b));
        b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
        b.memory = V4L2_MEMORY_MMAP;
        b.index = i;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) continue;
        cs->bufs[i].length = b.length;
        cs->bufs[i].start = mmap(NULL, b.length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, b.m.offset);
        if (cs->bufs[i].start == MAP_FAILED) { cs->bufs[i].start = NULL; continue; }
        if (ioctl(fd, VIDIOC_QBUF, &b) == 0) cs->nbufs++;
    }
    int type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &type) < 0) { cam_stream_close(cs); return -1; }
    cs->streaming = 1;
    return 0;
}

static int cam_stream_read(CamStream *cs, int timeout_ms, void **data, size_t *len, int *idx) {
    if (!cs || !cs->streaming) return -1;
    fd_set fds;
    FD_ZERO(&fds);
    FD_SET(cs->fd, &fds);
    struct timeval tv;
    tv.tv_sec = timeout_ms / 1000;
    tv.tv_usec = (timeout_ms % 1000) * 1000;
    int r = select(cs->fd + 1, &fds, NULL, NULL, &tv);
    if (r <= 0) return -1;
    struct v4l2_buffer b;
    memset(&b, 0, sizeof(b));
    b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    b.memory = V4L2_MEMORY_MMAP;
    if (ioctl(cs->fd, VIDIOC_DQBUF, &b) < 0) return -1;
    if (b.index < 4 && cs->bufs[b.index].start) {
        *data = cs->bufs[b.index].start;
        *len = b.bytesused;
        *idx = (int)b.index;
        return 0;
    }
    ioctl(cs->fd, VIDIOC_QBUF, &b);
    return -1;
}

static void cam_stream_requeue(CamStream *cs, int idx) {
    if (!cs || !cs->streaming || idx < 0) return;
    struct v4l2_buffer b;
    memset(&b, 0, sizeof(b));
    b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    b.memory = V4L2_MEMORY_MMAP;
    b.index = (unsigned)idx;
    ioctl(cs->fd, VIDIOC_QBUF, &b);
}

static int cam_grab(const char *req, int *w, int *h, int *fmt, char **out, size_t *out_len) {
    CamStream cs;
    if (cam_stream_open(&cs, req, w ? *w : 0, h ? *h : 0) != 0) return -1;
    if (w) *w = cs.w;
    if (h) *h = cs.h;
    if (fmt) *fmt = cs.fmt;
    char *frame = NULL;
    size_t flen = 0;
    for (int tries = 0; tries < 30; tries++) {
        void *data = NULL;
        size_t len = 0;
        int idx = -1;
        if (cam_stream_read(&cs, 500, &data, &len, &idx) == 0) {
            if (len > 0 && data && (tries >= 2 || !frame)) {
                free(frame);
                frame = (char *)malloc(len);
                if (frame) {
                    memcpy(frame, data, len);
                    flen = len;
                }
            }
            cam_stream_requeue(&cs, idx);
            if (frame && tries >= 2) break;
        }
    }
    cam_stream_close(&cs);
    if (!frame) return -1;
    *out = frame;
    *out_len = flen;
    return 0;
}

static const char *pix_fmt_name(int fmt) {
    switch (fmt) {
        case V4L2_PIX_FMT_YUYV: return "yuyv422";
        case V4L2_PIX_FMT_UYVY: return "uyvy422";
        case V4L2_PIX_FMT_NV12: return "nv12";
        case V4L2_PIX_FMT_MJPEG: return "mjpeg";
        default: return "yuyv422";
    }
}

static const char *rot_filter(int rot) {
    switch (rot & 3) {
        case 1: return "transpose=1,setsar=1";
        case 2: return "hflip,vflip,setsar=1";
        case 3: return "transpose=2,setsar=1";
        default: return "setsar=1";
    }
}

static inline unsigned char cam_clamp_u8(int v) {
    return v < 0 ? 0 : (v > 255 ? 255 : (unsigned char)v);
}

// 将摄像头 YUV 帧缩放/裁剪/旋转后转成 BGRA（fb0 像素格式 0xAARRGGBB）
static void yuv_frame_to_bgra(const unsigned char *src, int sw, int sh, int bpl, int fmt,
                              unsigned char *dst, int dw, int dh, int rot) {
    if (!src || !dst || sw <= 0 || sh <= 0 || dw <= 0 || dh <= 0) return;
    int is_nv12 = (fmt == V4L2_PIX_FMT_NV12);
    int is_uyvy = (fmt == V4L2_PIX_FMT_UYVY);
    int ew = (rot & 1) ? sh : sw;
    int eh = (rot & 1) ? sw : sh;
    double sx_scale = (double)dw / (double)ew;
    double sy_scale = (double)dh / (double)eh;
    double scale = sx_scale > sy_scale ? sx_scale : sy_scale;
    if (scale <= 0.0) return;
    double crop_w = dw / scale, crop_h = dh / scale;
    double ox = (ew - crop_w) / 2.0, oy = (eh - crop_h) / 2.0;
    const unsigned char *uvp = src + (size_t)bpl * sh;
    for (int dy = 0; dy < dh; dy++) {
        unsigned char *row = dst + (size_t)dy * dw * 4;
        int ry = (int)(oy + dy / scale);
        if (ry < 0) ry = 0;
        if (ry >= eh) ry = eh - 1;
        for (int dx = 0; dx < dw; dx++) {
            int rx = (int)(ox + dx / scale);
            if (rx < 0) rx = 0;
            if (rx >= ew) rx = ew - 1;
            int sx, sy;
            switch (rot & 3) {
                case 1: sx = ry; sy = sh - 1 - rx; break;
                case 2: sx = sw - 1 - rx; sy = sh - 1 - ry; break;
                case 3: sx = sw - 1 - ry; sy = rx; break;
                default: sx = rx; sy = ry; break;
            }
            if (sx < 0) sx = 0;
            if (sx >= sw) sx = sw - 1;
            if (sy < 0) sy = 0;
            if (sy >= sh) sy = sh - 1;
            int Y, U, V;
            if (is_nv12) {
                Y = src[(size_t)sy * bpl + sx];
                size_t uv = (size_t)(sy >> 1) * bpl + (size_t)(sx & ~1);
                U = uvp[uv];
                V = uvp[uv + 1];
            } else {
                size_t base = (size_t)sy * bpl + (size_t)(sx & ~1) * 2;
                if (is_uyvy) {
                    U = src[base];
                    Y = src[base + ((sx & 1) ? 3 : 1)];
                    V = src[base + 2];
                } else {
                    Y = src[base + ((sx & 1) ? 2 : 0)];
                    U = src[base + 1];
                    V = src[base + 3];
                }
            }
            int c = Y - 16, d = U - 128, e = V - 128;
            int R = (298 * c + 409 * e + 128) >> 8;
            int G = (298 * c - 100 * d - 208 * e + 128) >> 8;
            int B = (298 * c + 516 * d + 128) >> 8;
            row[dx * 4] = cam_clamp_u8(B);
            row[dx * 4 + 1] = cam_clamp_u8(G);
            row[dx * 4 + 2] = cam_clamp_u8(R);
            row[dx * 4 + 3] = 255;
        }
    }
}

static int cam_fb_ensure(void) {
    if (g_cam.fb_map) return 0;
    int fd = open("/dev/fb0", O_RDWR);
    if (fd < 0) return -1;
    size_t size = (size_t)g_cam.screen_w * g_cam.screen_h * 4;
    unsigned char *m = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (m == MAP_FAILED) { close(fd); return -1; }
    g_cam.fb_fd = fd;
    g_cam.fb_map = m;
    g_cam.fb_size = size;
    return 0;
}

static void cam_fb_blit(const unsigned char *src, int l, int t, int w, int h) {
    if (!g_cam.fb_map || !src) return;
    int sw = g_cam.screen_w, sh = g_cam.screen_h;
    int x0 = l < 0 ? 0 : l;
    int x1 = l + w > sw ? sw : l + w;
    if (x1 <= x0) return;
    for (int y = 0; y < h; y++) {
        int fy = t + y;
        if (fy < 0 || fy >= sh) continue;
        memcpy(g_cam.fb_map + ((size_t)fy * sw + x0) * 4,
               src + ((size_t)y * w + (x0 - l)) * 4,
               (size_t)(x1 - x0) * 4);
    }
}

static void cam_fb_clear(int l, int t, int w, int h) {
    if (!g_cam.fb_map) return;
    int sw = g_cam.screen_w, sh = g_cam.screen_h;
    int x0 = l < 0 ? 0 : l;
    int y0 = t < 0 ? 0 : t;
    int x1 = l + w > sw ? sw : l + w;
    int y1 = t + h > sh ? sh : t + h;
    if (x1 <= x0 || y1 <= y0) return;
    for (int y = y0; y < y1; y++)
        memset(g_cam.fb_map + ((size_t)y * sw + x0) * 4, 0, (size_t)(x1 - x0) * 4);
}

static JSValue js_cam_set_crop(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    be_log("cam setCrop");
    return JS_TRUE;
}

static JSValue js_cam_close_preview(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (g_cam.preview_on) {
        g_cam.prev_stop = 1;
        pthread_join(g_cam.prev_thread, NULL);
        g_cam.preview_on = 0;
    }
    return JS_UNDEFINED;
}

static void *cam_preview_loop(void *arg) {
    CamPrevCfg *cfg = (CamPrevCfg *)arg;
    CamStream cs;
    if (cam_stream_open(&cs, cfg->dev, 0, 0) != 0) {
        be_log("cam preview open failed dev=%s", cfg->dev);
        free(cfg);
        return NULL;
    }
    int supported = (cs.fmt == V4L2_PIX_FMT_YUYV || cs.fmt == V4L2_PIX_FMT_UYVY || cs.fmt == V4L2_PIX_FMT_NV12);
    be_log("cam preview start dev=%s src=%dx%d fmt=%d bpl=%d rect=%d,%d %dx%d rot=%d sup=%d",
           cfg->dev, cs.w, cs.h, cs.fmt, cs.bpl, cfg->l, cfg->t, cfg->w, cfg->h, cfg->rot, supported);
    unsigned char *dst = NULL;
    if (supported) {
        dst = (unsigned char *)malloc((size_t)cfg->w * cfg->h * 4);
        cam_fb_ensure();
    }
    while (!g_cam.prev_stop) {
        void *data = NULL;
        size_t len = 0;
        int idx = -1;
        if (cam_stream_read(&cs, 200, &data, &len, &idx) != 0) continue;
        if (supported && dst && g_cam.fb_map && len > 0) {
            yuv_frame_to_bgra((const unsigned char *)data, cs.w, cs.h, cs.bpl, cs.fmt,
                              dst, cfg->w, cfg->h, cfg->rot);
            cam_fb_blit(dst, cfg->l, cfg->t, cfg->w, cfg->h);
        }
        cam_stream_requeue(&cs, idx);
    }
    cam_stream_close(&cs);
    if (dst) free(dst);
    cam_fb_clear(cfg->l, cfg->t, cfg->w, cfg->h);
    be_log("cam preview stop dev=%s", cfg->dev);
    free(cfg);
    return NULL;
}

static JSValue js_cam_open_preview(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (g_cam.preview_on) return JS_TRUE;
    char *dev = strdup("/dev/video29");
    int rot = 0;
    int l = 0, t = 0, w = g_cam.screen_w, h = g_cam.screen_h;
    if (argc >= 1 && JS_IsObject(argv[0])) {
        char *d = js_get_str(ctx, argv[0], "device", "/dev/video29");
        if (d) { free(dev); dev = d; }
        rot = js_get_int(ctx, argv[0], "rotation", 0);
        JSValue rect = JS_GetPropertyStr(ctx, argv[0], "rect");
        if (JS_IsObject(rect)) {
            l = js_get_int(ctx, rect, "left", 0);
            t = js_get_int(ctx, rect, "top", 0);
            w = js_get_int(ctx, rect, "width", g_cam.screen_w);
            h = js_get_int(ctx, rect, "height", g_cam.screen_h);
        }
        JS_FreeValue(ctx, rect);
    }
    if (w <= 0) w = g_cam.screen_w;
    if (h <= 0) h = g_cam.screen_h;
    w &= ~1;
    h &= ~1;
    if (w > g_cam.screen_w) w = g_cam.screen_w;
    if (h > g_cam.screen_h) h = g_cam.screen_h;
    int pw = 0, ph = 0, pfmt = 0, pbpl = 0;
    int fd = cam_open_mapped(dev, &pw, &ph, &pfmt, &pbpl);
    if (fd < 0) {
        // S6P 无 gst/v4l2-ctl 回退链路，返回 true 以避免应用进入必然失败的 shell 回退路径
        be_log("cam openPreview no device dev=%s (return true, blank preview)", dev);
        free(dev);
        return JS_TRUE;
    }
    close(fd);
    be_log("cam openPreview dev=%s src=%dx%d fmt=%d rect=%d,%d %dx%d rot=%d",
           dev, pw, ph, pfmt, l, t, w, h, rot);
    CamPrevCfg *cfg = (CamPrevCfg *)calloc(1, sizeof(CamPrevCfg));
    if (!cfg) { free(dev); return JS_FALSE; }
    snprintf(cfg->dev, sizeof(cfg->dev), "%s", dev);
    cfg->rot = rot;
    cfg->l = l;
    cfg->t = t;
    cfg->w = w;
    cfg->h = h;
    free(dev);
    g_cam.prev_stop = 0;
    if (pthread_create(&g_cam.prev_thread, NULL, cam_preview_loop, cfg) != 0) {
        free(cfg);
        return JS_FALSE;
    }
    g_cam.preview_on = 1;
    return JS_TRUE;
}

static JSValue js_cam_capture(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    char *dev = strdup("/dev/video29");
    char *file = NULL;
    int w = 0, h = 0, rot = 0;
    if (argc >= 1 && JS_IsObject(argv[0])) {
        char *d = js_get_str(ctx, argv[0], "device", "/dev/video29");
        if (d) { free(dev); dev = d; }
        file = js_get_str(ctx, argv[0], "file", "");
        w = js_get_int(ctx, argv[0], "width", 0);
        h = js_get_int(ctx, argv[0], "height", 0);
        rot = js_get_int(ctx, argv[0], "rotation", 0);
    }
    if (!file || !file[0]) { free(dev); free(file); return JS_FALSE; }
    int fmt = 0;
    char *frame = NULL;
    size_t flen = 0;
    if (cam_grab(dev, &w, &h, &fmt, &frame, &flen) != 0 || !frame) {
        be_log("cam capture no frame dev=%s", dev);
        free(dev);
        free(file);
        return JS_FALSE;
    }
    const char *rawpath = "/tmp/.shota_cam_cap.raw";
    FILE *f = fopen(rawpath, "wb");
    if (!f) { free(frame); free(dev); free(file); return JS_FALSE; }
    fwrite(frame, 1, flen, f);
    fclose(f);
    free(frame);
    char cmd[2048];
    const char *rf = rot_filter(rot);
    if (fmt == V4L2_PIX_FMT_MJPEG) {
        snprintf(cmd, sizeof(cmd),
                 "ffmpeg -y -loglevel error -f mjpeg -i %s -frames:v 1 -vf \"%s\" \"%s\" >/dev/null 2>&1",
                 rawpath, rf, file);
    } else {
        const char *pfn = pix_fmt_name(fmt);
        snprintf(cmd, sizeof(cmd),
                 "ffmpeg -y -loglevel error -f rawvideo -pix_fmt %s -s %dx%d -i %s -frames:v 1 -vf \"%s\" \"%s\" >/dev/null 2>&1",
                 pfn, w, h, rawpath, rf, file);
    }
    int rc = system(cmd);
    unlink(rawpath);
    struct stat st;
    int ok = (rc == 0 && stat(file, &st) == 0 && st.st_size > 0);
    be_log("cam capture dev=%s %dx%d fmt=%d rot=%d -> %s rc=%d ok=%d",
           dev, w, h, fmt, rot, file, rc, ok);
    free(dev);
    free(file);
    return JS_NewBool(ctx, ok);
}

static void *cam_record_loop(void *arg) {
    CamRecCfg *cfg = (CamRecCfg *)arg;
    CamStream cs;
    if (cam_stream_open(&cs, cfg->dev, cfg->w, cfg->h) != 0) {
        be_log("cam record open failed dev=%s", cfg->dev);
        free(cfg);
        return NULL;
    }
    int w = cs.w, h = cs.h;
    int fps = cfg->fps > 0 ? cfg->fps : 15;
    char cmd[2048];
    const char *pfn = pix_fmt_name(cs.fmt);
    if (cs.fmt == V4L2_PIX_FMT_MJPEG) {
        snprintf(cmd, sizeof(cmd),
                 "ffmpeg -y -loglevel error -f mjpeg -r %d -i - -c:v copy -r %d \"%s\" >/dev/null 2>&1",
                 fps, fps, cfg->file);
    } else {
        snprintf(cmd, sizeof(cmd),
                 "ffmpeg -y -loglevel error -f rawvideo -pix_fmt %s -s %dx%d -r %d -i - -c:v mjpeg -q:v 4 -r %d \"%s\" >/dev/null 2>&1",
                 pfn, w, h, fps, fps, cfg->file);
    }
    be_log("cam record start dev=%s src=%dx%d fmt=%d fps=%d file=%s", cfg->dev, w, h, cs.fmt, fps, cfg->file);
    FILE *p = popen(cmd, "w");
    if (p) {
        while (!g_cam.rec_stop) {
            void *data = NULL;
            size_t len = 0;
            int idx = -1;
            if (cam_stream_read(&cs, 200, &data, &len, &idx) != 0) continue;
            if (len > 0 && data) {
                fwrite(data, 1, len, p);
                fflush(p);
            }
            cam_stream_requeue(&cs, idx);
        }
        pclose(p);
    }
    cam_stream_close(&cs);
    be_log("cam record stop file=%s", cfg->file);
    free(cfg);
    return NULL;
}

static JSValue js_cam_start_record(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (g_cam.rec_on) return JS_TRUE;
    char *dev = strdup("/dev/video29");
    char *file = NULL;
    int w = 0, h = 0, fps = 15;
    if (argc >= 1 && JS_IsObject(argv[0])) {
        char *d = js_get_str(ctx, argv[0], "device", "/dev/video29");
        if (d) { free(dev); dev = d; }
        file = js_get_str(ctx, argv[0], "file", "");
        w = js_get_int(ctx, argv[0], "width", 0);
        h = js_get_int(ctx, argv[0], "height", 0);
        fps = js_get_int(ctx, argv[0], "fps", 15);
    }
    if (!file || !file[0]) { free(dev); free(file); return JS_FALSE; }
    int cw = w, ch = h, cfmt = 0, cbpl = 0;
    int fd = cam_open_mapped(dev, &cw, &ch, &cfmt, &cbpl);
    if (fd < 0) {
        be_log("cam startRecord no device dev=%s", dev);
        free(dev);
        free(file);
        return JS_FALSE;
    }
    close(fd);
    snprintf(g_cam.dev, sizeof(g_cam.dev), "%s", dev);
    snprintf(g_cam.rec_file, sizeof(g_cam.rec_file), "%s", file);
    CamRecCfg *cfg = (CamRecCfg *)calloc(1, sizeof(CamRecCfg));
    if (!cfg) { free(dev); free(file); return JS_FALSE; }
    snprintf(cfg->dev, sizeof(cfg->dev), "%s", dev);
    snprintf(cfg->file, sizeof(cfg->file), "%s", file);
    cfg->w = cw;
    cfg->h = ch;
    cfg->fps = fps;
    be_log("cam startRecord dev=%s actual=%dx%d fmt=%d fps=%d file=%s", dev, cw, ch, cfmt, fps, file);
    free(dev);
    free(file);
    g_cam.rec_stop = 0;
    if (pthread_create(&g_cam.rec_thread, NULL, cam_record_loop, cfg) != 0) {
        free(cfg);
        return JS_FALSE;
    }
    g_cam.rec_on = 1;
    return JS_TRUE;
}

static JSValue js_cam_stop_record(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    if (!g_cam.rec_on) return JS_FALSE;
    g_cam.rec_stop = 1;
    pthread_join(g_cam.rec_thread, NULL);
    g_cam.rec_on = 0;
    struct stat st;
    int ok = (stat(g_cam.rec_file, &st) == 0 && st.st_size > 0);
    be_log("cam stopRecord file=%s ok=%d", g_cam.rec_file, ok);
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "ok", JS_NewBool(ctx, ok));
    JS_SetPropertyStr(ctx, o, "path", JS_NewString(ctx, g_cam.rec_file));
    return o;
}

static JSValue js_cam_get_state(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "preview", JS_NewBool(ctx, g_cam.preview_on));
    JS_SetPropertyStr(ctx, o, "recording", JS_NewBool(ctx, g_cam.rec_on));
    JS_SetPropertyStr(ctx, o, "device", JS_NewString(ctx, g_cam.dev));
    return o;
}

static JSValue js_cam_release_all(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    js_cam_close_preview(ctx, this_val, 0, NULL);
    if (g_cam.rec_on) js_cam_stop_record(ctx, this_val, 0, NULL);
    return JS_UNDEFINED;
}

static JSValue js_cam_get_screen_size(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "width", JS_NewInt32(ctx, g_cam.screen_w));
    JS_SetPropertyStr(ctx, o, "height", JS_NewInt32(ctx, g_cam.screen_h));
    return o;
}

static JSValue make_camera(JSContext *ctx) {
    JSValue o = JS_NewObject(ctx);
    JS_SetPropertyStr(ctx, o, "setCrop", JS_NewCFunction(ctx, js_cam_set_crop, "setCrop", 1));
    JS_SetPropertyStr(ctx, o, "openPreview", JS_NewCFunction(ctx, js_cam_open_preview, "openPreview", 1));
    JS_SetPropertyStr(ctx, o, "closePreview", JS_NewCFunction(ctx, js_cam_close_preview, "closePreview", 0));
    JS_SetPropertyStr(ctx, o, "capture", JS_NewCFunction(ctx, js_cam_capture, "capture", 1));
    JS_SetPropertyStr(ctx, o, "startRecord", JS_NewCFunction(ctx, js_cam_start_record, "startRecord", 1));
    JS_SetPropertyStr(ctx, o, "stopRecord", JS_NewCFunction(ctx, js_cam_stop_record, "stopRecord", 0));
    JS_SetPropertyStr(ctx, o, "getState", JS_NewCFunction(ctx, js_cam_get_state, "getState", 0));
    JS_SetPropertyStr(ctx, o, "releaseAll", JS_NewCFunction(ctx, js_cam_release_all, "releaseAll", 0));
    JS_SetPropertyStr(ctx, o, "cleanupAll", JS_NewCFunction(ctx, js_cam_release_all, "cleanupAll", 0));
    JS_SetPropertyStr(ctx, o, "ForceReleaseAll", JS_NewCFunction(ctx, js_cam_release_all, "ForceReleaseAll", 0));
    JS_SetPropertyStr(ctx, o, "getScreenSize", JS_NewCFunction(ctx, js_cam_get_screen_size, "getScreenSize", 0));
    return o;
}

// ===================== Spell 补充方法 =====================

static JSValue js_spell_set_state_cb(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_UNDEFINED;
}
static JSValue js_spell_true(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_TRUE;
}
static JSValue js_spell_empty_arr(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_NewArray(ctx);
}
static JSValue js_spell_noop(JSContext *ctx, JSValueConst this_val, int argc, JSValueConst *argv) {
    return JS_UNDEFINED;
}

// 在原有 Spell 对象基础上补充 証呔 需要的缺失方法
static JSValue wrap_spell(JSContext *ctx, JSValueConst orig) {
    JSValue o = JS_NewObject(ctx);
    if (JS_IsObject(orig)) {
        JSPropertyEnum *tab = NULL;
        uint32_t len = 0;
        if (JS_GetOwnPropertyNames(ctx, &tab, &len, orig, JS_GPN_STRING_MASK | JS_GPN_ENUM_ONLY) == 0) {
            for (uint32_t i = 0; i < len; i++) {
                const char *key = JS_AtomToCString(ctx, tab[i].atom);
                if (key) {
                    JSValue v = JS_GetProperty(ctx, orig, tab[i].atom);
                    JS_SetPropertyStr(ctx, o, key, v);
                    JS_FreeCString(ctx, key);
                }
            }
            for (uint32_t i = 0; i < len; i++) JS_FreeAtom(ctx, tab[i].atom);
            js_free(ctx, tab);
        }
    }
    // 仅补充缺失方法，不覆盖原实现
    const char *names[] = {"setStateCallback", "init", "search", "searchT9", "dumpDict", "reload", "debug"};
    JSCFunction *fns[] = {js_spell_set_state_cb, js_spell_true, js_spell_empty_arr,
                          js_spell_empty_arr, js_spell_noop, js_spell_noop, js_spell_noop};
    int arities[] = {1, 0, 1, 1, 1, 1, 0};
    for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); i++) {
        JSValue cur = JS_GetPropertyStr(ctx, o, names[i]);
        int has = JS_IsFunction(ctx, cur);
        JS_FreeValue(ctx, cur);
        if (!has) {
            JS_SetPropertyStr(ctx, o, names[i], JS_NewCFunction(ctx, fns[i], names[i], arities[i]));
        }
    }
    return o;
}

// ===================== bridge 模块注册 =====================

static const char *k_bridge_exports[] = {
    "default", "Shell", "Video", "Audio", "Files", "Fetch", "Spell", "Dbase", "Datas",
    "Camera", "Chaty", "HttpServer"
};

static int bridge_init(JSContext *ctx, JSModuleDef *m) {
    if (!g_ctx_inited || g_ctx != ctx) {
        g_ctx = ctx;
        g_ctx_inited = 1;
        g_http.event_cb = JS_UNDEFINED;
        g_http.interval_id = JS_UNDEFINED;
        g_http.interval_set = 0;
        g_chaty.event_cb = JS_UNDEFINED;
        g_chaty.last_seq = JS_UNDEFINED;
        g_chaty.has_seq = 0;
    }
    JSValue cvi = JS_UNDEFINED;
    JSValue global = JS_GetGlobalObject(ctx);
    JSValue req = JS_GetPropertyStr(ctx, global, "require");
    be_log("bridge_init req=%s", JS_IsFunction(ctx, req) ? "fn" : (JS_IsUndefined(req) ? "undef" : "other"));
    if (JS_IsFunction(ctx, req)) {
        JSValue arg = JS_NewString(ctx, "lolib");
        JSValue ns = JS_Call(ctx, req, global, 1, &arg);
        JS_FreeValue(ctx, arg);
        if (!JS_IsException(ns)) {
            JSValue d = JS_GetPropertyStr(ctx, ns, "default");
            if (JS_IsObject(d)) cvi = d;
            else cvi = JS_DupValue(ctx, ns);
            JS_FreeValue(ctx, ns);
            be_log("bridge_init lolib ok cvi=%s", JS_IsObject(cvi) ? "obj" : "nonobj");
        } else {
            JSValue exc = JS_GetException(ctx);
            const char *es = JS_ToCString(ctx, exc);
            be_log("bridge_init lolib exc: %s", es ? es : "?");
            if (es) JS_FreeCString(ctx, es);
            JS_FreeValue(ctx, exc);
        }
    }
    JS_FreeValue(ctx, req);
    if (!JS_IsObject(cvi)) {
        // 全局 require 不可用时，通过 ES 模块 import 触发框架模块加载器加载 lolib
        static const char *k_import_lolib =
            "import * as m from 'lolib';\n"
            "globalThis.__shotaLolibNS = m;\n";
        JSValue r = JS_Eval(ctx, k_import_lolib, strlen(k_import_lolib), "<import-lolib>", JS_EVAL_TYPE_MODULE);
        if (JS_IsException(r)) {
            JSValue exc = JS_GetException(ctx);
            const char *es = JS_ToCString(ctx, exc);
            be_log("bridge_init import lolib exc: %s", es ? es : "?");
            if (es) JS_FreeCString(ctx, es);
            JS_FreeValue(ctx, exc);
        } else {
            be_log("bridge_init import lolib ok");
        }
        JS_FreeValue(ctx, r);
        JSValue ns = JS_GetPropertyStr(ctx, global, "__shotaLolibNS");
        if (JS_IsObject(ns)) {
            JSValue d = JS_GetPropertyStr(ctx, ns, "default");
            if (JS_IsObject(d)) cvi = d;
            else {
                cvi = JS_DupValue(ctx, ns);
                JS_FreeValue(ctx, d);
            }
        }
        JS_FreeValue(ctx, ns);
    }
    JS_FreeValue(ctx, global);
    if (!JS_IsObject(cvi)) cvi = JS_NewObject(ctx);
    {
        JSValue sh = JS_GetPropertyStr(ctx, cvi, "Shell");
        be_log("bridge_init cvi Shell=%s", JS_IsObject(sh) ? "obj" : (JS_IsUndefined(sh) ? "undef" : "other"));
        JS_FreeValue(ctx, sh);
        JSValue db = JS_GetPropertyStr(ctx, cvi, "Dbase");
        if (!JS_IsUndefined(db)) {
            JS_SetPropertyStr(ctx, cvi, "Datas", JS_DupValue(ctx, db));
        }
        JS_FreeValue(ctx, db);
    }

    // 包装 Dbase/Datas：S6P 缺 Rime 数据时默认启用系统软键盘（nativeSoftKeyboard/useSysKb）。
    // 仅当存储中未显式配置该字段时注入 true，尊重用户在设置中的显式开关。
    // 注意：lolib 的 DatasBridge 是构造器类，应用会 new 出实例再调用 read；
    // 这里统一实例化并同时包装原型与实例方法，且把实例挂到 Datas/Dbase 导出。
    {
        JSValue db = JS_GetPropertyStr(ctx, cvi, "Datas");
        if (JS_IsUndefined(db) || JS_IsNull(db)) {
            JS_FreeValue(ctx, db);
            db = JS_GetPropertyStr(ctx, cvi, "Dbase");
        }
        JSValue g = JS_GetGlobalObject(ctx);
        JS_SetPropertyStr(ctx, g, "__shotaDbRaw", JS_DupValue(ctx, db));
        JS_SetPropertyStr(ctx, g, "__shotaCvi", JS_DupValue(ctx, cvi));
        JS_SetPropertyStr(ctx, g, "__shotaBeLog",
                          JS_NewCFunction(ctx, js_be_log_fn, "__shotaBeLog", 1));
        static const char *k_dbase_wrap =
            "(function(){try{"
            "var raw=globalThis.__shotaDbRaw;"
            "var cvi=globalThis.__shotaCvi;"
            "function dbg(m){try{if(typeof globalThis.__shotaBeLog==='function')globalThis.__shotaBeLog(m);}catch(e){}}"
            "function inject(name,r){"
            "try{"
            "if(name==='shota_adaptation_configs'){if(!r||typeof r!=='object')r={};"
            "if(r.nativeSoftKeyboard===undefined||r.nativeSoftKeyboard===null)r.nativeSoftKeyboard=true;}"
            "else if(name==='tools_keyboard_preferences_v1'){if(!r||typeof r!=='object')r={};"
            "if(r.useSysKb===undefined||r.useSysKb===null)r.useSysKb=true;}"
            "}catch(e){}return r;}"
            "function wrapRead(obj,label){"
            "try{"
            "if(!obj)return label+':none';"
            "var t=typeof obj;"
            "if(t!=='object'&&t!=='function')return label+':'+t;"
            "var proto=(t==='function')?obj.prototype:null;"
            "if(proto&&typeof proto.read==='function'&&!proto.__shotaReadWrapped){"
            "var orig=proto.read;"
            "proto.read=function(name){var res=orig.apply(this,arguments);"
            "try{dbg('proto read '+name+' -> '+JSON.stringify(res));}catch(e){}"
            "return inject(name,res);};"
            "proto.__shotaReadWrapped=1;}"
            "if(typeof obj.read==='function'&&!obj.__shotaReadWrapped){"
            "var orig2=obj.read;"
            "obj.read=function(name){var res=orig2.apply(this,arguments);"
            "try{dbg('inst read '+name+' -> '+JSON.stringify(res));}catch(e){}"
            "return inject(name,res);};"
            "obj.__shotaReadWrapped=1;}"
            "return label+':'+t+',read='+typeof obj.read;"
            "}catch(e){return label+':err:'+e;}}"
            "var cls=raw;var diag=[];var inst=cls;"
            "if(typeof cls==='function'){"
            "diag.push(wrapRead(cls,'ctor'));"
            "try{inst=new cls();diag.push(wrapRead(inst,'inst'));"
            "}catch(e){diag.push('newerr:'+e);inst=cls;}"
            "}else{diag.push(wrapRead(cls,'obj'));}"
            "var fj=null;try{fj=globalThis.$falcon&&globalThis.$falcon.jsapi;}catch(e){}"
            "diag.push('gbr='+typeof globalThis.bridge);"
            "diag.push('fj='+(fj?('keys='+Object.keys(fj).filter(function(k){return /Shell|Files|Fetch|Data|Dbase/i.test(k);}).join('/')+',D='+typeof fj.Dbase+',Ds='+typeof fj.Datas):'none'));"
            "try{if(cvi){cvi.Datas=inst;cvi.Dbase=inst;}}catch(e){diag.push('cvierr:'+e);}"
            "try{if(typeof globalThis.bridge==='undefined'||!globalThis.bridge){globalThis.bridge=cvi;diag.push('setgbr');}"
            "else if(globalThis.bridge!==cvi){try{if(!globalThis.bridge.Datas)globalThis.bridge.Datas=inst;if(!globalThis.bridge.Dbase)globalThis.bridge.Dbase=inst;diag.push('patchgbr');}catch(e){}}}catch(e){diag.push('gbrerr:'+e);}"
            "try{if(fj){"
            "try{if(fj.Datas)diag.push(wrapRead(fj.Datas,'fjDs'));else fj.Datas=inst;}catch(e){}"
            "try{if(fj.Dbase)diag.push(wrapRead(fj.Dbase,'fjD'));else fj.Dbase=inst;}catch(e){}"
            "diag.push('fjw='+typeof fj.Dbase+'/'+typeof fj.Datas);}}catch(e){}"
            "globalThis.__shotaDbInst=inst;"
            "return diag.join('|');"
            "}catch(e){return 'err:'+e;}})()";
        JSValue r = JS_Eval(ctx, k_dbase_wrap, strlen(k_dbase_wrap), "<dbase-wrap>", JS_EVAL_TYPE_GLOBAL);
        if (JS_IsException(r)) {
            JSValue exc = JS_GetException(ctx);
            JS_FreeValue(ctx, exc);
            be_log("dbase wrap exception");
        } else {
            const char *s = JS_ToCString(ctx, r);
            be_log("dbase wrap: %s", s ? s : "?");
            if (s) JS_FreeCString(ctx, s);
        }
        JS_FreeValue(ctx, r);
        JSValue inst = JS_GetPropertyStr(ctx, g, "__shotaDbInst");
        if (JS_IsObject(inst)) {
            JS_SetPropertyStr(ctx, cvi, "Datas", JS_DupValue(ctx, inst));
            JS_SetPropertyStr(ctx, cvi, "Dbase", JS_DupValue(ctx, inst));
        }
        JS_SetPropertyStr(ctx, g, "__shotaDbInst", JS_UNDEFINED);
        JS_SetPropertyStr(ctx, g, "__shotaDbRaw", JS_UNDEFINED);
        JS_SetPropertyStr(ctx, g, "__shotaCvi", JS_UNDEFINED);
        JS_SetPropertyStr(ctx, g, "__shotaBeLog", JS_UNDEFINED);
        JS_FreeValue(ctx, inst);
        JS_FreeValue(ctx, g);
        JS_FreeValue(ctx, db);
    }

    JS_SetPropertyStr(ctx, cvi, "Camera", make_camera(ctx));
    JS_SetPropertyStr(ctx, cvi, "Chaty", make_chaty(ctx));
    JS_SetPropertyStr(ctx, cvi, "HttpServer", make_httpserver(ctx));
    {
        JSValue sp = JS_GetPropertyStr(ctx, cvi, "Spell");
        if (JS_IsObject(sp)) {
            JS_SetPropertyStr(ctx, cvi, "Spell", wrap_spell(ctx, sp));
        }
        JS_FreeValue(ctx, sp);
    }

    // 默认导出
    JS_SetModuleExport(ctx, m, "default", JS_DupValue(ctx, cvi));
    // 命名导出：从 cvi 对象上取对应属性
    for (size_t i = 1; i < sizeof(k_bridge_exports) / sizeof(k_bridge_exports[0]); i++) {
        JSValue v = JS_GetPropertyStr(ctx, cvi, k_bridge_exports[i]);
        if (!JS_IsUndefined(v)) {
            JS_SetModuleExport(ctx, m, k_bridge_exports[i], JS_DupValue(ctx, v));
        } else {
            JS_SetModuleExport(ctx, m, k_bridge_exports[i], JS_UNDEFINED);
        }
        JS_FreeValue(ctx, v);
    }
    JS_FreeValue(ctx, cvi);

    // 补齐 S6P 固件缺失的 $falcon.toast（S6P 的 Falcon 没有 toast，X7 有）
    // 通过 $falcon.jsapi['modal.toast'] 传 JSON 字符串，由固件 modal::onToast 解析并渲染
    {
        static const char *k_toast_shim =
            "(function(){try{"
            "var g=(typeof $falcon!=='undefined'&&$falcon)?$falcon:null;"
            "if(!g)return 'no-falcon';"
            "if(g.__shotaToastVer===4)return 'already';"
            "g.__shotaToastVer=4;"
            "var diag=[];"
            "var mgr=null;"
            "try{var j=g.jsapi;if(j&&typeof j['modal.toast']==='function'){mgr={showToast:function(t){"
            "var payload={content:String(t),duration:2000,delay:0};"
            "var js='';try{js=JSON.stringify(payload);}catch(e){}"
            "j['modal.toast'](js,'');"
            "}};diag.push('modal');}}catch(e){diag.push('modalerr:'+e);}"
            "if(!mgr){mgr={showToast:function(t){try{console.warn('[toast] '+t);}catch(e){}}};diag.push('warn');}"
            "g.__shotaToastMgr=mgr;"
            "g.toast=function(msg){"
            "var text='';"
            "try{if(msg&&typeof msg==='object')text=String(msg.text!=null?msg.text:(msg.msg!=null?msg.msg:(msg.message!=null?msg.message:'')));else text=String(msg==null?'':msg);}catch(e){}"
            "try{g.__shotaToastMgr.showToast(text);}catch(e){try{console.warn('[toast] '+text);}catch(e2){}}"
            "};"
            "return 'patched '+diag.join(',');"
            "}catch(e){return 'err:'+e;}})()";
        JSValue r = JS_Eval(ctx, k_toast_shim, strlen(k_toast_shim), "<toast-shim>", JS_EVAL_TYPE_GLOBAL);
        if (JS_IsException(r)) {
            JSValue exc = JS_GetException(ctx);
            JS_FreeValue(ctx, exc);
            be_log("toast shim exception");
        } else {
            const char *s = JS_ToCString(ctx, r);
            be_log("toast shim: %s", s ? s : "?");
            if (s) JS_FreeCString(ctx, s);
        }
        JS_FreeValue(ctx, r);
    }
    return 0;
}

// ===================== 键盘偏好默认值 =====================
// S6P 离线环境缺少万象拼音 Rime 数据包（34MB），内置键盘不可用；
// 应用支持通过 Dbase 偏好切换到系统软键盘（Global.startTextEdit → 有道输入法）。
// 在库加载时（应用 JS 启动前）预置偏好，使默认走系统键盘；已存在配置则不覆盖。
static void seed_pref_file(const char *path, const char *field, const char *default_json) {
    struct stat st;
    if (stat(path, &st) == 0) {
        FILE *f = fopen(path, "rb");
        if (!f) return;
        char buf[4096];
        size_t n = fread(buf, 1, sizeof(buf) - 1, f);
        fclose(f);
        buf[n] = 0;
        if (strstr(buf, field)) return; // 已有该字段，尊重用户设置
        char *end = strrchr(buf, '}');
        if (!end) return;
        size_t head = (size_t)(end - buf);
        while (head > 0 && (buf[head - 1] == ' ' || buf[head - 1] == '\n' ||
                            buf[head - 1] == '\t' || buf[head - 1] == '\r')) {
            head--;
        }
        int need_comma = (head > 0 && buf[head - 1] != '{' && buf[head - 1] != ',');
        char out[4608];
        snprintf(out, sizeof(out), "%.*s%s\"%s\":true%s", (int)head, buf,
                 need_comma ? "," : "", field, end);
        FILE *w = fopen(path, "wb");
        if (w) {
            fputs(out, w);
            fclose(w);
        }
        return;
    }
    FILE *w = fopen(path, "wb");
    if (w) {
        fputs(default_json, w);
        fclose(w);
    }
}

__attribute__((constructor)) static void bridge_ext_pref_seed(void) {
    mkdir("/userdisk/loli", 0777);
    mkdir("/userdisk/loli/datas", 0777);
    seed_pref_file("/userdisk/loli/datas/tools_keyboard_preferences_v1.db", "useSysKb",
                   "{\"useSysKb\":true,\"darkTheme\":false}");
    seed_pref_file("/userdisk/loli/datas/shota_adaptation_configs.db", "nativeSoftKeyboard",
                   "{\"nativeSoftKeyboard\":true}");
}

static JSModuleDef *bridge_load(JSContext *ctx, const char *name) {
    if (strcmp(name, "bridge") != 0) return NULL;
    JSModuleDef *m = JS_NewCModule(ctx, name, bridge_init);
    if (!m) return NULL;
    for (size_t i = 0; i < sizeof(k_bridge_exports) / sizeof(k_bridge_exports[0]); i++) {
        JS_AddModuleExport(ctx, m, k_bridge_exports[i]);
    }
    return m;
}

void custom_init_jsapis(void) {
    registerCModuleLoader("bridge", bridge_load);
}

// 应用卸载/库卸载时释放 HttpServer 监听端口，避免重新加载后 EADDRINUSE
__attribute__((destructor)) static void bridge_ext_fini(void) {
    g_http.stop = 1;
    if (g_http.listen_fd >= 0) {
        shutdown(g_http.listen_fd, SHUT_RDWR);
        close(g_http.listen_fd);
        g_http.listen_fd = -1;
    }
    g_http.running = 0;
}
