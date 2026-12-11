import subprocess, re
adb = r'E:\A DL\adb.exe'
cmd = "tail -c 60000 /userdata/applog/DictPen_20261114_200105.log"
p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=60)
d = p.stdout
t = d.decode('utf-8', errors='replace')
lines = t.splitlines()
hits = [(i, l) for i, l in enumerate(lines)
        if re.search(r'dshpen|8001891010070002|视图|笔上DSH|not a function|SyntaxError|Error|error|render|QuickJS|falcon', l)]
print('total lines', len(lines), 'hits', len(hits))
for i, l in hits[-100:]:
    print(i, l[:400])
