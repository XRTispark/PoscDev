import re, json

# 验证 'global' 是否为 QuickJS 预定义原子：
# 若为预定义原子，则 bin 的 atom 表里不会出现它，但运行时可解析。
# 对照：官方 2.15.6 app.js.bin 也没有 'global' 原子（只有日志字符串里含）。
for p in [r"E:\A CODING\LoliCVi\projects\randompic\index.js.bin"]:
    b = open(p, "rb").read()
    print(p, len(b), "first byte", hex(b[0]))
    print("  raw count 'global':", b.count(b"global"))

# 直接看 qjsc 源码里是否有 global 预定义原子线索：查 qjsc 二进制的 atom 表
exe = open(r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe", "rb").read()
for name in [b"globalThis", b"global", b"undefined", b"eval"]:
    print("  exe has %-12s %d" % (name.decode(), exe.count(name)))
