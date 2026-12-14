"""从 v1 字节码里解析 atom 表并做 base64 自定义字母表解码。"""
import base64
import re
import sys

CUSTOM = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/="
STD = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="
_TBL = str.maketrans(CUSTOM, STD)


def b64(s):
    """自定义字母表的 base64 解码。失败返回 None。"""
    if not s:
        return None
    try:
        raw = base64.b64decode(s.translate(_TBL), validate=False)
    except Exception:
        return None
    if not raw:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def read_leb(buf, off):
    """QuickJS 自定义 leb128：最低位是续位标记。"""
    val = 0
    shift = 0
    while True:
        b = buf[off]
        off += 1
        val |= (b >> 1) << shift
        shift += 7
        if not (b & 1):
            break
        if off >= len(buf):
            break
    return val, off


def atoms_of(path, limit=100000):
    """尽量宽松地扫出 atom 表里的所有可打印串。"""
    buf = open(path, "rb").read()
    out = []
    off = 0
    n = len(buf)
    while off < n:
        try:
            ln, nxt = read_leb(buf, off)
        except IndexError:
            break
        if ln == 0 or ln > 4096 or nxt + ln > n:
            off += 1
            continue
        chunk = buf[nxt:nxt + ln]
        if all(32 <= c < 127 for c in chunk):
            out.append(chunk.decode("ascii"))
            off = nxt + ln
            continue
        if ln % 2 == 0:
            try:
                s = chunk.decode("utf-16-le")
            except UnicodeDecodeError:
                off += 1
                continue
            if s and all(c.isprintable() or c in "\r\n\t" for c in s):
                out.append(s)
                off = nxt + ln
                continue
        off += 1
        if len(out) >= limit:
            break
    return out


if __name__ == "__main__":
    path = sys.argv[1]
    want_decode = "--decode" in sys.argv
    seen = set()
    for a in atoms_of(path):
        if a in seen:
            continue
        seen.add(a)
        if want_decode:
            d = b64(a)
            if d:
                print("%-46s => %s" % (a, d))
                continue
        print(a)
