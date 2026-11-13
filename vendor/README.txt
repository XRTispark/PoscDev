此目录存放可重新下载的工具链与上游源码（全部被 .gitignore 排除）

=== 本机已有 ===

quickjs-win64/            QuickJS 2020-07-05（qjs / qjsc / 静态库），Windows 版
quickjs-win64.zip         ^ 的压缩包
qjs_all.zip               QuickJS 全量包
arm-gcc-installer.exe     ARM 交叉编译器安装包（未使用）

=== 上游 penosext/miniapp（见 docs/upstream/） ===

penosext-miniapp/         上游仓库完整克隆（含 .git）
miniapp-upstream/         我抓取的源码快照（仅 _toolchains / _versioninfo 两个缓存目录）

penosext-toolchain/       ★ 交叉工具链 armv7-eabihf--glibc--stable-2018.11-1
    toolchain.tar.bz2         67.11 MB 原始包（完整）
    bin/ lib/ libexec/ ...    已解压，但仅供 WSL 使用

    重要：这是 Linux ELF 工具链，Windows 无法执行。
         且 Windows 解压破坏了 44 个符号链接（变成 0 字节文件）。
         必须在 WSL/Ubuntu 内重新解压 toolchain.tar.bz2 才能用。
         详见 ..\docs\工具链状态与使用办法.md

penosext-versioninfo/     ★ 设备依赖 S6PversionInfo.tar.gz（741 KB）
    extracted/include/curl/*.h       curl 头文件
    extracted/include/sqlite3/*.h    sqlite3 头文件
    extracted/lib/libcurl.so         设备真实库 363,844 B
    extracted/lib/libsqlite3.so      设备真实库 486,652 B

    这个跨平台可用，编译原生库必需。用法：把 extracted/ 内容合并进 jsapi/
    （CMakeLists 用 find_library 在 jsapi/lib 下查找这两个 .so）

=== 拉取命令（github.com 在本机被 hosts 屏蔽，走镜像）===

curl -L -o toolchain.tar.bz2 \
  https://ghproxy.net/https://github.com/penosext/Cloudpan/releases/download/toolchains/armv7-eabihf--glibc--stable-2018.11-1.tar.bz2

curl -L -o S6PversionInfo.tar.gz \
  https://ghproxy.net/https://github.com/penosext/Cloudpan/releases/download/PenS6Pro/S6PversionInfo.tar.gz
