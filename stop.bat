@echo off
chcp 65001 >nul
echo ============================
echo  正在停止六爻排盘服务...
echo ============================
echo.

:: 方式1：按窗口标题杀
taskkill /FI "WINDOWTITLE eq liuyao-server" /T /F >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] 已关闭 liuyao-server 窗口（含进程树）
    goto :done
)

:: 方式2：按 7860 端口杀
echo [尝试] 未找到对应窗口，尝试按端口 7860 查找...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :7860') do (
    echo [OK] 正在终止 PID=%%a ...
    taskkill /PID %%a /F >nul 2>&1
)
goto :done

:done
echo ============================
echo  服务已停止。
echo ============================
timeout /t 2 /nobreak >nul
