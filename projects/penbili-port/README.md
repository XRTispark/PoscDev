# PenBili 播放器移植 —— 执行记录与结论

> 执行时间：2026-11-06/07　设备：S6P（CVI cv182x / Buildroot / armv7l）
> 目标 appid：**`8002026091900005`**（= PenBili `8002026091900004` + 1，设备上原不存在，不覆盖任何应用）

## 一、已完成（全部实测通过）

| 步骤 | 结果 |
|---|---|
| 构建工具链 | `qjsc -c` 与 `ctypes + libquickjs.dll` 两条路都跑通 |
| 打包 | `.amr` 生成成功，2.66 MB，5 个条目，cert 全过 |
| **安装** | ✅ `install: {"appid": "8002026091900005", "ret": 0}` |
| 落盘 | `/userdisk/secondary/miniapp/data/mini_app/pkg/8002026091900005/b/` |
| **原生库加载** | ✅ 日志确认 `dynamic_load_jsapi .../b/libs/libjsapi_bridge_927555660.so` |
| 应用识别 | ✅ `home-index===topAppId===from 8001687764241341 change to 8002026091900005` |
| 版本校验 | ✅ `oldversion(1.0.0)` / `markUpToDate` |

**loli 的 10.3 MB `libjsapi_bridge.so` 能挂到新 appid 上并成功动态加载** —— 这是移植能成立的关键前提，已验证。

## 二、未突破的一步：JS 字节码格式

设备确实解析了我编译的字节码，报错为：

```
SyntaxError: invalid atom index (pos=4895)
TypeError: not a function
TypeError: cannot read property 'onShow' of undefined
```

### 格式对比

| | tag | 第 2 字段 | 布局 |
|---|---|---|---|
| 设备包（PenBili/loli） | `0x01` FUNCTION_BYTECODE | atom_count（如 39） | atom 表后接 **函数字节码** |
| `qjsc -c` 输出 | `0x02` MODULE | atom_count | atom 表后接 **import/export 表** |
| `ctypes JS_WriteObject(BYTECODE)` | `0x02` | atom_count | 同上 |

**根因**：`qjsc -c` 无论加不加 `-m`，产出的都是 MODULE 格式；而设备只接受
FUNCTION_BYTECODE。两者在 atom 表结束后的分支不同，**不是改一个 tag 字节就能换过去**（已实测：强改 tag 后报 `invalid atom index`）。

### 已验证无效的做法

| 尝试 | 结果 |
|---|---|
| `qjsc -c` 直接产出 | tag=0x02 ✗ |
| `qjsc -c -m` | tag=0x02 ✗ |
| `qjsc --script` | 该版本 qjsc 无此选项 ✗ |
| 强改首字节 0x02→0x01 | 报 `invalid atom index` ✗ |
| `JS_WriteObject(flags=0)` | 返回 NULL ✗ |
| `JS_WriteObject(flags=BYTECODE)` | 仍是 tag=0x02 ✗ |

### 下一步可试

1. **用 `JS_Eval` 的 `JS_EVAL_TYPE_GLOBAL` 得到函数对象后，调 `JS_WriteObject` 时不要求 BYTECODE**，
   而是让 QuickJS 以"对象图"模式写出——但该模式不写字节码，另有 flag 组合需摸索
2. **改用 `qjsc` 的完整模式**（`-e` 输出 main+bytecode），从中提取 `qjsc_...[]` 数组，
   该数组是**可执行入口的字节码**，可能 tag 不同
3. **直接对现成 `.js.bin` 做字节补丁**：以 PenBili 或 loli 的 `app.js.bin` 为模板，
   替换其中的字符串/常量来改逻辑（可行但极难维护）
4. **改走 QuickJS 交叉编译**：用设备同版本源码（2020-07-05）+ ARM 工具链，
   在设备侧或 Linux 侧调用 QuickJS 编译器直接产出 —— 这是最正统的路，
   仓库里 `arm-gcc-installer.exe` 与 `quickjs-win64` 已备

## 三、产物

| 文件 | 说明 |
|---|---|
| `releases/port/PenBili-player.1.0.0~1.0.5.amr` | 逐步迭代的实验包（均已成功安装） |
| `projects/penbili-port/` | 构建工程：`src/`（app.js / index_page.js / base_page_es5.js）、`build_amr.py`、`compile_bc.py` |

构建命令：

```bash
python projects/penbili-port/build_amr.py -v 1.0.6
```

## 四、重要收获

即使 JS 还没跑起来，本次已实测确认三件事，这决定了后续所有方案的边界：

1. **新 appid 可以合法安装**（`8002026091900005` 装上了，设备按 appid 隔离）
2. **loli 的 10.3 MB 库能挂到任意 appid 上加载**（不要求与 loli 同 appid）
3. **设备按 `libs/<name>_<hash>.so` 自动改名加载**，manifest 里写不带 hash 的名字即可

这三点让「PenBili 接口 + loli 播放器」的方案在**工程上**成立，只剩字节码这一道坎。
