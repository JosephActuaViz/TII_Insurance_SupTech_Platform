@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Git Pull ===
git pull --rebase --autostash
echo.
pause
