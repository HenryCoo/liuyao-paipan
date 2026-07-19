@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================
echo  推送到 GitHub
echo  https://github.com/HenryCoo/liuyao-paipan.git
echo ============================
echo.
echo [提示] 首次推送会弹出 GitHub 登录窗口，
echo        在浏览器里完成授权即可（以后不用再登）。
echo.
git push -u origin main
echo.
if %errorlevel% equ 0 (
    echo [OK] 推送成功！打开 https://github.com/HenryCoo/liuyao-paipan 查看
) else (
    echo [失败] 请确认已在 github.com 建好 liuyao-paipan 空仓库
)
pause
