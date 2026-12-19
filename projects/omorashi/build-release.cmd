@echo off
rem omorashi.org 客户端：Windows 一键构建 release
rem   build-release.cmd            只构建并产出到 releases\apps
rem   build-release.cmd --install  构建后顺便用 adb 装到真机 S6P
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 build.py --release %*
) else (
  python build.py --release %*
)
set RC=%errorlevel%
if not %RC%==0 echo 构建失败，退出码 %RC%
endlocal & exit /b %RC%
