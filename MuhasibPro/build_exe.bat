@echo off
setlocal enabledelayedexpansion
title 1C:Jet - EXE Qurasdirilmasi (PyInstaller)
cd /d "%~dp0"

echo ============================================================
echo   1C:Jet - Windows .exe Faylinin Qurasdirilmasi
echo ============================================================
echo.

set "PYTHON_CMD="

python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_CMD=python"
    goto :FOUND_PY
)

py -3 --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_CMD=py -3"
    goto :FOUND_PY
)

for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FOUND_PY
    )
)
for /d %%D in ("%ProgramFiles%\Python3*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FOUND_PY
    )
)
for /d %%D in ("C:\Python3*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FOUND_PY
    )
)

:NOT_FOUND_PY
echo [XETA] Komputerinizde Python tapilmadi!
echo.
echo Zəhmət olmasa Python-u quraşdırın:
echo   1. Saytdan yukleyin: https://www.python.org/downloads/
echo   2. QURASDIRMA ZAMANI MUTLEQ: "Add python.exe to PATH" qutusunu isareleyin!
echo.
echo   ve ya Windows Terminal acib bu emri yazin:
echo   winget install Python.Python.3.11
echo.
pause
exit /b 1

:FOUND_PY
echo [OK] Python tapildi: %PYTHON_CMD%
for /f "delims=" %%v in ('%PYTHON_CMD% --version') do echo [OK] %%v
echo.

REM --- 2. PyInstaller yoxlanisi ---
%PYTHON_CMD% -m PyInstaller --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [..] PyInstaller qurasdirilir...
    %PYTHON_CMD% -m pip install --upgrade pip
    %PYTHON_CMD% -m pip install pyinstaller
    if %ERRORLEVEL% NEQ 0 (
        echo [XETA] PyInstaller qurasdirila bilmedi. Internet baglantisini yoxlayin.
        pause
        exit /b 1
    )
)
for /f "delims=" %%v in ('%PYTHON_CMD% -m PyInstaller --version') do echo [OK] PyInstaller %%v
echo.

REM --- 3. EXE Yigimi ---
echo [..] EXE yigilir, zehmet olmasa gozleyin (1-2 deqiqe)...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

%PYTHON_CMD% -m PyInstaller --noconfirm MuhasibPro.spec
if %ERRORLEVEL% NEQ 0 (
    echo [XETA] EXE yigimi ugursuz oldu.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   HAZIRDIR!
echo   Fayl: %~dp0dist\MuhasibPro.exe
echo.
echo   Bu fayli istenilen qovluga kopyalayib iki defe klikleyin.
echo   Baza fayli: %%USERPROFILE%%\MuhasibPro\muhasibpro.db
echo ============================================================
echo.
if exist "dist\MuhasibPro.exe" (
    set /p RUN="Indi ise salinsin? (H/X) "
    if /i "!RUN!"=="H" start "" "dist\MuhasibPro.exe"
) else (
    echo [XETA] dist\MuhasibPro.exe tapilmadi.
)
pause
