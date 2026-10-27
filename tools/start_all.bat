@echo off
chcp 936 >nul
title 银龄药盾 - 启动器
REM ============================================================
REM  银龄药盾 - 一键启动（后端 + 前端）
REM
REM  双击本文件即可。会打开两个窗口：
REM    [后端] http://localhost:8000   （API 文档 /docs）
REM    [前端] http://127.0.0.1:5174   ← 浏览器打开这个
REM
REM  关闭网站：把这两个窗口都关掉即可。
REM
REM  注意：本文件必须保存为 GBK/ANSI 编码，否则中文会乱码。
REM ============================================================

setlocal
set ROOT=%~dp0..\..

echo.
echo ============================================================
echo   银龄药盾 - 正在启动
echo ============================================================
echo.

REM --- 检查后端虚拟环境 ---
if not exist "%ROOT%\backend\.venv\Scripts\python.exe" (
  echo [错误] 找不到后端虚拟环境：
  echo        %ROOT%\backend\.venv\Scripts\python.exe
  echo        请先在 backend 目录执行：pip install -r requirements.txt
  echo.
  pause
  exit /b 1
)

REM --- 检查前端产物 ---
if not exist "%ROOT%\frontend\dist\index.html" (
  echo [错误] 找不到前端构建产物 frontend\dist\index.html
  echo        请先双击 tools\build_frontend.bat 构建前端
  echo.
  pause
  exit /b 1
)

echo [1/2] 启动后端（首次启动需加载知识库，约 10-60 秒）...
start "银龄药盾-后端" /D "%ROOT%\backend" cmd /k ".venv\Scripts\python.exe main.py"

echo       等待后端就绪 ...
set /a tries=0
:waitloop
timeout /t 2 /nobreak >nul
set /a tries+=1
curl -s -m 3 -o nul http://127.0.0.1:8000/api/health
if %errorlevel%==0 goto backend_ready
if %tries% lss 30 goto waitloop
echo.
echo [警告] 后端 60 秒内未就绪，仍然继续启动前端。
echo        请查看 "银龄药盾-后端" 窗口里的报错信息。
goto start_frontend

:backend_ready
echo       后端已就绪。

:start_frontend
echo [2/2] 启动前端静态服务器 ...
start "银龄药盾-前端" /D "%ROOT%" cmd /k "node frontend\serve_dist.js"

timeout /t 3 /nobreak >nul
echo.
echo ============================================================
echo   启动完成
echo ============================================================
echo.
echo   请在浏览器打开：  http://127.0.0.1:5174
echo.
echo   提示：
echo     - 两个黑窗口都不要关，关了网站就打不开
echo     - 页面显示旧内容时按 Ctrl+F5 强制刷新
echo.
start "" http://127.0.0.1:5174
echo   已尝试自动打开浏览器。
echo.
pause
