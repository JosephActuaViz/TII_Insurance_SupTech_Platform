@echo off
chcp 65001 >nul
cd /d "%~dp0"
for /f "delims=" %%i in ('powershell -NoProfile -Command "Get-Date -Format 'yyyy-MM-dd HH:mm'"') do set "TS=%%i"
echo === Git Push ===

git add -A || goto :fail
git diff --cached --quiet
if errorlevel 1 goto :commit
echo No changes to commit.
goto :sync

:commit
echo Changes to be committed:
git status --short
echo.
set "MSG="
set /p "MSG=Commit message [Enter = update %TS%]: "
if not defined MSG set "MSG=update %TS%"
git commit -m "%MSG%" || goto :fail

:sync
git pull --rebase --autostash || goto :fail
git push || goto :fail
echo.
echo [OK] Push completed.
pause
exit /b 0

:fail
echo.
echo [FAILED] See messages above.
echo If stuck in a rebase: fix conflicts then "git rebase --continue", or "git rebase --abort".
pause
exit /b 1
