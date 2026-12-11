import subprocess
adb = r'E:\A DL\adb.exe'
cmd = "tail -c 60000 /userdata/applog/DictPen_20261114_200105.log"
p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=60)
t = p.stdout.decode('utf-8', errors='replace')
lines = t.splitlines()
for i in range(1315, min(len(lines), 1363)):
    print(i, lines[i][:500])
