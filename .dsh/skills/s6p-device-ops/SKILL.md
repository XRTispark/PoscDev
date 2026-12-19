---
name: s6p-device-ops
description: 操作与调试 S6P 词典笔：adb 认证、安装启动 miniapp、日志、captureFB 抓帧与 fb_to_png 解析，含 youdao_adb.py 子命令与常见坑。
---

# S6P 设备操作与调试

面向有道词典笔 **S6P（CVI cv182x / ARMv7 / Buildroot 2021.05-rc3）** 的实机操作手册。
依据：`docs/设备接入说明.md`、`docs/接力开发交接文档.md` §2.1/§3.6、`tools/device/youdao_adb.py`、`tools/device/fb_to_png.py`、`docs/browser-miniapp开发记录.md`。

## 设备事实（先看表，别按 Android 直觉操作）

| 项 | 值 |
|---|---|
| 机型 | 有道词典笔 S6P，CVI cv182x（Cvitek 1826），Cortex-A7，armv7l，NEON / VFPv4，无 AArch64 |
| 系统 | Buildroot 2021.05-rc3，内核 `Linux 4.19.164`；**不是 Android**，没有 `getprop`/`am`/`pm`/`curl` |
| 屏幕 | 物理 **260×640**，逻辑视口 **960×400**；无 canvas / WebGL / 音频 |
| 运行时 | QuickJS 2020-07-05；`$falcon` 与 `bridge` 由设备注入 |
| 运行时库 | `/oem/YoudaoDictPen/output/libs`（安装/启动都要 `LD_LIBRARY_PATH`） |
| 设备 QuickJS | `/usr/lib/libquickjs.so`（782,776 B，导出完整 QuickJS API，`libs/libquickjs_device.so` 为其副本），设备上**没有** qjsc 编译器 |
| 主应用 appid | `8001687764241341`（loli 系列）/ `...1342`（1.15+） |
| 存储 | `/` 707.7M **100% 只读**；`/userdata` 249.9M（30%）；`/userdisk` 25.3G（99%）；`/tmp` tmpfs 175M —— 临时文件都放 `/tmp` |
| 已装 loli | v2.0.89，appid `8001687764241341`，桥接库 10,366,516 B / md5 `dfe6c865…` |

## adb 连接与认证

- adb 路径：`E:\A DL\adb.exe`（Android Debug Bridge 1.0.41 / 35.0.2），**可用环境变量 `ADB_PATH` 覆盖**。
- 认证：首次使用或**设备每次重启后**必须 `adb shell auth`，出现 `password:` 提示时输入 **`125493`**，成功后回 `success`。认证后设备端记住，后续 `adb shell` 直接可用，且是 **root**（`adb shell id` → `uid=0(root)`）。
- 认证持久化：`/userdisk/adb_persist/boot.sh` → `touch /tmp/.adb_auth_verified`（YoudaoPenToolbox 遗留）。
- **`adb devices` 显示的是假型号**：`product:occam model:Nexus_4 device:mako`，占位符，别当真。
- 没设备/未认证的典型症状：`adb shell xxx` 返回 `login with ...` 或空输出 —— 不是命令错，是没认证。

```bash
# 手工认证
adb shell auth          # 出现 password: 时输入 125493

# 用封装脚本（先 devices 看序列号，再 auth / info；脚本会自动补认证）
python tools/device/youdao_adb.py devices
python tools/device/youdao_adb.py auth
python tools/device/youdao_adb.py info
```

| 环境变量 | 默认 | 说明 |
|---|---|---|
| `ADB_PATH` | `E:\A DL\adb.exe` | 找不到 adb 时脚本报 `找不到 adb: …（用 ADB_PATH 环境变量指定）` |
| `PEN_PASSWORD` | `125493` | 认证密码 |

```powershell
$env:ADB_PATH = 'C:\platform-tools\adb.exe'   # 换机器可选
$env:PEN_PASSWORD = '125493'
python tools/device/youdao_adb.py info
```

## youdao_adb.py 子命令

`python tools/device/youdao_adb.py <action> [args]`

| 命令 | 作用（实现） |
|---|---|
| `devices` | `adb devices -l` 列设备 |
| `auth` | 对唯一设备执行一次认证（Popen `adb -s serial shell auth`，写密码，查 `success`） |
| `sh "<命令>"` | 执行 shell 命令；先 `ensure()`（无设备→报错，未认证→自动认证） |
| `info` | 汇总：uname -a、/etc/os-release、/proc/cpuinfo、`df -h / /userdata /userdisk` |
| `ls [远程目录]` | `ls -l <dir>`，默认 `/` |
| `push <本地> <远程>` | `adb push`，超时 300 s |
| `pull <远程> <本地>` | `adb pull`，超时 300 s |
| `install <本地.amr>` | 推 `/tmp/tool_install.amr` → `LD_LIBRARY_PATH=… miniapp_cli install`，输出含 `success` 才算 0 |
| `apps` | `ls -1 /userdisk/secondary/miniapp/data/mini_app/pkg/` |
| `capture <本地.png>` | 调 `miniapp_cli capture /tmp/_cap.png` 再 pull（默认 `screen.png`） |

内部约定：`is_authenticated` 用 `adb -s serial shell echo __OK__` 判断（有 `__OK__` 且无 `login with`）；`ensure()` 自动补认证。

## miniapp_cli 常用子命令

设备端 `/usr/bin/miniapp_cli`（13,492 B）。安装/启动/卸载**都必须带 `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs`**：

```bash
# 安装（先 push 到 /tmp）
adb push out.amr /tmp/tool_install.amr
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"

# 卸载（已运行的应用不会重载，改包后必须 uninstall → install）
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli uninstall 8001687764241341"

# 启动：参数格式 <appid> <模块名>，不带 --（文档里 start <appId> --{page} 的写法不可靠）
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001687764241341"
```

其它子命令（`docs/设备接入说明.md` 实测列表）：`startService {appId} {service}`、`capture {path}`、`captureFB {path}`、`debugApp {appid}`、`debugService {appid}`、`memoryApp` / `memoryUsage` / `memoryUsageGC` / `dumpMemory`、`trimImageCache`、`beginMonkey` / `stopMonkey`。

## 安装与调试铁律

1. **安装必须设 `LD_LIBRARY_PATH`**，漏了装不上或报库错。
2. **`miniapp_cli start` 在应用已运行时不会重新加载**，必须 `uninstall` → `install` 再 `start`。
3. **`console.log` 不进日志，只有 `console.warn` / `console.error` 进**。调试打点一律用 warn/error。
4. 应用画面用 **`captureFB`** 抓；`miniapp_cli capture` 拍的是桌面/空白（有时彩噪雪花），不可作画面判据；`capture` 偶发挂死，用 `pkill -9 miniapp_cli` 收拾。
5. 息屏会中断测试：`echo 0 > /sys/devices/platform/a088000.cvifb/graphics/fb0/blank`。
6. 清日志用 `: > /userdata/applog/YD_PEN_APP.log`，**不能 `rm`**（删文件破坏轮转后就写不进去了）。
7. 抓屏解析整帧按 **170×560 / stride 688** 解析，不要用 `dd` 截 172×1120。

## 日志

- 路径：`/userdata/applog/YD_PEN_APP.log`
- 清空（保留文件）：

```bash
adb shell ": > /userdata/applog/YD_PEN_APP.log"
adb shell "tail -n 200 /userdata/applog/YD_PEN_APP.log"
adb shell "grep -n 'xxx' /userdata/applog/YD_PEN_APP.log | tail -50"
```

- 只看到 warn/error；排查时先清日志 → 复现 → tail/grep。
- 读长日志用 `adb shell "tail -n 200 …"` 或 pull 下来看，别整文件 `cat` 刷屏。

## 抓屏

### 方案 1：captureFB（应用画面）

```bash
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli captureFB /tmp/fb.png"
adb pull /tmp/fb.png .
```

- `captureFB` 直接产出 PNG（曾在 `work/dsh-fix/verify_visual.py` 里这样用）；若设备写的是原始帧数据，则走方案 2。
- 它不是永远可靠：`docs/笔上DSH-黑屏修复.md` 记录 `capture` 出彩噪雪花、`captureFB` 出竖屏监管信息页 —— 两者都不能单独用来判断「是否真的黑屏」，要结合日志与其它证据。
- 挂了先 `adb shell "pkill -9 miniapp_cli"`。

### 方案 2：直接读 framebuffer 再用 fb_to_png.py 解析

```bash
adb shell "cat /dev/fb0 > /tmp/s.raw"
adb pull /tmp/s.raw .
python tools/device/fb_to_png.py s.raw out.png        # 可选第 3 参数旋转 90 / 270
```

`tools/device/fb_to_png.py`（纯标准库，54 行）：

- 参数：`fb_to_png.py <raw> <out.png> [rot]`，`rot` 取 90 或 270。
- 几何：`W, H, STRIDE = 170, 560, 688`；bpp=32，BGRA（小端内存序 B,G,R,A；红在 bit16 起）。
- 数据不足 `688×560` 会补 0 并打印警告；输出末尾打印 `非零像素字节 xx.x%`，可粗判是否全黑。
- 不要用 `dd if=/dev/fb0 bs=… count=…` 截 172×1120 或其它尺寸，解析会错位。

## 排查流程（建议顺序）

1. `adb devices` 看是否有 `device`（型号是假的，只看状态）。
2. `python tools/device/youdao_adb.py info`（会自动认证；失败看 125493 与数据线）。
3. 确认 `/` 与 `/userdisk` 已满：包都放 `/tmp`（tmpfs 175M），大文件先清 `/tmp`。
4. 清日志 → `uninstall` → `install` → `start` → `captureFB` → `tail` 日志。
5. 画面不对：先换 `captureFB` / framebuffer 两种抓法交叉验证，再查日志里的 warn/error。

## 坑表

| 症状 | 原因 | 处理 |
|---|---|---|
| `adb shell` 返回 `login with …` / 空 | 未认证或设备重启过 | `adb shell auth` 输 `125493`，或 `python tools/device/youdao_adb.py auth` |
| `adb devices` 显示 Nexus_4 / mako | 占位符 | 忽略，别据此判断机型 |
| `miniapp_cli install` 失败 | 没带 `LD_LIBRARY_PATH` 或 cert 不过 | 补环境变量；核对 manifest cert（见 `cvi-amr-port`） |
| 改了包重启应用还是旧界面 | `start` 不重载 | `uninstall` → `install` → `start` |
| 日志里看不到调试信息 | `console.log` 不落盘 | 改 `console.warn/error` |
| 清日志后不写了 | 用 `rm` 删了日志文件 | 只能 `: > file` |
| `capture` 灰屏/雪花/挂死 | `capture` 拍桌面或异常 | 用 `captureFB` 或 `/dev/fb0`；挂了 `pkill -9 miniapp_cli` |
| 测试中屏幕黑了 | 自动息屏 | `echo 0 > /sys/devices/platform/a088000.cvifb/graphics/fb0/blank` |
| 抓屏图错位/花屏 | 尺寸按 172×1120 或其它 stride 解析 | 用 170×560 / stride 688 的 `fb_to_png.py` |
| `install` 报空间不足 | `/`、`/userdisk` 已满 | 用 `/tmp`，先清临时文件 |
| 命令不存在（getprop/am/curl） | Buildroot 不是 Android | 用 `/usr/bin/miniapp_cli` 与 `cat /etc/os-release` 等替代 |

## 模拟器（仅作静态取证）

`E:\A CODING\dictpen-vm` 有 QEMU 的 S6P（s6pro）全镜像模拟器，可启动看界面、做静态取证，但**不能替代真机**（无可用 TCP adb 等限制）；细节见技能 `dictpen-vm-s6pro`。需要真机行为（安装、运行、抓帧）一律以本文的真机流程为准。
