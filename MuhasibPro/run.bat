@echo off
chcp 65001 >nul
title 1C:Jet (Türkçe / Azərbaycanca) - İşə Salma

echo ===================================================
echo   1C:Jet ERP Sistemi
echo   KonfigürasyonaGöreRapor.txt əsasında
echo ===================================================
echo.

where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [XƏTA] Python tapılmadı!
    pause
    exit /b 1
)

python MuhasibPro.py
pause
