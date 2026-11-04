#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
有道词典笔 ADB 工具 - 处理交互式认证
"""
import subprocess
import time
import sys
import os

ADB_PATH = r'C:\Users\Ispark\Documents\platform-tools-latest-windows\platform-tools\adb.exe'
AUTH_PASSWORD = '125493'


def adb_shell(cmd, timeout=10):
    """执行 adb shell 命令，自动处理认证"""
    proc = subprocess.Popen(
        [ADB_PATH, 'shell'],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    output_lines = []
    
    try:
        # 等待认证提示，发送密码
        time.sleep(0.5)
        proc.stdin.write(AUTH_PASSWORD + '\n')
        proc.stdin.flush()
        time.sleep(0.5)
        
        # 发送命令
        proc.stdin.write(cmd + '\n')
        proc.stdin.flush()
        time.sleep(0.3)
        
        # 发送 exit 退出 shell
        proc.stdin.write('echo __CMD_DONE__\n')
        proc.stdin.flush()
        
        # 读取输出直到超时
        start = time.time()
        while time.time() - start < timeout:
            line = proc.stdout.readline()
            if not line:
                break
            line = line.rstrip('\n\r')
            output_lines.append(line)
            if '__CMD_DONE__' in line:
                break
        
        proc.stdin.write('exit\n')
        proc.stdin.flush()
        proc.wait(timeout=2)
        
    except Exception as e:
        output_lines.append(f'[错误] {e}')
        try:
            proc.kill()
        except:
            pass
    
    # 过滤掉认证提示和密码回显
    result_lines = []
    in_cmd_output = False
    for line in output_lines:
        if 'login with' in line or 'password' in line.lower():
            continue
        if line.strip() == AUTH_PASSWORD:
            continue
        if line.strip() == cmd.strip():
            in_cmd_output = True
            continue
        if '__CMD_DONE__' in line:
            break
        if in_cmd_output:
            result_lines.append(line)
    
    return '\n'.join(result_lines)


def adb_install(amr_path, timeout=30):
    """安装 .amr 文件"""
    # 先 push 到设备
    print(f'正在推送文件到设备...')
    push_proc = subprocess.run(
        [ADB_PATH, 'push', amr_path, '/tmp/tool_install.amr'],
        capture_output=True, text=True, timeout=60
    )
    print(push_proc.stdout.strip())
    if push_proc.returncode != 0:
        print(f'Push 失败: {push_proc.stderr.strip()}')
        return False
    
    # 安装 - 需要通过交互式 shell
    print(f'正在安装...')
    install_cmd = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr'
    result = adb_shell(install_cmd, timeout=timeout)
    print(result)
    return 'success' in result.lower() or '成功' in result or 'install' in result.lower()


def main():
    if len(sys.argv) < 2:
        print('用法:')
        print('  python youdao_adb.py shell "<命令>"')
        print('  python youdao_adb.py install <xxx.amr>')
        print('  python youdao_adb.py devices')
        print('  python youdao_adb.py info     # 查看设备信息')
        return
    
    action = sys.argv[1]
    
    if action == 'devices':
        result = subprocess.run([ADB_PATH, 'devices'], capture_output=True, text=True)
        print(result.stdout)
        
    elif action == 'shell':
        if len(sys.argv) < 3:
            print('请指定命令')
            return
        cmd = sys.argv[2]
        result = adb_shell(cmd)
        print(result)
        
    elif action == 'install':
        if len(sys.argv) < 3:
            print('请指定 .amr 文件路径')
            return
        amr_path = sys.argv[2]
        if not os.path.exists(amr_path):
            print(f'文件不存在: {amr_path}')
            return
        success = adb_install(amr_path)
        sys.exit(0 if success else 1)
        
    elif action == 'info':
        print('=== 设备信息 ===')
        print(adb_shell('cat /proc/version'))
        print()
        print(adb_shell('uname -a'))
        print()
        print(adb_shell('cat /proc/cpuinfo | head -5'))
        
    else:
        print(f'未知操作: {action}')


if __name__ == '__main__':
    main()
