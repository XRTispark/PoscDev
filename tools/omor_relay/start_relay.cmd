@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYCMD=
where py >nul 2>nul && set PYCMD=py -3
if "%PYCMD%"=="" (where python >nul 2>nul && set PYCMD=python)
if "%PYCMD%"=="" (
  echo [ERROR] 未找到 Python 3，请先安装并勾选 Add python.exe to PATH
  pause
  exit /b 1
)
%PYCMD% -c "import websocket" >nul 2>nul
if errorlevel 1 (
  echo [INFO] 正在安装依赖 websocket-client ...
  %PYCMD% -m pip install websocket-client
)
%PYCMD% relay.py --port 3080 %*
if errorlevel 1 pause
