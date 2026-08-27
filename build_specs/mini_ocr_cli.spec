# PyInstaller Spec file for Mini_OCR Headless CLI (Single-file executable)
# Run build from project root: .\.venv\Scripts\pyinstaller.exe build_specs/mini_ocr_cli.spec

import os
from PyInstaller.utils.hooks import collect_data_files

PROJECT_ROOT = os.path.abspath(SPECPATH + '/..')

datas = collect_data_files('rapidocr_onnxruntime')
datas += collect_data_files('pymupdf')
datas += collect_data_files('docx')
datas += collect_data_files('pptx')

icon_ico_path = os.path.join(PROJECT_ROOT, 'assets', 'icon.ico')

block_cipher = None

a = Analysis(
    [os.path.join(PROJECT_ROOT, 'cli.py')],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'rapidocr_onnxruntime',
        'onnxruntime',
        'PIL',
        'cv2',
        'pymupdf',
        'fitz',
        'docx',
        'pptx',
        'lxml',
        'lxml.etree'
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
    icon=icon_ico_path if os.path.exists(icon_ico_path) else None,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
