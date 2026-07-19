@echo off
chcp 65001 >nul

cd /d "%~dp0"

echo ===============================
echo  liuyao-unified - LiuYao Paipan
echo  Starting service...
echo ===============================
echo.

:: free old port 7860
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :7860') do (
    echo [clean] Killing old process PID=%%a
    taskkill /f /pid %%a >nul 2>&1
    timeout /t 1 /nobreak >nul
)

echo [OK] Starting Gradio server...
echo.
echo  Open browser at: http://127.0.0.1:7860
echo.
echo  Close this window = Stop service
echo ===============================
echo.

"C:\Users\Administrator\.workbuddy\binaries\python\envs\liuyao\Scripts\python.exe" app.py

pause
