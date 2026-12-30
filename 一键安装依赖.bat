@echo off
chcp 936 >nul
setlocal
cd /d "%~dp0"

echo ============================================================
echo   银龄药盾 - 首次运行环境安装
echo ============================================================
echo.
echo   正在准备 Python 依赖，请勿关闭本窗口。
echo   需要联网下载，约 5-15 分钟（取决于网速）。
echo.

REM ---- 1. 选择 Python：优先使用包内自带的 ----
set PY=
if exist "runtime\python\python.exe" set PY=%CD%\runtime\python\python.exe

if not defined PY (
    where python >nul 2>&1 && set PY=python
)

if not defined PY (
    echo [错误] 没有找到 Python 解释器。
    echo.
    echo   正常情况下包内自带 runtime\python\python.exe。
    echo   若该目录缺失，请到 https://www.python.org/downloads/ 下载安装 Python 3.11，
    echo   安装时务必勾选 "Add Python to PATH"，然后重新运行本脚本。
    echo.
    pause
    exit /b 1
)

echo [1/3] 使用 Python: %PY%
"%PY%" --version
echo.

REM ---- 2. 创建虚拟环境 ----
if not exist "backend\.venv\Scripts\python.exe" (
    echo [2/3] 正在创建虚拟环境 backend\.venv ...
    "%PY%" -m venv "backend\.venv"
    if errorlevel 1 (
        echo.
        echo [错误] 虚拟环境创建失败。
        pause
        exit /b 1
    )
) else (
    echo [2/3] 虚拟环境已存在，跳过创建。
)
echo.

REM ---- 3. 安装依赖（失败则改用国内镜像重试）----
echo [3/3] 正在安装依赖，这一步最慢，请耐心等待 ...
echo.
"backend\.venv\Scripts\python.exe" -m pip install --upgrade pip -q
"backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"

if errorlevel 1 (
    echo.
    echo [提示] 直连安装失败，改用清华大学镜像重试 ...
    echo.
    "backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt" -i https://pypi.tuna.tsinghua.edu.cn/simple
)

if errorlevel 1 (
    echo.
    echo ============================================================
    echo   [错误] 依赖安装失败
    echo   请检查网络连接后，重新双击本脚本。
    echo ============================================================
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   安装完成！
echo   现在可以双击  app\银龄药盾.exe  启动程序。
echo ============================================================
echo.
pause
endlocal
