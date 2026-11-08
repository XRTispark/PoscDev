/*
 * bcdump_cvi.c v2 — 只读字节码，不执行；枚举 atom 表与可能的导出名
 *
 * 关键点：JS_ReadObject 对 MODULE 返回 is_func 的 module 对象，
 *         直接执行会在桩环境中段错误。这里只做静态解析。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "quickjs.h"

static char *read_file(const char *path, int *plen)
{
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "cannot open %s\n", path); return NULL; }
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = (char *)malloc((size_t)n);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)n, f) != (size_t)n) { free(buf); fclose(f); return NULL; }
    fclose(f);
    *plen = (int)n;
    return buf;
}

/* 手工解析 atom 表：tag(1) atom_count(uleb) atoms[len(uleb)+bytes]... */
static void dump_atoms(const unsigned char *d, int len, int max_show)
{
    if (len < 2) return;
    unsigned char tag = d[0];
    int p = 1, cnt = 0, shift = 0;
    /* atom count (uleb128) */
    do {
        if (p >= len) return;
        unsigned char b = d[p++];
        cnt |= (b & 0x7f) << shift;
        shift += 7;
        if (!(b & 0x80)) break;
    } while (1);

    printf("  tag=0x%02x atoms=%d\n", tag, cnt);
    for (int i = 0; i < cnt && i < max_show; i++) {
        int shift2 = 0, n = 0;
        do {
            if (p >= len) return;
            unsigned char b = d[p++];
            n |= (b & 0x7f) << shift2;
            shift2 += 7;
            if (!(b & 0x80)) break;
        } while (1);
        if (p + n > len) return;
        printf("    atom[%d] (%d) \"", i, n);
        for (int j = 0; j < n && j < 90; j++) {
            unsigned char c = d[p + j];
            if (c >= 32 && c < 127) putchar(c);
            else if (c == 0) putchar('|');
            else printf("\\x%02x", c);
        }
        printf("\"\n");
        p += n;
    }
}

/* 扫描导出名候选：模块导出表在 atom 之后，形式上像
 *   export_count(uleb) then per-entry: atom_idx(uleb), export_name_atom(uleb) */
static void dump_strings(const unsigned char *d, int len)
{
    printf("  --- readable strings (>=3 chars) ---\n");
    int start = -1, cnt = 0;
    for (int i = 0; i < len; i++) {
        unsigned char c = d[i];
        int printable = (c >= 32 && c < 127);
        if (printable) {
            if (start < 0) start = i;
        } else {
            if (start >= 0 && i - start >= 3) {
                printf("    @0x%05x \"", start);
                for (int j = start; j < i && j < start + 70; j++) putchar(d[j]);
                printf("\"\n");
                cnt++;
                if (cnt > 120) { printf("    ...\n"); return; }
            }
            start = -1;
        }
    }
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: %s <file.bin> [strings]\n", argv[0]); return 2; }

    int len = 0;
    char *src = read_file(argv[1], &len);
    if (!src) return 1;

    printf("file: %s (%d bytes)\n", argv[1], len);
    dump_atoms((const unsigned char *)src, len, 30);

    if (argc >= 3 && strcmp(argv[2], "strings") == 0)
        dump_strings((const unsigned char *)src, len);

    free(src);
    return 0;
}
