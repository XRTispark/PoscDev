# -*- coding: utf-8 -*-
import io
p = r"docs\reports\pstore_1.1.40_analysis.html"
s = io.open(p, encoding="utf-8").read()
orig = s

def rep(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, (label, n)
    s = s.replace(old, new)
    print("OK", label)

rep('<div class="num purple">9056</div>', '<div class="num purple">16,215</div>', "stat 9056")

rep('声明原子合计 <strong>9,056</strong> 个。解析的难点在「窄 / 宽两种存储互斥且无显式标志」：同一个 <code>len</code> 既可能表示 <code>len</code> 字节的 ASCII/UTF-8，也可能表示 <code>len</code> 个 UTF-16LE 码元（2×len 字节）。单遍贪心在其中 9 个模块上失败（8 个越界或提前收尾、1 个 <code>store-9a215eab</code> 尾偏移差 102 B），只有 39 个能与回溯结果逐字节对齐；<strong>对 <code>(pos, k)</code> 做 memo 化的回溯搜索则可让 48 个模块全部收敛</strong>（合计 9,056 atom，与声明数一致）。这说明该编码规则本身有歧义，内容级结论需以 atom 文本为准而非偏移。',
    '声明原子合计 <strong>16,215</strong> 个（2026-12-12 订正，原写 9,056）。真实编码其实没有歧义：每项的 <code>LEB128 v</code> 里 <strong>最低位就是显式 wide 标志</strong>（<code>wide = v &amp; 1</code>、<code>n = v &gt;&gt; 1</code>），<code>wide=0</code> 吃 <code>n</code> 字节（latin-1），<code>wide=1</code> 吃 <code>n×2</code> 字节（UTF-16LE）。早期版本把「窄 / 宽」当成要靠字节内容猜的隐式属性，又误把 LEB 数据位写成 <code>b &gt;&gt; 1</code>，于是单遍贪心在 9 个模块上崩、只能靠 memo 回溯硬凑 count 收敛到 9,056 —— 那个数字是错解的产物。<strong>用显式 wide 位后单遍解析 48/48 全部成功，且「解析→重编码」与原文逐字节完全一致</strong>，无需任何回溯。',
    "para 459")

rep('① 最初只实现了 (a)(b) 两种，导致 7 个模块报 <code>index out of range</code>。②（a）分支若不加「非空」判断，空 atom 会被当成 UTF-16 解码，把紧随其后的字节吃掉，后续整体错位。③ <strong>无 memo 的递归回溯会指数爆炸</strong>（实测跑满 2 分钟被杀）；对 <code>(pos, k)</code> 做 memo 后，单个模块最多几万次调用即收敛。④ 宽字符分支必须 <code>try/except UnicodeDecodeError</code> 回落，否则代理对残缺会直接抛出。按①②③④ 写出的解析器对 48 个模块<strong>全部成功</strong>，声明 9,056 atom 与实得完全一致。',
    '① 早期按「猜窄 / 宽」实现，7 个模块报 <code>index out of range</code>。②（a）分支若不加「非空」判断，空 atom 会被当成 UTF-16 解码，把紧随其后的字节吃掉，后续整体错位（正确做法：<code>n == 0</code> 直接产出空串、不消费字节）。③ 靠 memo 化的 <code>(pos, k)</code> 回溯去凑 count 是指标不治本——那只是因为解码规则本身错了；<strong>改用显式 wide 位后单遍线性解析即可，无回溯、无指数风险</strong>。④ 宽字符分支仍建议 <code>try/except UnicodeDecodeError</code> 兜底。按正确规则，48 个模块<strong>全部成功</strong>，合计 <strong>16,215</strong> atom（非 9,056），且重编码逐字节还原。',
    "para 1112")

rep('<tr><td><code>tools/analyze/qjs_atoms_v2.py</code></td><td><strong>atom 表解析（v2，memo 回溯，48/48 全解）</strong></td></tr>',
    '<tr><td><code>tools/analyze/qjs_atoms_v2.py</code></td><td>⚠️ <strong>已废弃</strong>：沿用 <code>b &gt;&gt; 1</code> 与 memo 回溯，输出计数不可信。正确实现见 <code>work/_an38.py</code>（显式 wide 位，48/48 逐字节还原）</td></tr>',
    "tools table")

rep('48 模块 / 9,056 atom', '48 模块 / 16,215 atom', "footer 9056")

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("bytes %d -> %d" % (len(orig), len(s)))
