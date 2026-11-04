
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
Deep analysis of network implementation:
1. FetchBridge vs JS fetch implementation
2. verifySSL function and SSL handling
3. WebSocket implementation details
4. Shell/curl-based download patterns
"""
import zipfile
import re
import struct

AMR = r"releases/x7p/loli_v1.12.113.amr"

def extract_strings_around(data, keyword, context=200):
    """Extract strings around a keyword with context"""
    results = []
    pos = 0
    keyword_bytes = keyword.encode('utf-8')
    while True:
        idx = data.find(keyword_bytes, pos)
        if idx == -1:
            break
        # Get surrounding printable context
        start = max(0, idx - context)
        end = min(len(data), idx + len(keyword_bytes) + context)
        # Extract printable chars
        chunk = data[start:end]
        # Convert to readable form, replace non-printable with dots
        readable = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        results.append((idx, readable))
        pos = idx + 1
    return results

with zipfile.ZipFile(AMR, 'r') as z:
    js_files = [f for f in z.namelist() if f.endswith('.js.bin')]
    
    # Key modules to analyze
    key_modules = [
        'base-c3e32094.js.bin',  # Base/fetch infrastructure
        'qqbot-ea0e17d7.js.bin',  # QQ bot WebSocket + fetch
        'chaty-544b640f.js.bin',  # Chaty WebSocket
        'desktop.js.bin',         # Desktop with fetch
        'other-0ee7978e.js.bin',  # AI assistant fetch
        'netease-eef63edf.js.bin', # Netease music
        'apps_webui.js.bin',      # WebUI browser
        'tools_settings.js.bin',  # Settings with verifySSL
        'tools_shell.js.bin',     # Shell tool
        'tools_admin.js.bin',     # Admin tool
    ]
    
    print("=" * 70)
    print("DEEP ANALYSIS: FETCH / NETWORK IMPLEMENTATION")
    print("=" * 70)
    
    for mod in key_modules:
        if mod not in js_files:
            # Find by pattern
            matches = [f for f in js_files if mod.split('-')[0] in f]
            if matches:
                mod = matches[0]
            else:
                continue
        
        data = z.read(mod)
        print(f"\n{'='*70}")
        print(f"MODULE: {mod}")
        print(f"{'='*70}")
        
        # 1. FetchBridge references
        fetch_ctx = extract_strings_around(data, 'FetchBridge', 150)
        if fetch_ctx:
            print(f"\n--- FetchBridge references ({len(fetch_ctx)}) ---")
            for i, (pos, ctx) in enumerate(fetch_ctx[:5]):
                print(f"  [{i}] ...{ctx}...")
        
        # 2. $Fetch references
        fetch_ctx2 = extract_strings_around(data, '$Fetch', 150)
        if fetch_ctx2:
            print(f"\n--- $Fetch references ({len(fetch_ctx2)}) ---")
            for i, (pos, ctx) in enumerate(fetch_ctx2[:5]):
                print(f"  [{i}] ...{ctx}...")
        
        # 3. verifySSL references
        ssl_ctx = extract_strings_around(data, 'verifySSL', 200)
        if ssl_ctx:
            print(f"\n--- verifySSL references ({len(ssl_ctx)}) ---")
            for i, (pos, ctx) in enumerate(ssl_ctx[:5]):
                print(f"  [{i}] ...{ctx}...")
        
        # 4. WebSocket implementation
        ws_ctx = extract_strings_around(data, 'WebSocket', 150)
        if ws_ctx:
            print(f"\n--- WebSocket references ({len(ws_ctx)}) ---")
            for i, (pos, ctx) in enumerate(ws_ctx[:5]):
                print(f"  [{i}] ...{ctx}...")
        
        # 5. curl usage patterns (shell-based downloads)
        curl_ctx = extract_strings_around(data, 'curl', 150)
        if curl_ctx:
            print(f"\n--- curl shell commands ({len(curl_ctx)}) ---")
            for i, (pos, ctx) in enumerate(curl_ctx[:5]):
                print(f"  [{i}] ...{ctx}...")
        
        # 6. ca-certificates / SSL cert path
        cert_ctx = extract_strings_around(data, 'ca-certificates', 200)
        if cert_ctx:
            print(f"\n--- SSL cert references ({len(cert_ctx)}) ---")
            for i, (pos, ctx) in enumerate(cert_ctx[:5]):
                print(f"  [{i}] ...{ctx}...")
        
        # 7. http proxy / local http server
        proxy_ctx = extract_strings_around(data, 'LocalHttpServer', 150)
        if proxy_ctx:
            print(f"\n--- LocalHttpServer references ({len(proxy_ctx)}) ---")
            for i, (pos, ctx) in enumerate(proxy_ctx[:3]):
                print(f"  [{i}] ...{ctx}...")
