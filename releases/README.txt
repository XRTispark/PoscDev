此目录存放 .amr 安装包（二进制，被 .gitignore 排除），按包内 libjsapi_bridge.so 架构归类：

- x7p/  ELF 64-bit AArch64，X7P 原版
- cvi/  ELF 32-bit ARM，S6P 可用版（_cvi / _imefix 后缀）

新增包建议直接放到对应架构目录；用以下命令判断：
  python -c "import zipfile,struct;z=zipfile.ZipFile('x.amr');d=z.read('libs/libjsapi_bridge.so')[:64];print('32-bit ARM' if d[4]==1 else '64-bit')"
