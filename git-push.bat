@echo off
chcp 65001 >nul
cd /d "%~dp0"
for /f "delims=" %%i in ('powershell -NoProfile -Command "Get-Date -Format 'yyyy-MM-dd HH:mm'"') do set TS=%%i
echo === Git Push ===
git add -A
git commit -m "update %TS%"
git pull --rebase --autostash
git push
echo.
pause
