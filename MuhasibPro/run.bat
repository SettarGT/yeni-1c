@echo off
chcp 65001 >nul
title MuhasibPro
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo [XƏTA] Python tapilmadi: https://www.python.org/downloads/windows/
    pause
    exit /b 1
)
python MuhasibPro.py %*
pause
