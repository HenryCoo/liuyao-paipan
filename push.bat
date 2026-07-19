@echo off
chcp 65001 >nul

cd /d "%~dp0"

echo ===============================
echo  Push to GitHub
echo  https://github.com/HenryCoo/liuyao-paipan
echo ===============================
echo.
echo [Hint] First push opens browser login.
echo        Subsequent pushes use saved credentials.
echo.

git push -u origin main

echo.
if %errorlevel% equ 0 (
    echo [OK] Push successful!
    echo  Open https://github.com/HenryCoo/liuyao-paipan
) else (
    echo [FAIL] Make sure the empty repo exists on GitHub first.
)

pause
