@echo off
chcp 65001 >nul
title 1C:Jet (Türkçe / Azərbaycanca) - İşə Salma

echo ===================================================
echo   1C:Jet (Türkçe / Azərbaycanca) ERP Sistemi
echo   KonfigürasyonaGöreRapor.txt əsasında qurulmuşdur
echo ===================================================
echo.

where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [XƏTA] Python tapılmadı! Zəhmət olmasa https://www.python.org saytından yükləyin.
    pause
    exit /b 1
)

python run.py
pause
