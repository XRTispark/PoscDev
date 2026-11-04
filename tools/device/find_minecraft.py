#!/usr/bin/env python3
import subprocess
import json

ADB = r'C:\Users\Ispark\Documents\platform-tools-latest-windows\platform-tools\adb.exe'

def adb(cmd):
    r = subprocess.run([ADB, 'shell', cmd], capture_output=True, text=True)
    return r.stdout.strip()

# 列出所有应用目录
dirs_output = adb("ls /userdisk/secondary/miniapp/data/mini_app/pkg/")
appids = [d.strip() for d in dirs_output.split() if d.strip()]

print(f'共 {len(appids)} 个应用，搜索 Minecraft 相关...')
print()

found = []
for appid in appids:
    manifest_path = f'/userdisk/secondary/miniapp/data/mini_app/pkg/{appid}/resources/manifest.json'
    result = adb(f'cat {manifest_path} 2>/dev/null')
    if result and '{' in result:
        try:
            # 尝试解析 JSON
            # 先清理 BOM
            if result.startswith('\ufeff'):
                result = result[1:]
            m = json.loads(result)
            app_name = m.get('appName', '')
            version = m.get('version', '')
            
            # 搜索 minecraft/mc/craft 相关
            name_lower = app_name.lower()
            if any(k in name_lower for k in ['minecraft', 'mc', 'craft', '我的世界']):
                found.append((appid, app_name, version))
                print(f'  ✅ {appid} -> {app_name} (v{version})')
        except:
            pass

print()
if found:
    print(f'找到 {len(found)} 个 Minecraft 相关应用:')
    for appid, name, ver in found:
        print(f'  {name} (appid: {appid}, v{ver})')
else:
    print('未找到 Minecraft 相关应用')
    print()
    print('显示所有应用名称供参考:')
    for appid in appids:
        manifest_path = f'/userdisk/secondary/miniapp/data/mini_app/pkg/{appid}/resources/manifest.json'
        result = adb(f'cat {manifest_path} 2>/dev/null')
        if result and '{' in result:
            try:
                if result.startswith('\ufeff'):
                    result = result[1:]
                m = json.loads(result)
                print(f'  {appid}  {m.get("appName", "?")}  v{m.get("version", "?")}')
            except:
                print(f'  {appid}  (解析失败)')
