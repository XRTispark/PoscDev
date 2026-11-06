此目录存放原生库（二进制，被 .gitignore 排除）：

- installed_cvi_original.so   CVI 9.4MB 原版（模块名 RimeIme）  md5 0bc8ebefa1202e48df374217995d1a12
- installed_cvi_spell.so      CVI 9.4MB 修复版（模块名 Spell）  md5 55c1e593fa371ee4735d10facb917c56
- installed_cvi_v2089.so      ★ 从设备 loli v2.0.89 拉取的 10.3MB 新版库
                              md5 dfe6c865ef4614712eb0967125b4c722  (9,477,652 → 10,366,516 字节)
                              注册表仍是 RimeIme @0x513544，方法与 9.4MB 版一致（11 个）
- libquickjs_device.so        设备端 QuickJS

【重要】2026-11 从设备实测确认：
  官方 loli v2.0.89 配的就是这个 10.3MB 库，模块名依然只有 RimeIme、没有 Spell，
  而官方 JS 仍然 require("Spell")，所以「改库不改 JS」的结论对 10.3MB 版同样成立。
  用 cvi_ime_fix.py 修这个库前，先确认它的 RimeIme 偏移是否仍是 0x513544。

换机器后需自备这些文件，否则移植/重建类脚本无法运行。
