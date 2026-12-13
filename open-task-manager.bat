@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Task Prompt Manager
echo === Task Prompt Manager ===
where py >nul 2>nul && (py -3 task_manager_server.py %* & goto :end)
where python >nul 2>nul && (python task_manager_server.py %* & goto :end)
echo [FAILED] Python not found. Install Python 3 from https://www.python.org/ and try again.
pause
exit /b 1
:end
