#!/usr/bin/env python3
import subprocess
import time

ADB_PATH = r'C:\Users\Ispark\Documents\platform-tools-latest-windows\platform-tools\adb.exe'
AUTH_PASSWORD = '125493'

proc = subprocess.Popen(
    [ADB_PATH, 'shell'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=0
)

# 读取初始输出
time.sleep(1)
import select
import sys

# 非阻塞读取所有可用输出
import os
if os.name == 'nt':
    # Windows 下用不同方式
    time.sleep(2)
    output = proc.stdout.read()
    print('INITIAL OUTPUT:')
    print(repr(output))
    print('---')

# 发送密码
print('SENDING PASSWORD...')
proc.stdin.write(AUTH_PASSWORD + '\n')
proc.stdin.flush()
time.sleep(2)

# 读取
output2 = proc.stdout.read()
print('AFTER PASSWORD:')
print(repr(output2))
print('---')

# 发送命令
print('SENDING CMD: uname -a')
proc.stdin.write('uname -a\n')
proc.stdin.flush()
time.sleep(2)

output3 = proc.stdout.read()
print('AFTER CMD:')
print(repr(output3))
print('---')

proc.stdin.write('exit\n')
proc.stdin.flush()
try:
    proc.wait(timeout=3)
except:
    proc.kill()
