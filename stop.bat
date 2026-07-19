@echo off
chcp 65001 >nul

echo ===============================
echo  Stopping liuyao server...
echo ===============================
echo.

:: method 1: by window title
taskkill /FI "WINDOWTITLE eq liuyao-server" /T /F >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Server stopped by window title.
    goto :done
)

:: method 2: by port 7860
echo [trying] Search by port 7860...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :7860') do (
    echo [OK] Killing PID=%%a
    taskkill /PID %%a /F >nul 2>&1
)

:done
timeout /t 2 /nobreak >nul
