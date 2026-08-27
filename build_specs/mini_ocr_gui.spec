# PyInstaller Spec file for Mini_OCR GUI Application
# Run build: pyinstaller build_specs/mini_ocr_gui.spec

import sys
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files('rapidocr_onnxruntime')
datas += collect_data_files('customtkinter')

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'rapidocr_onnxruntime',
        'onnxruntime',
        'PIL',
        'PIL.ImageTk',
        'customtkinter',
        'pyperclip',
        'cv2'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['test_suite'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Mini_OCR',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Windowed GUI application (no console popup)
    icon='assets/icon.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Mini_OCR',
)
