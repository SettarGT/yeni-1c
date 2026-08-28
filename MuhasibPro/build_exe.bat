@echo off
chcp 65001 >nul
title MuhasibPro - qurasdirma (EXE)
cd /d "%~dp0"

echo ============================================================
echo   MuhasibPro - .exe faylinin qurasdirilmasi
echo ============================================================
echo.

REM ---------- 1. Python yoxlanisi ----------
where python >nul 2>nul
if errorlevel 1 (
    echo [XƏTA] Python tapilmadi.
    echo.
    echo Python-u buradan yukleyin: https://www.python.org/downloads/windows/
    echo QURASDIRMA ZAMANI "Add python.exe to PATH" qutusunu isareleyin.
    echo.
    pause
    exit /b 1
)
for /f "delims=" %%v in ('python --version') do echo [OK] %%v

REM ---------- 2. PyInstaller ----------
python -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo [..] PyInstaller qurasdirilir...
    python -m pip install --upgrade pip
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo [XƏTA] PyInstaller qurasdirila bilmedi. Internet baglantisini yoxlayin.
        pause
        exit /b 1
    )
)
for /f "delims=" %%v in ('python -m PyInstaller --version') do echo [OK] PyInstaller %%v

REM ---------- 3. Yigim ----------
echo.
echo [..] EXE yigilir (1-3 deqiye ceker)...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

python -m PyInstaller --noconfirm MuhasibPro.spec
if errorlevel 1 (
    echo [XƏTA] Yigim ugursuz oldu.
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
    set /p RUN="Indi ishe salinsin? (H/X) "
    if /i "%RUN%"=="H" start "" "dist\MuhasibPro.exe"
) else (
    echo [XƏTA] dist\MuhasibPro.exe tapilmadi.
)
pause
