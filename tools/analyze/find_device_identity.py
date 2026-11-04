import subprocess, os, shutil

ADB = shutil.which('adb') or 'adb'
# 尝试常见路径
for p in [
    r'C:\Users\Ispark\AppData\Local\Android\Sdk\platform-tools\adb.exe',
    r'C:\Program Files\platform-tools\adb.exe',
]:
    if os.path.isfile(p):
        ADB = p
        break

print(f'使用 ADB: {ADB}')

def adb(cmd):
    result = subprocess.run(
        [ADB] + cmd,
        capture_output=True, text=True, timeout=60
    )
    return result.stdout, result.stderr

# 1. 搜索所有 libjsapi_bridge.so
print('=== 设备上所有 libjsapi_bridge.so ===')
out, err = adb(['shell', 'find /oem /userdata /data -name "libjsapi_bridge.so" 2>/dev/null'])
print(out)
if err:
    print('err:', err[:200])

# 2. 搜索 bixia 相关
print()
print('=== bixia 相关文件 ===')
out, err = adb(['shell', 'find /oem /userdata /data -name "*bixia*" 2>/dev/null'])
print(out[:2000])

# 3. 列出小程序目录
print()
print('=== 小程序 appid 列表 ===')
out, err = adb(['shell', 'ls /oem/YoudaoDictPen/output/miniapps/ 2>/dev/null'])
print(out)

# 4. 检查 /userdata 中的小程序
print()
print('=== /userdata 中的 manifest ===')
out, err = adb(['shell', 'find /userdata -maxdepth 4 -name "manifest.json" 2>/dev/null | head -20'])
print(out)
