@echo off
chcp 65001 >nul
title liuyao-server
echo ============================
echo  六爻排盘服务启动中...
echo ============================
cd /d "%~dp0"
echo 当前目录: %CD%
echo.
echo 浏览器打开后请访问: http://127.0.0.1:7860
echo 关闭本窗口即停止服务
echo ============================
echo.
"C:\Users\Administrator\.workbuddy\binaries\python\envs\liuyao\Scripts\python.exe" app.py
pause
