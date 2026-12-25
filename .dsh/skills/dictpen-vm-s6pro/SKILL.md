---
name: dictpen-vm-s6pro
description: 启动与操作 dictpen-vm 的 S6P（s6pro）QEMU 虚拟机：bootstrap/镜像下载、dpctl up/wait/screenshot/tap/sh、快照、端口与常见坑。用户要求启动 S6P 模拟器、跑固件 VM 或云端无窗口联调时使用。
---

# S6P（s6pro）词典笔虚拟机

适用：用 [dictpen-vm](https://github.com/penosext/dictpen-vm) 跑有道 S6P 固件（包名 `s6pro`，设备代号 CoCo-1826 / Cvitek CV1826 / 32 位 armhf 用户态跑在 arm64 内核 COMPAT 层 / 只读 ext4 rootfs）。

> 定位：模拟器用于 UI 联调、静态取证、安装/启动 miniapp、看日志。**不能替代真机**（无 NMT/OCR、无真实传感器、性能为 TCG 软件模拟）。真机操作走技能 `s6p-device-ops`，miniapp 开发走 `s6p-miniapp-dev`。

仓库约定：`dictpen-vm/` 是外部克隆（约 24 GB，`.gitignore` 排除，不入库）。本文命令默认在 dictpen-vm 根目录执行。

---

## 1. 一次性准备

```bash
git clone https://github.com/penosext/dictpen-vm.git
cd dictpen-vm

python scripts/bootstrap.py --check          # 只检查缺什么
python scripts/bootstrap.py                   # 拉依赖（便携 QEMU/内核/initramfs/ssh key 等）
python scripts/bootstrap.py --only firmware-s6pro   # 只下 S6P 镜像
python scripts/dpctl.py packs s6pro          # 列明细 + 逐文件核对 MD5
```

- 环境：Windows 10/11 + Python 3.11+（vmgui 需 PySide6，建议 Python 3.13）；Linux 云端可用系统 `qemu-system-aarch64`（见 §3）。
- 磁盘约 6 GB（工具链 3 GB + 镜像 1.6 GB + 状态盘 0.5–8 GB）。
- Windows 无 WHPX 加速，纯 TCG；**冷启动到桌面约 2 分钟（云端更慢，见 §3）**。

### S6P 镜像（`packs/s6pro/images/`）

| 文件 | 大小 | MD5 |
|---|---|---|
| `S6-1-pro-ro-system_b.img` | 1,610,612,736 B | `6e3b2107e37be3dbccc203ac79cb0f33` |
| `S6-1-pro-ro-boot_b.img` | 16,777,216 B | `3f85a6da16fd0ec8a1afb67a5436f264` |

- 来源：<https://github.com/lbdl0030/dictpen-rootfs/releases/tag/S6pro>（资产名同名）。
- 国内/云端加速：`https://ghfast.top/https://github.com/lbdl0030/dictpen-rootfs/releases/download/S6pro/<文件名>`。
- `bootstrap.py` 默认 32 线 Range 下载、断点续传，`DICTPEN_DL_THREADS=8` 可降并发；`DICTPEN_MANIFEST=/path/to/mirror.toml` 可指定只含 s6pro、走加速域的自定义清单（格式见 `deps/manifest.toml` 的 `firmware-s6pro` 条目）。
- 启动前 `dpctl up` 会硬校验 `[checks]` MD5，不符直接拒绝启动。

---

## 2. Windows / 有窗口：标准启动

```bat
python scripts\dpctl.py up --pack s6pro            :: 默认 vmgui 窗口；首次开机先格式化状态盘
python scripts\dpctl.py wait --adb                 :: 等 shell/adb 就绪（可加 --timeout 300）
python scripts\dpctl.py screenshot --out vm\shots\s6pro.png --zoom 2
python scripts\dpctl.py tap 110 130                :: 笔屏物理坐标，s6pro 为 640x260
python scripts\dpctl.py sh -c "ps | grep miniapp"
python scripts\dpctl.py put a.amr /tmp/a.amr
python scripts\dpctl.py get /userdata/applog/YD_PEN_APP.log .
python scripts\dpctl.py status
python scripts\dpctl.py down
```

`up` 常用开关：

| 开关 | 作用 |
|---|---|
| `--display vmgui` | 默认。QEMU `-display none`，画面/输入走 QMP |
| `--display gtk` | QEMU 自带窗口（vmgui 不可用自动回退） |
| `--display none` / `--headless` | 无窗口，配合 `screenshot`/`tap` |
| `--fresh` | 删除该包状态盘，下次开机重新格式化 |
| `--rescue` | 救援：不启动笔 UI，串口直接给 root shell，修坏 `/userdata` |
| `--no-license` | 不写开发凭证，停在激活页观察激活流程 |
| `--fast` | 从快照秒级恢复（无音频，见 §5） |
| `--no-audio` / `--no-scan` | 云端常用：关声卡/关扫描，更稳更快 |

也可用图形控制台：`vm-console.cmd`（或 `python scripts\dpctl.py console`）。控制台工具条含启动/快速启动/保存快照/关机/截图/返回/Home/音量等。

---

## 3. Linux / 云端无窗口：后台长驻启动

云端无 GUI、非交互 shell，必须用系统 QEMU，并把进程留在后台：

```bash
# 依赖（Debian/Ubuntu 例）
sudo apt-get install -y qemu-system-arm python3

# 后台长驻启动（run_in_background=true）；&& exec sleep 100000 防止工具壳退出杀掉子进程
python3 scripts/dpctl.py up --pack s6pro --display none --no-scan --no-audio && exec sleep 100000
```

- `dpctl up` 会 fork 后很快返回；直接在前台调用会因 shell 退出导致 QEMU 被回收 → 必须加 `&& exec sleep 100000` 并后台运行。
- TCG 冷启动很慢：**可能 6–8 分钟**才出现桌面。不要过早判死，用下面判据轮询：
  - `python3 scripts/dpctl.py screenshot --out vm/shot.png`（约 400 字节 = 还没画出来；几十 KB = 有画面）；
  - `python3 scripts/dpctl.py sh -c "ps | grep miniapp"`；
  - 日志 `/userdata/applog/YD_PEN_APP.log` 出现启动记录。
- `dpctl sh` 在 TCG 满载时可能超时，可加重试或 `--timeout`；`dpctl sh` 只回 stdout，stderr（ssh 警告等）会被吞。
- 无窗口下 `tap` 可用（QMP 未被 vmgui 占用）；`screenshot` 走 HMP 4445，与 QMP 无关。若 `screenshot` 异常，可读 QEMU HMP `127.0.0.1:4445` 发 `screendump /tmp/x.ppm` 再转 PNG。
- guest 访问宿主用 `10.0.2.2`（联调本地 relay/HTTP 服务）。
- guest 空闲会自动关机；断了重新 `up`。状态盘损坏时：备份 `vm/state-s6pro.img` → `dpctl up --fresh --pack s6pro`（全新盘首次启动会初始化并装预设包，较慢）。

---

## 4. 端口与通道

| 用途 | 宿主 | 客机 |
|---|---|---|
| SSH | 127.0.0.1:2222 | 22 |
| ADB | 127.0.0.1:15037 | 5555 |
| 串口控制台 | 127.0.0.1:4444 | — |
| QEMU HMP（截图） | 127.0.0.1:4445 | — |
| QMP（vmgui / tap） | 127.0.0.1:4446 | — |
| 蓝牙 HCI | 127.0.0.1:4447 | /dev/ttyAMA1 |

- s6pro 原生 rootfs **无 dropbear**：`dpctl sh/put/get` 走 adb（框架 `fixup.sh` 装 `S00adbd`）或回落串口，**不要依赖裸 `ssh 127.0.0.1:2222`**；以 `dpctl status` 实际显示为准。
- QMP 只服务一个客户端：vmgui 在前台时 `dpctl tap` 会连不上（`screenshot` 不受影响）。要 tap 就 `--display none` 启动或先关 vmgui。
- `dpctl adb shell` / `dpctl adb logcat` 透传 adb 子命令，会自动拉起 guest adbd 并 connect。

---

## 5. 快照（快速启动）

```bat
python scripts\dpctl.py down
python scripts\dpctl.py fast save --pack s6pro     :: 关机后保存首页快照，约 1.5–2 分钟，无音频
python scripts\dpctl.py up --fast --pack s6pro     :: 秒级恢复
```

- 快照运行期间的改动（装包、改配置）**恢复时丢弃**；要保留用普通状态盘。
- 快照**不含 usb-audio**，要声音必须普通冷启动。
- 保存快照前必须先关机。

---

## 6. 持久化

- 每包一份状态盘 `vm/state-s6pro.img`（S6P 默认 8 GiB，`[state].size_mb`），保存 `/` overlay upper 与 `/userdata`、`/userdisk`，重启保留。
- 容量只在创建状态盘时生效；扩容后要删旧盘或 `up --fresh`。
- 状态盘不可用会退化内存盘（能开机但改动不保留），看串口日志 `vm/serial.log` 是否有 `### state: ext4 mounted ###` / `### overlay: persistent upper ###`。
- 临时文件一律放客机 `/tmp`（tmpfs）；`/userdisk/corefile` 由框架 janitor 自动裁到最新 500 个。

---

## 7. S6P 专属事实（排障先看）

| 项 | 值 / 说明 |
|---|---|
| 逻辑屏 | **横屏 640×260**（不是厂商 cfg 的 260×640）：`pack.toml` `xres=640 yres=260`，`cfg_overlay` 同时改 `width=640/height=260/direction=0`；虚拟屏=app fb=UI 版式三者一致才上屏 |
| 触摸 | 通过 virtio-tablet `BTN_LEFT` → `fixup` 把事件节点链到 cfg 的 tp 路径；`dpctl tap x y` 用 640×260 物理坐标 |
| 声音 | `[audio].cards = 4`（mic=card1、speaker=card2、数字耳机=card3）；只挂 2 卡应用内无声；`audio-check` 通过不等于应用内出声 |
| 设置版本 | 必须钉 **2.1.1**（`/etc/miniapp/resources/presetpkgs/8080272425914438.amr`）。被联网升级到 2.1.6 后「设置→关于」整屏黑：`miniapp_cli install /etc/miniapp/resources/presetpkgs/8080272425914438.amr` 降回 |
| 设置入口 | 桌面**没有**「设置」卡片（`addDesktop` 无 plum 键），入口是下拉菜单的齿轮 |
| 存储页 | 由 `libvmstorage-armhf.so` shim 跟随状态盘；shim 必须放 `/usr/lib/vmstorage/`，不能放 `/usr/lib` 顶层 |
| NMT / OCR | 本地词典缺失、OCR 栈桩化，不可用；词典在线功能正常 |
| 实体键 | Home 码 139；无音量键 |
| 热点 | 虚拟热点 `Youdao-VM`（wlan1），可扫描关联 |
| 电池 | `S00battery` 假电量 80%，防低电量自动关机 |
| 激活 | 默认写开发凭证跳过激活；`--no-license` 停在激活页 |
| adb | `S00adbd` TCP 5555，宿主映射 15037；root |

---

## 8. 坑表

| 现象 | 原因 | 处理 |
|---|---|---|
| 启动后命令返回但 VM 很快消失 | 工具壳退出杀掉 `up` fork 的子进程 | 后台长驻：`dpctl up ... && exec sleep 100000`（`run_in_background=true`） |
| 等了很久仍黑屏 | TCG 冷启动慢（云端 6–8 分钟） | 按 §3 判据轮询；截图约 400 字节是没画出来，不是挂了 |
| 全黑且截图 ~400 字节 | miniapp 没起来 / 反复重启 | 查 `ps | grep miniapp`、`/userdata/applog/YD_PEN_APP.log` 的 `could not load module` / `launchApp fail` |
| 画面被转 90° / 只画左半截 | fb 尺寸 ≠ cfg 的 screen 尺寸或 direction 非 0 | 确认 `pack.toml` 640×260 与 `cfg_overlay` 生效（串口搜 `cfg.json: applied`） |
| 截图正常但 `tap` 失败 | vmgui 占着 QMP 4446 | 用 `--display none` 启动或先关窗口 |
| `reboot -f` / `kill -9 miniapp.real` 后框架卡死或崩溃循环 | miniapp 框架被强杀 | 优先 `dpctl down --force`；必要时备份状态盘后 `up --fresh` |
| `--audio` 后不稳 | 云端音频后端问题 | 云端统一 `--no-audio` |
| 开机一分钟自动关机 | 电量伪造没生效 | `dpctl sh -c "cat /sys/class/power_supply/battery/capacity"` 应为 80 |
| 点击没反应 | `/userdisk/corefile` 堆满或状态盘满 | `--rescue` 进串口删 `/userdisk/corefile/*` |
| 改完重启丢了 | 状态盘没挂上，回落内存盘 | 看 `vm/serial.log` 的 `state:`/`overlay:` 行；`--fresh` 重建 |
| Windows 内核 panic `Attempted to kill init!` | 脚本被转成 CRLF | 用 `.gitattributes` 保护的仓库；别用加 CR 的编辑器改脚本 |
| Git-Bash 下 `dpctl put x /tmp/x` 找不到 | MSYS 路径转换把 `/tmp/` 换成 Windows Temp | 目标写 `//tmp/x` |
| 裸 ssh 报 `UNPROTECTED PRIVATE KEY` / `NUL` known_hosts | 私钥权限 / 旧版脚本 | 重跑 `bootstrap.py --only ssh-key`；框架已统一用 `vm/known_hosts_devvm` |
| 设置→关于黑屏 | 设置包升到 2.1.6 | 重装本机预设 2.1.1（见 §7） |
| 装/跑真实帖子页卡死 ANR | miniapp 渲染 emoji/特殊符号 | 客户端侧过滤/替换，见 `omorashi-relay` 与项目记录 |
| 打开新窗口后 `tap` 失效 | 见 QMP 占用 | 同上 |

---

## 9. 验收检查清单

1. `python scripts/dpctl.py packs s6pro`：两镜像 MD5 均通过。
2. `dpctl status`：VM 运行、包为 `s6pro`、状态盘存在。
3. `dpctl screenshot --out vm/shots/check.png --zoom 2`：桌面三张卡（查词翻译 / 语音助手 / 有道随身听）完整正立，640×260。
4. `dpctl tap 110 130` 后截图：能进入「规范扫描」/查词翻译页，坐标命中正确。
5. `dpctl sh -c "uname -a; cat /etc/version"`：返回 guest 信息；adb 通道正常。
6. `dpctl down` → `dpctl status`：已停，端口释放。

## 10. 关联技能

- `s6p-device-ops`：真机 adb 认证、miniapp 安装启动、日志与抓帧。
- `s6p-miniapp-dev` / `s6p-miniapp-build`：S6P miniapp 框架契约与构建打包。
- `omorashi-relay`：联调所需的宿主 relay 与客户端。
