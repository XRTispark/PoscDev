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
S6P 词典笔 amr 编译器工具
任意代码 -> 可运行的 amr 安装包（Windows GUI）
"""
import os
import re
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

import translators

APPID_DEFAULT = "8001793132491307"
AIOT_CLI_DEFAULT = r"C:\Users\Ispark\AppData\Roaming\TRAE SOLO CN\ModularData\ai-agent\vm\tools\node\aiot-cli.cmd"
ADB_DEFAULT = r"C:\platform-tools\adb.exe"
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TPL_DIR = os.path.join(BASE_DIR, "templates")

UNSUPPORTED = (".go", ".rs", ".cs", ".php", ".rb", ".pl", ".sh", ".bat", ".exe", ".dll", ".so")
TRANSLATABLE = tuple(sorted(translators.EXT_MAP.keys()))

INTRO_TEXT = """S6P 词典笔 amr 编译器 v1.1

━━━ 支持的代码类型 ━━━
1. falcon 项目目录（含 package.json + src/pages/index/index.vue）——直接编译
2. 单个 .vue 页面文件 ——自动套用项目骨架
3. 单个 .js 文件 ——自动包装（需定义 function main()）
4. .py / .cpp / .c / .java ——自动转译为 JS 后打包
   （支持：变量、运算、if/for/while、函数、print/cout/printf/System.out 输出）

━━━ 无法编译的库 / 功能 ━━━
· GUI/绘图库：pygame、tkinter、matplotlib、opencv（设备无绘图与事件循环）
· 音频库：pygame.mixer、playsound（设备无音频 API）
· 文件/网络：open()、requests、socket、os.system（设备无文件系统与网络）
· 语言特性：import 库、class、指针、lambda、异常、输入(cin/Scanner/input)

━━━ 注意事项 ━━━
1. 设备视口 960×400 逻辑像素（屏幕实际 260×640）
2. 点击事件不冒泡：按钮必须同时写在 div 与其 text 子元素上
3. 仅支持 div / text / image 组件，无 canvas / WebGL / 音频
4. 图片资源放 src/assets/，vue 中 <image src="src/assets/xxx.png">
5. 不支持 wav 等非图片资源打包（会导致黑屏），不要 import 非图片文件
6. 安装到设备会覆盖同 appid 的旧应用
7. 需要已安装：Python 3、aiot-cli（npm 全局）、adb（platform-tools）"""


def log(ui, msg):
    ui.log_area.insert(tk.END, msg + "\n")
    ui.log_area.see(tk.END)
    ui.update_idletasks()


def show_intro(parent):
    win = tk.Toplevel(parent)
    win.title("使用说明")
    win.geometry("720x560")
    win.transient(parent)
    win.grab_set()
    txt = scrolledtext.ScrolledText(win, wrap=tk.WORD, font=("Microsoft YaHei", 10))
    txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    txt.insert(tk.END, INTRO_TEXT)
    txt.config(state="disabled")
    btn = tk.Button(win, text="我知道了，开始使用", command=win.destroy,
                    bg="#4a90d9", fg="white", height=2, font=("Microsoft YaHei", 11))
    btn.pack(pady=8)


def run_cmd(ui, cmd, cwd):
    log(ui, ">> " + cmd)
    try:
        p = subprocess.Popen(cmd, cwd=cwd, shell=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in iter(p.stdout.readline, b""):
            try:
                log(ui, line.decode("utf-8", errors="replace").rstrip())
            except Exception:
                pass
        p.wait()
        return p.returncode
    except Exception as e:
        log(ui, "命令执行失败: %s" % e)
        return -1


def direct_build(ui, proj_dir, name, appid, version):
    """直接编译：不依赖 aiot-cli，手动编译 Vue + 打包 .amr"""
    import zipfile, json, hashlib

    def md5(data):
        return hashlib.md5(data).hexdigest()

    log(ui, "=== 直接编译模式（无需 aiot-cli）===")

    # 1. 查找并编译 .vue 文件
    vue_path = os.path.join(proj_dir, "src", "pages", "index", "index.vue")
    if not os.path.exists(vue_path):
        log(ui, "找不到 src/pages/index/index.vue")
        return None

    # 查找 vue-template-compiler
    compiler_paths = [
        os.path.join(proj_dir, "node_modules", "vue-template-compiler", "index.js"),
        r"projects/browser-miniapp\node_modules\vue-template-compiler\index.js",
    ]
    compiler_js = None
    for p in compiler_paths:
        if os.path.exists(p):
            compiler_js = p
            break
    if not compiler_js:
        log(ui, "找不到 vue-template-compiler，跳过 Vue 编译")
        # 尝试使用已编译的文件
        compiled_path = os.path.join(proj_dir, "dist", "index.compiled.js")
        if os.path.exists(compiled_path):
            with open(compiled_path, "r", encoding="utf-8") as f:
                compiled_js = f.read()
            log(ui, "使用已编译的 dist/index.compiled.js")
        else:
            log(ui, "无法编译 Vue 模板")
            return None
    else:
        log(ui, "使用 vue-template-compiler: %s" % compiler_js)
        # 用 Node.js 编译 .vue
        compile_script = '''
require(%r);
var fs = require('fs');
var compiler = require(%r);
var sfc = fs.readFileSync(%r, 'utf-8');
var parsed = compiler.parseComponent(sfc);
var templateContent = parsed.template ? parsed.template.content : '';
var scriptContent = parsed.script ? parsed.script.content : '';
var compiled = compiler.compile(templateContent);
var css = parsed.styles && parsed.styles.length > 0 ? parsed.styles.map(function(s){return s.content}).join('\\n') : '';
var output = scriptContent.replace('export default {', 'export default {\\n  _compiled: true,\\n');
// Replace render function
output = output.replace(/render\\(\\)\\s*\\{[\\s\\S]*?\\}/, 'render() {\\n    ' + compiled.render + '\\n  }');
// Add staticRenderFns if present
if (compiled.staticRenderFns && compiled.staticRenderFns.length > 0) {
    output = output.replace(/staticRenderFns\\s*:\\s*\\[\\]/, 'staticRenderFns: [' + compiled.staticRenderFns.map(function(f){return f.toString()}).join(',') + ']');
}
fs.writeFileSync(%r, output, 'utf-8');
if (css) fs.writeFileSync(%r, css, 'utf-8');
console.log('Vue compiled OK');
''' % (compiler_js, compiler_js, vue_path,
        os.path.join(proj_dir, 'dist', 'index.compiled.js'),
        os.path.join(proj_dir, 'dist', 'index.compiled.css'))

        compile_script_path = os.path.join(proj_dir, "_compile_vue.js")
        os.makedirs(os.path.dirname(compile_script_path), exist_ok=True)
        with open(compile_script_path, "w", encoding="utf-8") as f:
            f.write(compile_script)

        rc = run_cmd(ui, 'node "%s"' % compile_script_path, proj_dir)
        if rc != 0:
            log(ui, "Vue 编译失败，尝试使用已编译文件")
            compiled_path = os.path.join(proj_dir, "dist", "index.compiled.js")
            if os.path.exists(compiled_path):
                with open(compiled_path, "r", encoding="utf-8") as f:
                    compiled_js = f.read()
            else:
                log(ui, "无法编译 Vue")
                return None
        else:
            compiled_path = os.path.join(proj_dir, "dist", "index.compiled.js")
            with open(compiled_path, "r", encoding="utf-8") as f:
                compiled_js = f.read()

    log(ui, "Vue 组件编译完成 (%d 字节)" % len(compiled_js))

    # 2. 读取 base-page.js 和 app.js
    base_page_path = os.path.join(proj_dir, "src", "base-page.js")
    app_js_path = os.path.join(proj_dir, "src", "app.js")

    with open(base_page_path, "r", encoding="utf-8") as f:
        base_page_js = f.read()
    with open(app_js_path, "r", encoding="utf-8") as f:
        app_js = f.read()

    # 3. 查找图标
    icon_candidates = [
        os.path.join(proj_dir, "icon.png"),
        os.path.join(proj_dir, "src", "assets", "icon.png"),
        os.path.join(proj_dir, "ios_icon.png"),
    ]
    icon_path = None
    for p in icon_candidates:
        if os.path.exists(p):
            icon_path = p
            break
    if not icon_path:
        log(ui, "找不到图标文件，使用空图标")
        icon_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82'
    else:
        with open(icon_path, "rb") as f:
            icon_data = f.read()
    log(ui, "图标: %s (%d 字节)" % (icon_path, len(icon_data)))

    # 4. 查找 libjsapi_bridge.so（从现有 .amr 提取）
    so_data = None
    search_dirs = [
        os.path.dirname(proj_dir),
        r"..\..",
    ]
    for search_dir in search_dirs:
        if not os.path.exists(search_dir):
            continue
        for fname in os.listdir(search_dir):
            if fname.endswith(".amr"):
                amr_path = os.path.join(search_dir, fname)
                try:
                    with zipfile.ZipFile(amr_path, "r") as z:
                        so_data = z.read("libs/libjsapi_bridge.so")
                    log(ui, "从 %s 提取 libjsapi_bridge.so (%d 字节)" % (fname, len(so_data)))
                    break
                except Exception:
                    continue
        if so_data:
            break
    if not so_data:
        log(ui, "找不到 libjsapi_bridge.so")
        return None

    # 5. 组合 bundle (app.js.bin)
    bundle = """// ===== falcon-ui single bundle (direct build) =====

// ===== BasePage =====
"""
    bundle += base_page_js
    bundle += """

// ===== Page component (compiled from .vue) =====
"""
    index_component_js = compiled_js.replace("export default {", "var __indexComponent = {")
    bundle += index_component_js
    bundle += """

// ===== Module loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }
};

globalThis.__loadModuleDefault = function(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
};

// ===== App class =====
"""
    # Convert app.js: replace import and export
    app_js_modified = app_js.replace("import { BasePage } from './base-page.js'", "// BasePage already defined above")
    app_js_modified = app_js_modified.replace("export default App", "globalThis.__app = App;")
    bundle += app_js_modified
    bundle += "\n"

    bundle_bytes = bundle.encode("utf-8")
    log(ui, "Bundle (app.js.bin): %d 字节" % len(bundle_bytes))

    # 6. 生成 manifest.json
    manifest = {
        "appName": name,
        "version": version,
        "appid": appid,
        "icon": "ios_icon.png",
        "quickjs": {
            "version": "20200705",
            "bigNum": False
        },
        "cert": {
            "app.js.bin": {
                "size": len(bundle_bytes),
                "md5": md5(bundle_bytes)
            },
            "ios_icon.png": {
                "size": len(icon_data),
                "md5": md5(icon_data)
            },
            "libs/libjsapi_bridge.so": {
                "size": len(so_data),
                "md5": md5(so_data)
            }
        }
    }
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
    log(ui, "manifest.json: %d 字节" % len(manifest_bytes))

    # 7. 打包 .amr
    final_name = "%s.%s.amr" % (name, version)
    final = os.path.join(ui.var_out.get(), final_name)
    os.makedirs(ui.var_out.get(), exist_ok=True)

    with zipfile.ZipFile(final, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("app.js.bin", bundle_bytes)
        z.writestr("ios_icon.png", icon_data)
        z.writestr("libs/libjsapi_bridge.so", so_data)
        z.writestr("manifest.json", manifest_bytes)

    log(ui, "完成: %s (%d 字节)" % (final, os.path.getsize(final)))
    return final


def build_project(ui, src_dir, dst_dir, name, appid, version):
    if os.path.exists(dst_dir):
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)
    pj = os.path.join(dst_dir, "package.json")
    if os.path.exists(pj):
        with open(pj, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace("__NAME__", name).replace("__APPID__", appid).replace("__VERSION__", version)
        with open(pj, "w", encoding="utf-8", newline="\n") as f:
            f.write(t)
    log(ui, "工作目录: %s" % dst_dir)

    # 尝试 aiot-cli，失败则使用直接编译
    rc = run_cmd(ui, '"%s" -p' % ui.var_aiot.get(), dst_dir)
    out_amr = os.path.join(dst_dir, "%s.%s.amr" % (appid, version))
    if rc != 0 or not os.path.exists(out_amr):
        cands = [f for f in os.listdir(dst_dir) if f.endswith(".amr")] if os.path.exists(dst_dir) else []
        if cands:
            out_amr = os.path.join(dst_dir, cands[0])
        else:
            log(ui, "aiot-cli 不可用，切换到直接编译模式")
            return direct_build(ui, dst_dir, name, appid, version)

    final_name = "%s.%s.amr" % (name, version)
    final = os.path.join(ui.var_out.get(), final_name)
    shutil.copy2(out_amr, final)
    log(ui, "完成: %s (%d 字节)" % (final, os.path.getsize(final)))
    return final


def prepare_js(ui, js_text, label):
    proj = os.path.join(ui.var_out.get(), "_work_%s" % label)
    if os.path.exists(proj):
        shutil.rmtree(proj)
    shutil.copytree(TPL_DIR, proj)
    vue_path = os.path.join(proj, "src", "pages", "index", "index.vue")
    with open(vue_path, "r", encoding="utf-8") as f:
        tpl = f.read()
    tpl = tpl.replace("__USER_JS__", js_text)
    with open(vue_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(tpl)
    return proj


def prepare_js_project(ui, js_path):
    with open(js_path, "r", encoding="utf-8", errors="replace") as f:
        js = f.read()
    log(ui, "已生成 JS 包装页面（代码需定义 function main()）")
    return prepare_js(ui, js, os.path.splitext(os.path.basename(js_path))[0])


def prepare_vue_project(ui, vue_path):
    proj = os.path.join(ui.var_out.get(), "_work_%s" % os.path.splitext(os.path.basename(vue_path))[0])
    if os.path.exists(proj):
        shutil.rmtree(proj)
    shutil.copytree(TPL_DIR, proj)
    shutil.copy2(vue_path, os.path.join(proj, "src", "pages", "index", "index.vue"))
    log(ui, "已生成 Vue 项目骨架")
    return proj


def compile_action(ui):
    src = ui.var_input.get().strip()
    name = ui.var_name.get().strip()
    if not src:
        messagebox.showwarning("提示", "请先选择代码文件或项目目录")
        return
    if not os.path.exists(src):
        messagebox.showwarning("提示", "路径不存在: %s" % src)
        return
    if not name:
        name = os.path.splitext(os.path.basename(src))[0]
        ui.var_name.set(name)
    version = ui.var_ver.get().strip() or "1.0.0"
    appid = ui.var_appid.get().strip() or APPID_DEFAULT
    out_dir = ui.var_out.get().strip()
    if not out_dir:
        messagebox.showwarning("提示", "请选择输出目录")
        return
    os.makedirs(out_dir, exist_ok=True)

    ext = os.path.splitext(src)[1].lower()
    try:
        if os.path.isdir(src):
            if not os.path.exists(os.path.join(src, "package.json")):
                messagebox.showerror("错误", "项目目录缺少 package.json，无法编译")
                return
            proj = src
        elif ext == ".vue":
            proj = prepare_vue_project(ui, src)
        elif ext == ".js":
            proj = prepare_js_project(ui, src)
        elif ext in TRANSLATABLE:
            log(ui, "正在转译 %s 代码..." % translators.EXT_MAP[ext][0])
            js, errs, warns = translators.translate_file(src)
            if errs:
                messagebox.showerror(
                    "转译失败",
                    "无法将该代码转译为设备可运行的 JavaScript：\n\n%s\n\n"
                    "说明：设备只支持 JS 运行时。可转译的语法：变量、运算、\n"
                    "if/for/while、函数、print/cout/System.out 输出。\n"
                    "不支持的语法：库、类、指针、输入等。" % "\n".join(errs[:20]))
                return
            proj = prepare_js(ui, js, os.path.splitext(os.path.basename(src))[0])
            log(ui, "转译成功，已生成包装页面")
        elif ext in UNSUPPORTED:
            messagebox.showerror(
                "无法编译",
                "设备运行环境只支持 JavaScript（QuickJS）。\n\n"
                "%s 代码无法在词典笔上原生运行。\n\n"
                "替代方案：\n"
                "1. 用 JS 重写逻辑（界面用 falcon 的 div/text/image 组件）\n"
                "2. 参考模板 templates/src/pages/index/index.vue\n"
                "3. 或直接提供完整 falcon 项目目录（含 package.json）" % ext)
            return
        else:
            messagebox.showerror("无法编译", "不支持的格式: %s" % ext)
            return

        log(ui, "=== 开始编译 %s ===" % name)
        final = build_project(ui, proj, os.path.join(out_dir, "_work_build"), name, appid, version)
        if final:
            ui.last_amr = final
            messagebox.showinfo("完成", "编译成功:\n%s" % final)
    except Exception as e:
        import traceback
        log(ui, traceback.format_exc())
        messagebox.showerror("错误", str(e))


def install_action(ui):
    amr = getattr(ui, "last_amr", None)
    if not amr or not os.path.exists(amr):
        messagebox.showwarning("提示", "请先编译出 amr，或选择已存在的 amr 文件")
        return
    adb = ui.var_adb.get().strip() or ADB_DEFAULT
    dev = ui.var_dev.get().strip()
    target = "/tmp/tool_install.amr"
    log(ui, "=== 安装到设备 ===")
    rc = run_cmd(ui, '"%s" %s push "%s" %s' % (adb, dev, amr, target), os.path.dirname(amr))
    if rc != 0:
        messagebox.showerror("安装失败", "adb push 失败（请确认设备已连接）")
        return
    rc = run_cmd(ui, '"%s" %s shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install %s"' % (adb, dev, target), os.path.dirname(amr))
    if rc != 0:
        messagebox.showerror("安装失败", "miniapp_cli install 失败")
        return
    messagebox.showinfo("完成", "安装成功")


class App(tk.Tk):
    def __init__(self):
        tk.Tk.__init__(self)
        self.title("S6P 词典笔 amr 编译器")
        self.geometry("760x640")
        self.last_amr = None

        self.var_input = tk.StringVar(value=r"projects/browser-miniapp")
        self.var_name = tk.StringVar(value="浏览器")
        self.var_appid = tk.StringVar(value=APPID_DEFAULT)
        self.var_ver = tk.StringVar(value="1.0.0")
        self.var_out = tk.StringVar(value=r"projects/browser-miniapp")
        self.var_aiot = tk.StringVar(value=AIOT_CLI_DEFAULT)
        self.var_adb = tk.StringVar(value=ADB_DEFAULT)
        self.var_dev = tk.StringVar()

        f = tk.Frame(self, padx=10, pady=8)
        f.pack(fill=tk.X)
        tk.Label(f, text="代码文件 / 项目目录:").grid(row=0, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_input, width=60).grid(row=0, column=1, sticky="we")
        tk.Button(f, text="浏览", command=self.browse_input).grid(row=0, column=2)
        tk.Label(f, text="amr 名称:").grid(row=1, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_name, width=40).grid(row=1, column=1, sticky="w")
        tk.Label(f, text="appid:").grid(row=2, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_appid, width=40).grid(row=2, column=1, sticky="w")
        tk.Label(f, text="版本:").grid(row=3, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_ver, width=40).grid(row=3, column=1, sticky="w")
        tk.Label(f, text="输出目录:").grid(row=4, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_out, width=50).grid(row=4, column=1, sticky="we")
        tk.Button(f, text="浏览", command=self.browse_out).grid(row=4, column=2)
        tk.Label(f, text="aiot-cli 路径:").grid(row=5, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_aiot, width=50).grid(row=5, column=1, sticky="we")
        tk.Label(f, text="adb 路径:").grid(row=6, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_adb, width=50).grid(row=6, column=1, sticky="we")
        tk.Label(f, text="设备序列号(可选):").grid(row=7, column=0, sticky="w")
        tk.Entry(f, textvariable=self.var_dev, width=50).grid(row=7, column=1, sticky="we")
        f.columnconfigure(1, weight=1)

        btns = tk.Frame(self, padx=10, pady=6)
        btns.pack(fill=tk.X)
        tk.Button(btns, text="开始编译", command=lambda: compile_action(self),
                  bg="#4a90d9", fg="white", height=2).pack(side=tk.LEFT, padx=6)
        tk.Button(btns, text="安装到设备", command=lambda: install_action(self),
                  bg="#5cb85c", fg="white", height=2).pack(side=tk.LEFT, padx=6)
        tk.Button(btns, text="清空日志", command=lambda: self.log_area.delete("1.0", tk.END)).pack(side=tk.LEFT, padx=6)

        self.log_area = scrolledtext.ScrolledText(self, height=20, state="normal")
        self.log_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        hint = ("支持：\n"
                "1. falcon 项目目录（含 package.json + src/pages/index/index.vue）\n"
                "2. 单个 .vue 页面文件（自动套用项目骨架）\n"
                "3. 单个 .js 文件（自动包装，代码中需定义 function main()）\n"
                "4. .py / .cpp / .c / .java 文件（自动转译为 JS 后打包，仅支持纯算法逻辑：\n"
                "   变量、运算、if/for/while、函数、print/cout/System.out 输出）\n"
                "不支持：go/rust/c#/php 等；GUI、库、指针、输入类代码\n"
                "提示：点击按钮=点击屏幕，事件绑定需同时写在 div 和其 text 子元素上（falcon 不冒泡）")
        tk.Label(self, text=hint, justify="left", fg="#666666", padx=10).pack(fill=tk.X)

        # self.after(100, lambda: show_intro(self))

    def browse_input(self):
        p = filedialog.askopenfilename(filetypes=[("所有文件", "*.*")])
        if p:
            self.var_input.set(p)

    def browse_out(self):
        d = filedialog.askdirectory()
        if d:
            self.var_out.set(d)


if __name__ == "__main__":
    App().mainloop()