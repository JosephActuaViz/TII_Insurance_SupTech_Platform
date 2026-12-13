@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Git Pull ===
git pull --rebase --autostash || goto :fail
echo.
echo [OK] Pull completed.
pause
exit /b 0

:fail
echo.
echo [FAILED] See messages above.
echo If stuck in a rebase: fix conflicts then "git rebase --continue", or "git rebase --abort".
echo If autostash could not be re-applied: your changes are kept in "git stash list".
pause
exit /b 1
