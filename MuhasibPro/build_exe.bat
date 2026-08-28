@echo off
setlocal enabledelayedexpansion
title AGA - EXE Quraşdırılması (PyInstaller)
cd /d "%~dp0"

echo ============================================================
echo   AGA Muhaasibat - Windows .exe Faylinin Qurashdirilmasi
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
echo Zehmet olmasa Python-u qurashdirin:
echo   1. Saytdan yukleyin: https://www.python.org/downloads/
echo   2. QURASDIRMA ZAMANI MUTLEQ: "Add python.exe to PATH" qutusunu ishareleyin!
echo.
pause
exit /b 1

:FOUND_PY
echo [OK] Python tapildi: %PYTHON_CMD%
echo.

REM --- 2. PyInstaller yoxlanishi ---
%PYTHON_CMD% -m PyInstaller --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [..] PyInstaller qurashdirilir...
    %PYTHON_CMD% -m pip install --upgrade pip
    %PYTHON_CMD% -m pip install pyinstaller
    if %ERRORLEVEL% NEQ 0 (
        echo [XETA] PyInstaller qurashdirila bilmedi. Internet baglantisini yoxlayin.
        pause
        exit /b 1
    )
)
echo [OK] PyInstaller hazirdir.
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
echo   Fayl: %~dp0dist\AGA.exe
echo.
echo   Bu fayli istenilen qovluga kopyalayib iki defe klikleyin.
echo   Konsol penceresi AÇILMAZ - proqram sessiz işə düşər.
echo   Melumatlar (her shirket ayri .db faylinda):
echo       %%USERPROFILE%%\AGA\data\
echo ============================================================
echo.
if exist "dist\AGA.exe" (
    set /p RUN="Indi ishe salinsin? (H/X) "
    if /i "!RUN!"=="H" start "" "dist\AGA.exe"
) else (
    echo [XETA] dist\AGA.exe tapilmadi.
)
pause
