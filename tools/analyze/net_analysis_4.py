
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""
Compare SSL/network-related strings in X7P vs CVI .so files
to find implementation differences
"""
import zipfile
import re
import struct

CVI_SO_SOURCE = r"releases/cvi/loli_cvi_v1.12.106.amr"
X7P_AMR = r"releases/x7p/loli_v1.12.113.amr"

with zipfile.ZipFile(X7P_AMR, 'r') as z:
    x7p_so = z.read("libs/libjsapi_bridge.so")
with zipfile.ZipFile(CVI_SO_SOURCE, 'r') as z:
    cvi_so = z.read("libs/libjsapi_bridge.so")

def get_all_strings(data, min_len=5):
    """Extract all printable strings from binary"""
    strings = re.findall(rb'[\x20-\x7e]{' + str(min_len).encode() + rb',}', data)
    return [s.decode('ascii', errors='replace') for s in strings]

x7p_strs = set(get_all_strings(x7p_so))
cvi_strs = set(get_all_strings(cvi_so))

print(f"X7P .so strings: {len(x7p_strs)}")
print(f"CVI .so strings: {len(cvi_strs)}")

# Network/SSL related keywords
net_keywords = [
    'ssl', 'SSL', 'tls', 'TLS', 'cert', 'Cert', 'https', 'HTTPS',
    'openssl', 'OpenSSL', 'mbedtls', 'MbedTLS', 'wolfssl',
    'certificate', 'Certificate', 'ca-cert', 'CA_',
    'verify', 'Verify', 'handshake', 'Handshake',
    'curl', 'CURL', 'libcurl',
    'http', 'HTTP', 'socket', 'Socket',
    'websocket', 'WebSocket', 'ws://', 'wss://',
    'fetch', 'Fetch', 'request', 'Request',
    'proxy', 'Proxy',
    'ca-bundle', 'cacert',
    'sha256', 'SHA256', 'sha1', 'SHA1', 'md5',
    'aes', 'AES', 'rsa', 'RSA',
    'connect', 'Connect', 'listen', 'Listen',
    'getaddrinfo', 'dns', 'DNS',
    'AF_INET', 'sockaddr',
]

# Find network-related strings in each
x7p_net = set()
cvi_net = set()

for s in x7p_strs:
    s_lower = s.lower()
    if any(k.lower() in s_lower for k in net_keywords):
        x7p_net.add(s)

for s in cvi_strs:
    s_lower = s.lower()
    if any(k.lower() in s_lower for k in net_keywords):
        cvi_net.add(s)

print(f"\nX7P network/SSL strings: {len(x7p_net)}")
print(f"CVI network/SSL strings: {len(cvi_net)}")

# Differences
only_x7p = x7p_net - cvi_net
only_cvi = cvi_net - x7p_net
common = x7p_net & cvi_net

print(f"\n{'='*70}")
print(f"ONLY IN X7P (missing from CVI): {len(only_x7p)}")
print(f"{'='*70}")
for s in sorted(only_x7p):
    print(f"  - {s}")

print(f"\n{'='*70}")
print(f"ONLY IN CVI (not in X7P): {len(only_cvi)}")
print(f"{'='*70}")
for s in sorted(only_cvi):
    print(f"  + {s}")

print(f"\n{'='*70}")
print(f"COMMON: {len(common)}")
print(f"{'='*70}")
for s in sorted(common):
    print(f"  = {s}")

# Also check for all HTTP/curl/fetch related strings more broadly
print(f"\n{'='*70}")
print(f"DETAILED: FetchBridge / HTTP implementation strings")
print(f"{'='*70}")

fetch_keywords = ['Fetch', 'fetch', 'http', 'HTTP', 'curl', 'CURL', 'ssl', 'SSL', 'cert', 'Cert']
x7p_fetch = [s for s in x7p_strs if any(k in s for k in fetch_keywords)]
cvi_fetch = [s for s in cvi_strs if any(k in s for k in fetch_keywords)]

print(f"\n--- X7P Fetch/HTTP/SSL strings ({len(x7p_fetch)}) ---")
for s in sorted(x7p_fetch):
    print(f"  {s}")

print(f"\n--- CVI Fetch/HTTP/SSL strings ({len(cvi_fetch)}) ---")
for s in sorted(cvi_fetch):
    print(f"  {s}")
