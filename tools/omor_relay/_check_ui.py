import re, sys

p = 'pages/index/index.js'
t = open(p, encoding='utf-8').read()

i = t.index('style_0')
seg = t[i:t.index('};', i)]
keys = re.findall(r'^\s{2}([A-Za-z_][A-Za-z0-9_]*)\s*:\s*\{', seg, re.M)

used = set(re.findall(r"staticClass: \['([A-Za-z0-9_]+)'", t))
missing = sorted(k for k in used if k not in keys)

print('style keys =', len(keys))
print('used classes =', len(used))
print('MISSING =', missing)
print('toastBar in keys:', 'toastBar' in keys, '| toastText in keys:', 'toastText' in keys)

bad = [pat for pat in ('=>', '`', 'let ', 'const ')]
hits = [pat for pat in bad if pat in t]
print('es6-noncompliant tokens =', hits)

# every method referenced as _vm.x in render template exists
refs = set(re.findall(r'_vm\.([A-Za-z_][A-Za-z0-9_]*)', t))
decl = set(re.findall(r'^\s{4}([A-Za-z_][A-Za-z0-9_]*)\s*:\s*function', t, re.M))
data_keys = set(re.findall(r'^\s{6}([A-Za-z_][A-Za-z0-9_]*)\s*:', t, re.M))
unknown = sorted(r for r in refs if r not in decl and r not in data_keys
                 and r not in ('_v', '_s', '_c'))
print('maybe-unknown _vm refs =', unknown[:20])

# --- 静态闸门：设备契约（每条都是踩过的坑，禁止回退） ---
problems = []

# 1) bridge 是模块不是全局：缺 import 会让 shell() 恒 null、sizeOf() 恒 0
if not re.search(r"^\s*import\s+bridge\s+from\s+'bridge'\s*;", t, re.M):
    problems.append("缺 `import bridge from 'bridge';`")

# 2) 设备是 Buildroot，没有 Android 的 am，也没有 curl（只有 busybox wget）
if 'am start' in t:
    problems.append('残留 Android `am start`')
if re.search(r"shell\(\s*'[^']*\bcurl\b", t):
    problems.append('残留 `curl` 调用（设备只有 wget）')

# 3) 交给 downloadFile / 播放器的地址必须是无 query 的路径式端点，
#    否则网关收到空参数（downloadFile 丢 ?a=b，已实测）。
#    注意：/api/img?u= 用于**显示**（jsapi http 不丢 query），不算违规；
#    只有 saveFrom / mediaUrl / attachUrl / saveCurImage 这些「交给下载器」的
#    位置必须用 /f/ 路径式端点。
try:
    i0 = t.index('saveFrom: function')
    i1 = t.index('runProbe: function')
    dl = t[i0:i1]
except ValueError:
    dl = ''
for name in ('saveFrom', 'mediaUrl', 'attachUrl', 'saveCurImage'):
    j = t.find(name + ': function')
    if j < 0:
        problems.append('缺方法 ' + name)
bad_q = re.findall(r"'(/api/(?:img|media|attach))\?", dl)
if bad_q:
    problems.append('下载链路仍用 query 端点：' + str(sorted(set(bad_q))))
if '/f/img/' not in t:
    problems.append('缺 /f/img/ 路径式端点')
if '/f/media/' not in t:
    problems.append('缺 /f/media/ 路径式端点')

# 3b) 播放器只吃本地路径：openSystemVideo 的实参不能是 http URL
k = t.find('openSystemVideo: function')
if k >= 0:
    body = t[k:k + 1600]
    if 'openSystemVideo(path)' not in body:
        problems.append('openSystemVideo 未按本地路径调用 bridge.Shell.openSystemVideo(path)')

# 4) 下载必须落到目标目录再校验大小，禁止「downloadFile 直接进相册」
if 'saveFrom' not in t:
    problems.append('缺 saveFrom')

for s in problems:
    print('GATE FAIL:', s)
print('GATES =', 'PASS' if not problems else 'FAIL')
sys.exit(0 if not problems else 1)
