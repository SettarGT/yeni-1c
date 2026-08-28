# -*- mode: python ; coding: utf-8 -*-
# MuhasibPro - PyInstaller spesifikasiyasi
# Qurasdirma:  pyinstaller --noconfirm MuhasibPro.spec
#   ve ya sadəcə:  build_exe.bat

from PyInstaller.utils.hooks import collect_submodules

hiddenimports = collect_submodules("muhasibpro")

a = Analysis(
    ["MuhasibPro.py"],
    pathex=["."],
    binaries=[],
    datas=[("web", "web")],          # interfeys fayllari exe-nin icine yigilir
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "pandas", "PyQt5", "PySide2"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="MuhasibPro",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # konsol penceresi gorunmur
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,              # ikon fayliniz varsa: icon="ikon.ico"
    version=None,
)
