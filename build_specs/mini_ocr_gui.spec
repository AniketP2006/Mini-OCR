# PyInstaller Spec file for Mini_OCR GUI Application
# Run build from project root: .\.venv\Scripts\pyinstaller.exe build_specs/mini_ocr_gui.spec

import os
from PyInstaller.utils.hooks import collect_data_files

PROJECT_ROOT = os.path.abspath(SPECPATH + '/..')

datas = collect_data_files('rapidocr_onnxruntime')
datas += collect_data_files('customtkinter')
datas += collect_data_files('pymupdf')
datas += collect_data_files('docx')
datas += collect_data_files('pptx')

# Include assets folder (icons, etc.)
icon_ico_path = os.path.join(PROJECT_ROOT, 'assets', 'icon.ico')
if os.path.exists(icon_ico_path):
    datas.append((os.path.join(PROJECT_ROOT, 'assets'), 'assets'))

block_cipher = None

a = Analysis(
    [os.path.join(PROJECT_ROOT, 'main.py')],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'rapidocr_onnxruntime',
        'onnxruntime',
        'PIL',
        'PIL.ImageTk',
        'customtkinter',
        'pyperclip',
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
    icon=icon_ico_path if os.path.exists(icon_ico_path) else None,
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
