@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
    echo 请先安装依赖，再在软件中注册接收档案的账号。
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -B migrate_legacy.py
pause
