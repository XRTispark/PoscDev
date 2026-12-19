@echo off
rem omorashi.org 中转服务：Windows 一键启动
rem 需要和 relay.py / cookies.py / fetch.py / parse.py 在同一个文件夹
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1

set "PYCMD=python"
where py >nul 2>nul && set "PYCMD=py -3"

%PYCMD% -c "import websocket" >nul 2>nul
if errorlevel 1 (
  echo 缺少依赖 websocket-client，正在安装...
  %PYCMD% -m pip install websocket-client
  if errorlevel 1 (
    echo 安装失败，请手动执行: %PYCMD% -m pip install websocket-client
    pause
    exit /b 1
  )
)

%PYCMD% relay.py --port 3080 %*
set RC=%errorlevel%
if not %RC%==0 pause
endlocal & exit /b %RC%
