@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================
echo  GitHub
echo  https://github.com/HenryCoo/liuyao-paipan.git
echo ============================
echo.
echo 
echo 
echo.
git push -u origin main
echo.
if %errorlevel% equ 0 (
    echo [OK] £¡ https://github.com/HenryCoo/liuyao-paipan 
) else (
    echo [err] github.com liuyao-paipan
)
pause
