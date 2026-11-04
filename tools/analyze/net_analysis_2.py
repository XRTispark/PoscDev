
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
Extract all network-related strings from all JS bytecode modules
to understand how HTTP/WebSocket requests are made
"""
import zipfile
import re
import json

AMR = r"releases/x7p/loli_v1.12.113.amr"

with zipfile.ZipFile(AMR, 'r') as z:
    js_files = [f for f in z.namelist() if f.endswith('.js.bin')]
    
    all_strings = {}
    all_urls = {}
    
    for jf in js_files:
        data = z.read(jf)
        # Extract printable strings (5+ chars)
        strings = re.findall(rb'[\x20-\x7e]{6,}', data)
        str_list = [s.decode('ascii', errors='replace') for s in strings]
        
        # Network-related keywords
        net_keywords = [
            'http', 'https', 'ws://', 'wss://', 'fetch', 'XMLHttpRequest', 'xhr',
            'websocket', 'WebSocket', 'socket', 'connect', 'request', 'response',
            'ssl', 'tls', 'cert', 'certificate', 'https', 'SSL_', 'TLS_',
            'url', 'URL', 'host', 'port', 'domain', 'dns', 'DNS',
            'header', 'Header', 'cookie', 'Cookie', 'session',
            'upload', 'download', 'downloadFile', 'uploadFile',
            'post', 'POST', 'get', 'GET', 'put', 'DELETE',
            'ajax', 'axios', 'promise', 'async', 'await',
            'base64', 'blob', 'arraybuffer', 'json',
            'statusCode', 'status_code', 'statusText',
            'onopen', 'onclose', 'onmessage', 'onerror', 'readyState',
            'send', 'recv', 'receive', 'emit', 'on',
            'abort', 'timeout', 'retry', 'reconnect',
            'proxy', 'cors', 'origin', 'referer', 'user-agent',
            'content-type', 'Content-Type', 'application/json', 'multipart',
            'FetchBridge', 'fetchBridge', 'fetchApi',
            'ShellBridge', 'exec', 'shell', 'curl', 'wget',
        ]
        
        interesting = []
        for s in sorted(set(str_list)):
            s_lower = s.lower()
            if any(k.lower() in s_lower for k in net_keywords):
                interesting.append(s)
        
        if interesting:
            all_strings[jf] = interesting
        
        # Extract URLs
        urls = re.findall(rb'https?://[^\s\x00-\x1f"\\]+', data)
        ws_urls = re.findall(rb'wss?://[^\s\x00-\x1f"\\]+', data)
        all_url_list = [u.decode('ascii', errors='replace') for u in urls] + [u.decode('ascii', errors='replace') for u in ws_urls]
        if all_url_list:
            all_urls[jf] = sorted(set(all_url_list))
    
    # Print summary
    print("=" * 70)
    print("NETWORK-RELATED STRINGS BY MODULE")
    print("=" * 70)
    
    for fname in sorted(all_strings.keys()):
        strings = all_strings[fname]
        print(f"\n--- {fname} ({len(strings)} matches) ---")
        # Group by type
        http_related = [s for s in strings if 'http' in s.lower() or 'https' in s.lower()]
        ws_related = [s for s in strings if 'ws' in s.lower() and 'http' not in s.lower() and 'new' not in s.lower()]
        fetch_related = [s for s in strings if 'fetch' in s.lower()]
        ssl_related = [s for s in strings if 'ssl' in s.lower() or 'cert' in s.lower() or 'tls' in s.lower()]
        url_related = [s for s in strings if 'url' in s.lower() or 'URL' in s]
        other = [s for s in strings if s not in http_related and s not in ws_related 
                 and s not in fetch_related and s not in ssl_related and s not in url_related]
        
        if http_related:
            print(f"  HTTP: {len(http_related)}")
            for s in http_related[:15]:
                print(f"    {s}")
            if len(http_related) > 15:
                print(f"    ... and {len(http_related)-15} more")
        
        if ws_related:
            print(f"  WebSocket: {len(ws_related)}")
            for s in ws_related[:15]:
                print(f"    {s}")
            if len(ws_related) > 15:
                print(f"    ... and {len(ws_related)-15} more")
        
        if fetch_related:
            print(f"  Fetch: {len(fetch_related)}")
            for s in fetch_related[:10]:
                print(f"    {s}")
        
        if ssl_related:
            print(f"  SSL/Cert: {len(ssl_related)}")
            for s in ssl_related:
                print(f"    {s}")
        
        if url_related:
            print(f"  URL: {len(url_related)}")
            for s in url_related[:10]:
                print(f"    {s}")
    
    # Print all URLs found
    print("\n" + "=" * 70)
    print("ALL URLS FOUND IN CODE")
    print("=" * 70)
    for fname in sorted(all_urls.keys()):
        urls = all_urls[fname]
        print(f"\n--- {fname} ({len(urls)} URLs) ---")
        for u in urls:
            print(f"  {u}")
