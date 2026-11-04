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

print(f'共 {len(appids)} 个应用')
print()

all_apps = []
for appid in appids:
    manifest_path = f'/userdisk/secondary/miniapp/data/mini_app/pkg/{appid}/a/manifest.json'
    result = adb(f'cat {manifest_path} 2>/dev/null')
    if result and '{' in result:
        try:
            if result.startswith('\ufeff'):
                result = result[1:]
            m = json.loads(result)
            app_name = m.get('appName', '')
            version = m.get('version', '')
            all_apps.append((appid, app_name, version))
        except:
            all_apps.append((appid, '(解析失败)', '?'))

# 按名称排序
all_apps.sort(key=lambda x: x[1])

for appid, name, ver in all_apps:
    print(f'  {appid}  {name}  v{ver}')

print()
print(f'共 {len(all_apps)} 个应用')

# 搜索 Minecraft 相关
print()
print('--- 搜索 Minecraft/MC/我的世界 ---')
mc_keywords = ['minecraft', 'mc', 'craft', '我的世界', '方块', '沙盒']
found = []
for appid, name, ver in all_apps:
    name_lower = name.lower()
    if any(k in name_lower for k in mc_keywords):
        found.append((appid, name, ver))

if found:
    for appid, name, ver in found:
        print(f'  ✅ {name} (appid: {appid}, v{ver})')
else:
    print('  未找到相关应用')
