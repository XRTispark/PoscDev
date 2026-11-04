S6P 词典笔 amr 编译器
========================

功能：把代码一键打包成词典笔可安装的 amr 文件。

启动：python compiler.py （需安装 Python 3，Windows 自带 tkinter）

支持的输入：
  1. falcon 项目目录（含 package.json + src/pages/index/index.vue）——直接编译
  2. 单个 .vue 页面文件 ——自动套用项目骨架后编译
  3. 单个 .js 文件 ——自动包装成页面，代码中需定义 function main()，
     运行结果（返回值）会显示在屏幕上
  4. .py / .cpp / .c / .java 文件 ——自动转译为 JavaScript 后打包成 amr

代码转译（py/cpp/java -> JS）支持范围：
  - 变量、算术/比较/逻辑运算、if/elif/else、for/while、函数、递归
  - 输出：print() / cout << / printf() / System.out.println()
  - Python 额外支持：range()、len()、list.append、字符串方法
  - 不支持的语法会报错并给出行号：import 库、class、指针、
    输入（cin/Scanner）、new、泛型、异常等（设备无这些运行时）

不支持的输入：
  go / rust / c# / php 等 —— 设备只内置 QuickJS（JavaScript）运行时，
  其他语言无法在词典笔上运行。

使用步骤：
  1. 填写代码文件/项目目录、游戏名称、appid、版本、输出目录
  2. 点「开始编译」→ 在输出目录得到 <名称>.<版本>.amr
  3. （可选）填设备序列号后点「安装到设备」→ adb 自动推送安装

falcon 开发要点（设备真实行为）：
  - 视口 960x400 逻辑像素，屏幕实际 260x640
  - 点击事件不冒泡：按钮必须同时在 div 和其 text 子元素上绑定 @click
  - 无 canvas / WebGL / 音频 API；只能显示 div / text / image 组件
  - 事件：@click；数据：data() + this.xxx 赋值自动更新界面
  - 图片资源放 src/assets/，vue 中 <image src="src/assets/xxx.png">
  - 不支持 wav 等非图片资源打包（会黑屏），不要 import 非图片文件
  - 调试日志：console.warn → 设备 /userdata/applog/YD_PEN_APP.log

工具依赖：
  - aiot-cli（npm 全局安装的构建器）
  - adb（platform-tools）
  - 设备安装：adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/x.amr"