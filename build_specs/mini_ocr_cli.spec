# PyInstaller Spec file for Mini_OCR Headless CLI (Single-file executable)
# Run build: pyinstaller build_specs/mini_ocr_cli.spec

import sys
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files('rapidocr_onnxruntime')

block_cipher = None

a = Analysis(
    ['cli.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'rapidocr_onnxruntime',
        'onnxruntime',
        'PIL',
        'cv2'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'customtkinter', 'test_suite'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='mini_ocr',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,  # Standard console executable for command line / pipes / AI tools
    icon='assets/icon.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
