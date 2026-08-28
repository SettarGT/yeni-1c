@echo off
setlocal enabledelayedexpansion
title 1C:Jet (Turkce / Azerbaycanca) - ERP Sistemi

echo ============================================================
echo   1C:Jet (Turkce / Azerbaycanca) ERP Sistemi
echo   KonfigurasyonaGoreRapor.txt esasinda qurulmusdur
echo ============================================================
echo.

REM --- 1. Python yoxlanisi ---
set "PYTHON_CMD="

python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_CMD=python"
    goto :FOUND
)

py -3 --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_CMD=py -3"
    goto :FOUND
)

REM Standart Windows qovluqlarinda axtaris
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FOUND
    )
)
for /d %%D in ("%ProgramFiles%\Python3*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FOUND
    )
)
for /d %%D in ("C:\Python3*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FOUND
    )
)

:NOT_FOUND
echo [XETA] Komputerinizde Python tapilmadi!
echo.
echo Zəhmət olmasa Python-u quraşdırın:
echo   1. Saytdan yukleyin: https://www.python.org/downloads/
echo   2. QURASDIRMA ZAMANI MUTLEQ: "Add python.exe to PATH" qutusunu isareleyin!
echo.
echo   ve ya Windows Terminal / PowerShell acib bu emri yazin:
echo   winget install Python.Python.3.11
echo.
pause
exit /b 1

:FOUND
echo [OK] Python tapildi: %PYTHON_CMD%
for /f "delims=" %%v in ('%PYTHON_CMD% --version') do echo [OK] %%v
echo.
echo Server ise salinir... Brauzerinizde http://127.0.0.1:8765/ acilacaq.
echo.

%PYTHON_CMD% run.py
pause
