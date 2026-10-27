@echo off
chcp 936 >nul
title 银龄药盾 - 前端构建
REM ============================================================
REM  银龄药盾 - 前端构建脚本
REM
REM  用途：把 frontend\src 的源码重新构建到 frontend\dist。
REM        改过前端源码后必须跑一次，页面才会更新。
REM
REM  用法：双击本文件，或在命令行执行 tools\build_frontend.bat
REM
REM  注意：本文件必须保存为 GBK/ANSI 编码，否则中文会乱码。
REM ============================================================

setlocal
set ROOT=%~dp0..\..
cd /d "%ROOT%\frontend"

echo.
echo ============================================================
echo   正在构建前端（产物输出到 frontend\dist）
echo ============================================================
echo.

call node node_modules\vite\bin\vite.js build
if errorlevel 1 (
  echo.
  echo [失败] 构建未成功。若报 esbuild 相关错误，先执行：
  echo        node tools\fetch_esbuild.js "frontend\node_modules\@esbuild\win32-x64\esbuild.exe"
  echo.
  pause
  exit /b 1
)

echo.
echo [完成] 产物已更新到 frontend\dist
echo        若网页仍显示旧内容，请重启 serve_dist.js 并在浏览器按 Ctrl+F5 强制刷新
echo.
pause
