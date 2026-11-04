#!/usr/bin/env python3
# -*- coding: utf-8 -*-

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
CVI AMR 移植工具 - 将 X7P (RK-GST/ARM64) 的 .amr 移植到 S6P (CVI/ARM32)
支持图形界面和命令行两种模式
"""

import os
import sys
import json
import hashlib
import zipfile
import struct
import shutil
import subprocess
import threading
import traceback
import io
from pathlib import Path

# 修复 Windows 控制台中文编码
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# 配置
CVI_SO_FILENAME = 'libs/installed_cvi_original.so'
CVI_SO_MD5 = '0bc8ebefa1202e48df374217995d1a12'
CVI_SO_SIZE = 9477652
SO_KEY = 'libs/libjsapi_bridge.so'
SEVENZIP_PATHS = [
    r'C:\Program Files\7-Zip\7z.exe',
    r'C:\Program Files (x86)\7-Zip\7z.exe',
]


def find_sevenzip():
    """查找 7-Zip 可执行文件"""
    for p in SEVENZIP_PATHS:
        if os.path.exists(p):
            return p
    # 尝试从 PATH 查找
    try:
        result = subprocess.run(['where', '7z'], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip().split('\n')[0]
    except:
        pass
    return None


def get_resource_path(relative_path):
    """获取资源路径（兼容 PyInstaller 打包）"""
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    full_path = os.path.join(base_path, relative_path)
    if os.path.exists(full_path):
        return full_path
    
    # 也尝试当前工作目录
    cwd_path = os.path.join(os.getcwd(), relative_path)
    if os.path.exists(cwd_path):
        return cwd_path
    
    return full_path


def load_cvi_so():
    """加载 CVI 版 .so 文件"""
    # 优先从 exe 同目录查找
    exe_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    so_path = os.path.join(exe_dir, CVI_SO_FILENAME)
    if os.path.exists(so_path):
        with open(so_path, 'rb') as f:
            data = f.read()
        if len(data) == CVI_SO_SIZE and hashlib.md5(data).hexdigest() == CVI_SO_MD5:
            return data, so_path
    
    # 尝试当前目录
    if os.path.exists(CVI_SO_FILENAME):
        with open(CVI_SO_FILENAME, 'rb') as f:
            data = f.read()
        if len(data) == CVI_SO_SIZE and hashlib.md5(data).hexdigest() == CVI_SO_MD5:
            return data, CVI_SO_FILENAME
    
    # 尝试资源路径
    res_path = get_resource_path(CVI_SO_FILENAME)
    if os.path.exists(res_path):
        with open(res_path, 'rb') as f:
            data = f.read()
        if len(data) == CVI_SO_SIZE and hashlib.md5(data).hexdigest() == CVI_SO_MD5:
            return data, res_path
    
    return None, None


def get_elf_info(data):
    """获取 ELF 文件信息"""
    if len(data) < 20 or data[:4] != b'\x7fELF':
        return None
    ei_class = data[4]  # 1=32bit, 2=64bit
    ei_data = data[5]   # 1=LE, 2=BE
    if ei_data == 1:
        e_machine = struct.unpack('<H', data[18:20])[0]
    else:
        e_machine = struct.unpack('>H', data[18:20])[0]
    
    bits = '32-bit' if ei_class == 1 else '64-bit'
    endian = 'LE' if ei_data == 1 else 'BE'
    machines = {
        0x28: 'ARM',
        0xB7: 'AArch64 (ARM64)',
        0x03: 'x86',
        0x3E: 'x86-64',
    }
    mach_name = machines.get(e_machine, f'unknown(0x{e_machine:x})')
    return {'bits': bits, 'endian': endian, 'machine': mach_name, 'ei_class': ei_class}


def analyze_amr(amr_path):
    """分析 .amr 文件，返回分析结果"""
    result = {
        'path': amr_path,
        'size': os.path.getsize(amr_path),
        'valid_zip': False,
        'truncated': False,
        'appName': '',
        'appid': '',
        'version': '',
        'file_count': 0,
        'cert_count': 0,
        'so_info': None,
        'so_elf': None,
        'cert_pass': 0,
        'cert_fail': 0,
        'bad_files': [],
        'missing_files': [],
        'can_port': False,
        'reason': '',
        'so_files': [],
    }
    
    # 尝试标准 ZIP 读取
    try:
        with zipfile.ZipFile(amr_path, 'r') as z:
            result['valid_zip'] = True
            names = z.namelist()
            result['file_count'] = len(names)
            
            # 读取 manifest
            if 'manifest.json' in names:
                try:
                    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
                    result['appName'] = manifest.get('appName', '')
                    result['appid'] = manifest.get('appid', '')
                    result['version'] = manifest.get('version', '')
                    cert = manifest.get('cert', {})
                    result['cert_count'] = len(cert)
                except:
                    result['reason'] = 'manifest.json 解析失败'
                    return result
            else:
                result['reason'] = '缺少 manifest.json'
                return result
            
            # 检查 .so
            if SO_KEY in names:
                so_data = z.read(SO_KEY)
                result['so_info'] = {
                    'size': len(so_data),
                    'md5': hashlib.md5(so_data).hexdigest(),
                }
                result['so_elf'] = get_elf_info(so_data)
            
            # 列出所有 .so
            result['so_files'] = [n for n in names if n.endswith('.so')]
            
            # 完整性校验
            cert = manifest.get('cert', {})
            for fname, fc in cert.items():
                try:
                    data = z.read(fname)
                    if len(data) == fc['size'] and hashlib.md5(data).hexdigest() == fc['md5']:
                        result['cert_pass'] += 1
                    else:
                        result['cert_fail'] += 1
                        result['bad_files'].append(fname)
                except KeyError:
                    result['cert_fail'] += 1
                    result['missing_files'].append(fname)
            
            if result['cert_fail'] == 0:
                result['truncated'] = False
            else:
                result['truncated'] = True
            
    except zipfile.BadZipFile:
        result['valid_zip'] = False
        result['truncated'] = True
        # 尝试用 7-Zip 提取分析
        sevenzip = find_sevenzip()
        if sevenzip:
            extract_dir = os.path.join(os.path.dirname(amr_path), '_temp_analyze')
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            try:
                subprocess.run(
                    [sevenzip, 'x', amr_path, f'-o{extract_dir}', '-y'],
                    capture_output=True, text=True, timeout=60
                )
                
                # 统计提取的文件
                extracted = []
                for root, dirs, files in os.walk(extract_dir):
                    for f in files:
                        fp = os.path.join(root, f)
                        rel = os.path.relpath(fp, extract_dir).replace('\\', '/')
                        extracted.append(rel)
                
                result['file_count'] = len(extracted)
                
                # 读取 manifest
                manifest_path = os.path.join(extract_dir, 'manifest.json')
                if os.path.exists(manifest_path):
                    with open(manifest_path, 'r', encoding='utf-8-sig') as f:
                        manifest = json.load(f)
                    result['appName'] = manifest.get('appName', '')
                    result['appid'] = manifest.get('appid', '')
                    result['version'] = manifest.get('version', '')
                    cert = manifest.get('cert', {})
                    result['cert_count'] = len(cert)
                    
                    # 检查哪些文件缺失
                    extracted_set = set(extracted)
                    cert_set = set(cert.keys())
                    missing = cert_set - extracted_set
                    result['missing_files'] = sorted(list(missing))
                    
                    # 检查 .so
                    so_rel = SO_KEY
                    so_path = os.path.join(extract_dir, so_rel.replace('/', os.sep))
                    if os.path.exists(so_path):
                        with open(so_path, 'rb') as f:
                            so_data = f.read()
                        result['so_info'] = {
                            'size': len(so_data),
                            'md5': hashlib.md5(so_data).hexdigest(),
                        }
                        result['so_elf'] = get_elf_info(so_data)
                    
                    result['so_files'] = [n for n in extracted if n.endswith('.so')]
                
                # 清理
                if os.path.exists(extract_dir):
                    shutil.rmtree(extract_dir)
            except:
                if os.path.exists(extract_dir):
                    shutil.rmtree(extract_dir)
    
    # 判断可移植性
    if not result['so_info']:
        result['can_port'] = False
        result['reason'] = '未找到 libjsapi_bridge.so'
    elif len(result['so_files']) > 1:
        result['can_port'] = False
        result['reason'] = f'存在多个原生库 ({len(result["so_files"])} 个)，可能有其他 ARM64 依赖'
    elif result['so_elf'] and result['so_elf']['ei_class'] == 1:
        result['can_port'] = False
        result['reason'] = '已经是 32-bit 架构，不需要移植'
    elif SO_KEY not in result['so_files'] and len(result['so_files']) == 1:
        result['can_port'] = False
        result['reason'] = f'使用非标准原生库: {result["so_files"][0]}'
    else:
        result['can_port'] = True
        result['reason'] = '标准 libjsapi_bridge.so，可移植'
    
    return result


def port_amr(amr_path, output_path=None, progress_callback=None, log_callback=None):
    """移植 .amr 文件到 CVI 架构
    
    Args:
        amr_path: 输入 .amr 文件路径
        output_path: 输出路径，None 则自动生成
        progress_callback: 进度回调函数(percent, message)
        log_callback: 日志回调函数(message)
    
    Returns:
        (success, output_path, message)
    """
    
    def log(msg):
        if log_callback:
            log_callback(msg)
    
    def progress(pct, msg=''):
        if progress_callback:
            progress_callback(pct, msg)
    
    # 加载 CVI .so
    progress(5, '加载 CVI .so...')
    cvi_so, cvi_so_path = load_cvi_so()
    if cvi_so is None:
        return False, None, f'未找到 {CVI_SO_FILENAME}，请确保该文件与程序在同一目录'
    log(f'CVI .so: {cvi_so_path}')
    log(f'大小: {len(cvi_so):,} bytes, MD5: {hashlib.md5(cvi_so).hexdigest()}')
    
    # 自动生成输出路径
    if output_path is None:
        base, ext = os.path.splitext(amr_path)
        basename = os.path.basename(base)
        if 'cvi' not in basename.lower():
            output_path = base + '_cvi' + ext
        else:
            output_path = base + '_out' + ext
    
    progress(10, '分析输入文件...')
    log(f'输入: {amr_path}')
    log(f'输出: {output_path}')
    
    # 分析文件
    try:
        with zipfile.ZipFile(amr_path, 'r') as z:
            names = z.namelist()
            manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
            so_data = z.read(SO_KEY)
            
            log(f'appid: {manifest.get("appid", "")}')
            log(f'version: {manifest.get("version", "")}')
            log(f'文件数: {len(names)}')
            
            elf_info = get_elf_info(so_data)
            if elf_info:
                log(f'原 .so: {elf_info["bits"]} {elf_info["machine"]} ({len(so_data):,} bytes)')
            
            # 检查完整性
            cert = manifest.get('cert', {})
            all_ok = True
            bad_count = 0
            for fname, fc in cert.items():
                try:
                    data = z.read(fname)
                    if len(data) != fc['size'] or hashlib.md5(data).hexdigest() != fc['md5']:
                        all_ok = False
                        bad_count += 1
                except KeyError:
                    all_ok = False
                    bad_count += 1
            
            if all_ok:
                log('ZIP 完整性: 全部通过 (标准模式)')
                mode = 'standard'
            else:
                log(f'ZIP 完整性: {bad_count} 个文件有问题 (截断模式)')
                mode = 'truncated'
    except zipfile.BadZipFile:
        log('ZIP 损坏，使用截断模式')
        mode = 'truncated'
    
    progress(30, '移植中...')
    
    if mode == 'standard':
        # 标准模式
        try:
            with zipfile.ZipFile(amr_path, 'r') as zin:
                manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))
                manifest['cert'][SO_KEY]['size'] = len(cvi_so)
                manifest['cert'][SO_KEY]['md5'] = hashlib.md5(cvi_so).hexdigest()
                new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)
                
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zout:
                    total = len(zin.infolist())
                    done = 0
                    for item in zin.infolist():
                        if item.filename == SO_KEY:
                            zout.writestr(item.filename, cvi_so)
                        elif item.filename == 'manifest.json':
                            zout.writestr(item.filename, new_manifest)
                        else:
                            zout.writestr(item, zin.read(item.filename))
                        done += 1
                        progress(30 + int(50 * done / total), f'写入: {item.filename[:50]}')
            
            log('移植完成 (标准模式)')
        except Exception as e:
            return False, None, f'标准模式移植失败: {e}'
    else:
        # 截断模式
        sevenzip = find_sevenzip()
        if not sevenzip:
            return False, None, '未找到 7-Zip，无法处理截断的 ZIP 文件\n请安装 7-Zip 后重试'
        
        extract_dir = os.path.join(os.path.dirname(output_path), '_temp_extract')
        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir)
        
        try:
            log('用 7-Zip 提取文件...')
            result = subprocess.run(
                [sevenzip, 'x', amr_path, f'-o{extract_dir}', '-y'],
                capture_output=True, text=True, timeout=120
            )
            if result.returncode > 1:  # 0=成功, 1=警告(截断), 2=错误
                log(f'7-Zip 返回码: {result.returncode}')
            
            # 读取 manifest
            manifest_path = os.path.join(extract_dir, 'manifest.json')
            with open(manifest_path, 'r', encoding='utf-8-sig') as f:
                manifest = json.load(f)
            
            # 收集提取的文件
            extracted = {}
            for root, dirs, files in os.walk(extract_dir):
                for f in files:
                    fp = os.path.join(root, f)
                    rel = os.path.relpath(fp, extract_dir).replace('\\', '/')
                    extracted[rel] = fp
            
            log(f'提取文件数: {len(extracted)}')
            
            # 移除缺失的 cert 条目
            cert = manifest.get('cert', {})
            extracted_set = set(extracted.keys())
            cert_set = set(cert.keys())
            missing = cert_set - extracted_set
            
            if missing:
                log(f'移除 {len(missing)} 个缺失文件的 cert 条目')
                for fname in missing:
                    del cert[fname]
            
            # 替换 .so
            manifest['cert'][SO_KEY] = {
                'size': len(cvi_so),
                'md5': hashlib.md5(cvi_so).hexdigest()
            }
            new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)
            
            # 重建 ZIP
            progress(50, '重建 ZIP...')
            log('重建 ZIP...')
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zout:
                zout.writestr('manifest.json', new_manifest)
                total = len(extracted)
                done = 0
                for rel, fp in extracted.items():
                    if rel == 'manifest.json':
                        continue
                    if rel == SO_KEY:
                        zout.writestr(rel, cvi_so)
                    else:
                        with open(fp, 'rb') as f:
                            zout.writestr(rel, f.read())
                    done += 1
                    progress(50 + int(40 * done / total), f'写入: {rel[:50]}')
            
            log('移植完成 (截断模式)')
            
        except Exception as e:
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            return False, None, f'截断模式移植失败: {e}'
        finally:
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
    
    progress(90, '验证输出...')
    log('验证输出文件...')
    
    # 验证
    try:
        with zipfile.ZipFile(output_path, 'r') as z:
            names = z.namelist()
            m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
            
            # 验证 .so
            so_data = z.read(SO_KEY)
            so_md5 = hashlib.md5(so_data).hexdigest()
            if len(so_data) != len(cvi_so) or so_md5 != hashlib.md5(cvi_so).hexdigest():
                return False, output_path, '.so 验证失败'
            
            elf_info = get_elf_info(so_data)
            if elf_info and elf_info['ei_class'] != 1:
                return False, output_path, f'.so 架构错误: {elf_info["bits"]}'
            
            # 验证 manifest
            cert = m['cert'][SO_KEY]
            if cert['size'] != len(cvi_so) or cert['md5'] != hashlib.md5(cvi_so).hexdigest():
                return False, output_path, 'manifest 中 .so 校验信息不匹配'
            
            # 全文件校验
            cert = m.get('cert', {})
            passed = 0
            failed = []
            for fname, fc in cert.items():
                if fname not in names:
                    failed.append(f'{fname} (缺失)')
                    continue
                data = z.read(fname)
                if len(data) != fc['size'] or hashlib.md5(data).hexdigest() != fc['md5']:
                    failed.append(fname)
                else:
                    passed += 1
            
            if failed:
                log(f'校验失败: {len(failed)} 个文件')
                for f in failed[:5]:
                    log(f'  - {f}')
                return False, output_path, f'{len(failed)} 个文件校验失败'
            
            log(f'验证通过: {passed} 个文件全部正确')
            
    except Exception as e:
        return False, output_path, f'验证失败: {e}'
    
    progress(100, '完成!')
    out_size = os.path.getsize(output_path)
    log(f'输出文件: {output_path} ({out_size/1024/1024:.2f} MB)')
    
    return True, output_path, '移植成功'


def run_gui():
    """运行图形界面"""
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox, scrolledtext
    except ImportError:
        print('错误: 无法导入 tkinter，请使用命令行模式')
        return False
    
    class App:
        def __init__(self, root):
            self.root = root
            self.root.title('CVI AMR 移植工具')
            self.root.geometry('600x500')
            self.root.minsize(500, 400)
            
            # 拖拽支持
            try:
                # 尝试使用 tkinterdnd2
                from tkinterdnd2 import DND_FILES, TkinterDnD
                self.root = TkinterDnD.Tk()
                self.root.title('CVI AMR 移植工具')
                self.root.geometry('600x500')
                self.has_dnd = True
            except ImportError:
                self.has_dnd = False
            
            self._build_ui()
            self._check_cvi_so()
        
        def _build_ui(self):
            # 顶部：文件选择
            top_frame = ttk.Frame(self.root, padding=10)
            top_frame.pack(fill=tk.X)
            
            ttk.Label(top_frame, text='输入 .amr 文件:', font=('Arial', 10, 'bold')).pack(anchor=tk.W)
            
            file_frame = ttk.Frame(top_frame)
            file_frame.pack(fill=tk.X, pady=(5, 0))
            
            self.input_var = tk.StringVar()
            self.input_entry = ttk.Entry(file_frame, textvariable=self.input_var)
            self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            ttk.Button(file_frame, text='浏览...', command=self._browse_file, width=8).pack(side=tk.LEFT, padx=(5, 0))
            
            # 拖拽提示
            if self.has_dnd:
                self.input_entry.drop_target_register(DND_FILES)
                self.input_entry.dnd_bind('<<Drop>>', self._on_drop)
                ttk.Label(top_frame, text='💡 也可以直接拖拽文件到输入框', 
                         foreground='gray', font=('Arial', 8)).pack(anchor=tk.W, pady=(3, 0))
            
            # 分析结果区域
            info_frame = ttk.LabelFrame(self.root, text='文件信息', padding=10)
            info_frame.pack(fill=tk.X, padx=10)
            
            self.info_text = tk.Text(info_frame, height=6, state=tk.DISABLED, 
                                     font=('Consolas', 9), bg='#f5f5f5')
            self.info_text.pack(fill=tk.X)
            
            # 操作按钮
            btn_frame = ttk.Frame(self.root, padding=10)
            btn_frame.pack(fill=tk.X)
            
            self.analyze_btn = ttk.Button(btn_frame, text='分析文件', command=self._analyze)
            self.analyze_btn.pack(side=tk.LEFT)
            
            self.port_btn = ttk.Button(btn_frame, text='开始移植', command=self._port, state=tk.DISABLED)
            self.port_btn.pack(side=tk.LEFT, padx=(10, 0))
            
            self.open_btn = ttk.Button(btn_frame, text='打开输出目录', command=self._open_output, state=tk.DISABLED)
            self.open_btn.pack(side=tk.RIGHT)
            
            # 进度条
            prog_frame = ttk.Frame(self.root, padding=(10, 0, 10, 10))
            prog_frame.pack(fill=tk.X)
            
            self.progress_var = tk.DoubleVar()
            self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var, maximum=100)
            self.progress_bar.pack(fill=tk.X)
            
            self.status_var = tk.StringVar(value='就绪')
            ttk.Label(prog_frame, textvariable=self.status_var, foreground='gray').pack(anchor=tk.W, pady=(3, 0))
            
            # 日志区域
            log_frame = ttk.LabelFrame(self.root, text='日志', padding=5)
            log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
            
            self.log_text = scrolledtext.ScrolledText(log_frame, height=8, font=('Consolas', 8))
            self.log_text.pack(fill=tk.BOTH, expand=True)
        
        def _check_cvi_so(self):
            cvi_so, path = load_cvi_so()
            if cvi_so:
                self._log(f'✅ CVI .so 已加载: {path}')
            else:
                self._log(f'❌ 未找到 {CVI_SO_FILENAME}')
                self._log(f'   请将 {CVI_SO_FILENAME} 放到程序同目录下')
        
        def _browse_file(self):
            filename = filedialog.askopenfilename(
                title='选择 .amr 文件',
                filetypes=[('AMR 文件', '*.amr'), ('所有文件', '*.*')]
            )
            if filename:
                self.input_var.set(filename)
                self._analyze()
        
        def _on_drop(self, event):
            files = event.data
            if files:
                # 处理多个文件的情况，取第一个
                first = files.split()[0].strip('{}')
                self.input_var.set(first)
                self._analyze()
        
        def _log(self, msg):
            self.log_text.insert(tk.END, msg + '\n')
            self.log_text.see(tk.END)
        
        def _set_info(self, text):
            self.info_text.config(state=tk.NORMAL)
            self.info_text.delete('1.0', tk.END)
            self.info_text.insert('1.0', text)
            self.info_text.config(state=tk.DISABLED)
        
        def _analyze(self):
            path = self.input_var.get().strip()
            if not path or not os.path.exists(path):
                messagebox.showwarning('提示', '请选择有效的 .amr 文件')
                return
            
            self._log(f'分析: {path}')
            self.status_var.set('分析中...')
            self.root.update()
            
            try:
                result = analyze_amr(path)
                
                info = f'appName: {result["appName"]}\n'
                info += f'appid:   {result["appid"]}\n'
                info += f'version: {result["version"]}\n'
                info += f'文件数: {result["file_count"]}  |  cert: {result["cert_count"]}\n'
                if result['so_elf']:
                    info += f'.so 架构: {result["so_elf"]["bits"]} {result["so_elf"]["machine"]}\n'
                    info += f'.so 大小: {result["so_info"]["size"]:,} bytes\n'
                info += f'原生库数: {len(result["so_files"])}\n'
                trunc_text = '完整' if not result['truncated'] else f'截断 ({result.get("cert_fail", 0)} 个问题)'
                info += f'完整性: {trunc_text}\n'
                info += f'\n可移植性: {"✅ 可以移植" if result["can_port"] else "❌ 不可移植"}\n'
                if not result['can_port']:
                    info += f'原因: {result["reason"]}'
                
                self._set_info(info)
                
                if result['can_port']:
                    self.port_btn.config(state=tk.NORMAL)
                    self._log('✅ 可以移植')
                else:
                    self.port_btn.config(state=tk.DISABLED)
                    self._log(f'❌ 不可移植: {result["reason"]}')
                
                self.status_var.set('分析完成')
                
            except Exception as e:
                self._log(f'分析失败: {e}')
                self.status_var.set('分析失败')
                traceback.print_exc()
        
        def _port(self):
            path = self.input_var.get().strip()
            if not path:
                return
            
            self.port_btn.config(state=tk.DISABLED)
            self.analyze_btn.config(state=tk.DISABLED)
            self.progress_var.set(0)
            
            # 在后台线程运行
            t = threading.Thread(target=self._port_thread, args=(path,), daemon=True)
            t.start()
        
        def _port_thread(self, path):
            try:
                def log_cb(msg):
                    self.root.after(0, lambda: self._log(msg))
                
                def prog_cb(pct, msg=''):
                    self.root.after(0, lambda: self._update_progress(pct, msg))
                
                success, output_path, msg = port_amr(path, None, prog_cb, log_cb)
                
                self.root.after(0, lambda: self._port_done(success, output_path, msg))
            except Exception as e:
                self.root.after(0, lambda: self._port_done(False, None, str(e)))
        
        def _update_progress(self, pct, msg):
            self.progress_var.set(pct)
            if msg:
                self.status_var.set(msg)
        
        def _port_done(self, success, output_path, msg):
            self.port_btn.config(state=tk.NORMAL)
            self.analyze_btn.config(state=tk.NORMAL)
            
            if success:
                self.status_var.set('移植成功!')
                self.output_path = output_path
                self.open_btn.config(state=tk.NORMAL)
                messagebox.showinfo('成功', f'移植成功！\n\n输出: {output_path}')
            else:
                self.status_var.set('移植失败')
                messagebox.showerror('失败', f'移植失败: {msg}')
        
        def _open_output(self):
            if hasattr(self, 'output_path') and self.output_path:
                out_dir = os.path.dirname(self.output_path)
                if os.path.exists(out_dir):
                    os.startfile(out_dir)
    
    root = tk.Tk()
    app = App(root)
    root.mainloop()
    return True


def run_cli(args):
    """运行命令行模式"""
    if len(args) < 1:
        print('用法:')
        print('  cvi_port.exe <input.amr> [output.amr]')
        print('  cvi_port.exe --gui          # 启动图形界面')
        print('  cvi_port.exe --analyze <file.amr>  # 仅分析不移植')
        return 1
    
    if args[0] == '--gui':
        return 0 if run_gui() else 1
    
    if args[0] == '--analyze':
        if len(args) < 2:
            print('请指定要分析的文件')
            return 1
        result = analyze_amr(args[1])
        print(f'\n=== {args[1]} 分析结果 ===')
        print(f'appName: {result["appName"]}')
        print(f'appid:   {result["appid"]}')
        print(f'version: {result["version"]}')
        print(f'文件数: {result["file_count"]}')
        print(f'cert 数: {result["cert_count"]}')
        if result['so_elf']:
            print(f'.so 架构: {result["so_elf"]["bits"]} {result["so_elf"]["machine"]}')
            print(f'.so 大小: {result["so_info"]["size"]:,} bytes')
            print(f'.so MD5:  {result["so_info"]["md5"]}')
        print(f'原生库数: {len(result["so_files"])}')
        for so in result['so_files']:
            print(f'  - {so}')
        print(f'ZIP 完整: {"是" if not result["truncated"] else "否 (截断)"}')
        print(f'可移植性: {"是" if result["can_port"] else "否"}')
        if not result['can_port']:
            print(f'原因: {result["reason"]}')
        return 0
    
    input_file = args[0]
    output_file = args[1] if len(args) > 1 else None
    
    if not os.path.exists(input_file):
        print(f'错误: 文件不存在: {input_file}')
        return 1
    
    print(f'输入: {input_file}')
    if output_file:
        print(f'输出: {output_file}')
    
    def log(msg):
        print(f'  {msg}')
    
    def prog(pct, msg=''):
        if msg:
            print(f'[{pct:3d}%] {msg}')
    
    success, output_path, msg = port_amr(input_file, output_file, prog, log)
    
    if success:
        print(f'\n✅ 移植成功!')
        print(f'   输出: {output_path}')
        return 0
    else:
        print(f'\n❌ 移植失败: {msg}')
        return 1


def run_interactive():
    """交互式命令行模式（无 tkinter 时的备选方案）"""
    print()
    print('=' * 50)
    print('  CVI AMR 移植工具 - 交互模式')
    print('=' * 50)
    print()
    
    # 检查 .so
    cvi_so, so_path = load_cvi_so()
    if cvi_so:
        print(f'✅ CVI .so 已加载: {so_path}')
    else:
        print(f'❌ 未找到 {CVI_SO_FILENAME}')
        print(f'   请将该文件放到程序同目录下')
        print()
        input('按回车键退出...')
        return 1
    
    print()
    
    # 查找当前目录的 .amr 文件
    current_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    amr_files = [f for f in os.listdir(current_dir) if f.endswith('.amr') and 'cvi' not in f.lower()]
    
    # 也查找当前工作目录
    cwd_files = [f for f in os.listdir('.') if f.endswith('.amr') and 'cvi' not in f.lower() and os.path.abspath(f) != os.path.join(current_dir, f)]
    
    all_amr = list(set(amr_files + cwd_files))
    all_amr.sort()
    
    if all_amr:
        print(f'发现 {len(all_amr)} 个 .amr 文件:')
        for i, f in enumerate(all_amr, 1):
            size = os.path.getsize(f)
            print(f'  [{i}] {f}  ({size/1024/1024:.2f} MB)')
        print()
    
    print('请输入 .amr 文件路径（或输入编号选择上方文件）:')
    print('直接回车退出')
    print()
    
    user_input = input('> ').strip()
    
    if not user_input:
        return 0
    
    # 检查是否是编号
    if user_input.isdigit() and all_amr:
        idx = int(user_input) - 1
        if 0 <= idx < len(all_amr):
            input_file = all_amr[idx]
        else:
            print('编号无效')
            return 1
    else:
        # 去除引号
        user_input = user_input.strip('"').strip("'")
        input_file = user_input
    
    if not os.path.exists(input_file):
        print(f'文件不存在: {input_file}')
        input('按回车键退出...')
        return 1
    
    # 分析文件
    print()
    print('分析文件...')
    result = analyze_amr(input_file)
    
    print(f'\n--- 文件信息 ---')
    print(f'  名称:    {result["appName"]}')
    print(f'  appid:   {result["appid"]}')
    print(f'  版本:    {result["version"]}')
    print(f'  文件数:  {result["file_count"]}')
    if result['so_elf']:
        print(f'  .so 架构: {result["so_elf"]["bits"]} {result["so_elf"]["machine"]}')
    print(f'  完整性:  {"完整" if not result["truncated"] else "截断"}')
    
    if not result['can_port']:
        print(f'\n❌ 不可移植: {result["reason"]}')
        input('\n按回车键退出...')
        return 1
    
    print(f'\n✅ 可以移植')
    print()
    
    # 确认输出路径
    base, ext = os.path.splitext(input_file)
    default_out = base + '_cvi' + ext
    print(f'输出文件 (默认: {default_out}):')
    out_input = input('> ').strip()
    output_file = out_input if out_input else default_out
    
    print()
    print('开始移植...')
    print()
    
    def log(msg):
        print(f'  {msg}')
    
    def prog(pct, msg=''):
        if msg and pct % 10 == 0:
            print(f'[{pct:3d}%] {msg}')
    
    success, output_path, msg = port_amr(input_file, output_file, prog, log)
    
    print()
    if success:
        out_size = os.path.getsize(output_path)
        print(f'✅ 移植成功!')
        print(f'   输出: {output_path}')
        print(f'   大小: {out_size/1024/1024:.2f} MB')
    else:
        print(f'❌ 移植失败: {msg}')
    
    print()
    input('按回车键退出...')
    return 0 if success else 1


def main():
    args = sys.argv[1:]
    
    # 无参数时
    if len(args) == 0:
        # 先尝试 GUI
        try:
            import tkinter
            run_gui()
            return
        except (ImportError, Exception):
            # GUI 不可用，使用交互式 CLI
            try:
                sys.exit(run_interactive())
            except KeyboardInterrupt:
                print('\n已取消')
                return
            except Exception as e:
                print(f'错误: {e}')
                import traceback
                traceback.print_exc()
                input('按回车键退出...')
                return
    
    sys.exit(run_cli(args))


if __name__ == '__main__':
    main()
