# Mini_OCR

A lightweight, modular, and cross-platform Optical Character Recognition (OCR) desktop application and headless CLI engine for Windows and Linux.

---

## Overview

Mini_OCR provides high-performance, offline text extraction from images without requiring external runtime binaries or third-party cloud APIs. The project features a two-tier architecture:

1. **Desktop GUI Application**: An interactive desktop interface featuring native dark-theme styling, Per-Monitor High-DPI scaling, interactive bounding box click-to-copy, snip-and-copy tools, and multi-format export capabilities.
2. **Headless CLI & AI Service**: A standalone, zero-GUI programmatic engine designed for automated pipelines, shell scripting, and AI/LLM token-reduction workflows.

---

## Key Features

- **Zero System Binary Dependencies**: Powered by an ONNX Runtime execution backend (`RapidOCR`), installing directly via standard package managers without external executable installers.
- **Direct Image-to-Clipboard Interactions**:
  - **Click-to-Copy**: Click any detected bounding box directly on the image canvas to copy that specific word or phrase to the system clipboard.
  - **Snip-and-Copy**: Drag a rectangular selection over any image region to immediately perform OCR and copy the extracted text.
- **Modern Desktop GUI**: Built with a high-contrast dark theme, Per-Monitor v2 DPI awareness on Windows, dynamic X11/Wayland font scaling on Linux, and Lanczos image canvas resampling.
- **Multi-Format Export**: Save recognized text as plain text (`.txt`), structured JSON with bounding box polygons and confidence metrics (`.json`), or formatted Markdown (`.md`).
- **Image Preprocessing Pipeline**: Integrated contrast normalization, sharpening, grayscale conversion, and adaptive Otsu thresholding/binarization.
- **AI / LLM Preprocessing**: Eliminates multimodal vision token costs by pre-extracting text on local CPU/GPU hardware before passing prompts to LLM endpoints.

---

## Architecture and Project Structure

```text
Mini_OCR/
├── core/
│   ├── headless_service.py   # Headless OCR service for CLI and AI workflows (no GUI dependencies)
│   ├── app.py                # Service orchestrator with system clipboard integration
│   ├── models.py             # Domain models (OCRResult, TextBlock, BoundingBox)
│   └── image_loader.py       # Unified multi-source image loader (paths, bytes, PIL, clipboard)
├── ocr_engine/               # Pluggable OCR adapters (RapidOCR ONNX, Tesseract, Factory)
├── preprocessor/             # Image enhancement filters (contrast, thresholding, grayscale)
├── exporters/                # Output formatters (.txt, .json, .md)
├── gui/                      # Desktop GUI modules (Canvas, Toast notification, Read-only Editor)
├── build_specs/              # PyInstaller and Inno Setup build specifications
├── assets/                   # Application icons and branding assets
├── cli.py                    # Standalone Headless CLI entry point
├── main.py                   # Desktop GUI entry point
├── requirements.txt          # Python runtime dependencies
├── test_suite.py             # Automated unit and integration test suite
└── LICENSE                   # MIT License
```

---

## Installation and Setup

### Prerequisites

- Python 3.9 through 3.14
- Operating System: Windows 10/11 or Linux (Ubuntu, Debian, Fedora, Arch)

### Setup Instructions

```bash
# 1. Clone the repository
git clone https://github.com/AniketP2006/Mini-OCR.git
cd Mini-OCR

# 2. Create and activate a virtual environment
python -m venv .venv

# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

# On Linux / macOS:
source .venv/bin/activate

# 3. Install required dependencies
pip install -r requirements.txt
```

---

## Usage Guide

### 1. Launching the Desktop GUI

```bash
python main.py
```

- **Open File**: Click **Open Image** or press `Ctrl + O` to select an image (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.webp`, `.tiff`).
- **Paste Screenshot**: Press `Ctrl + V` to paste an image directly from the system clipboard.
- **Click-to-Copy**: Click any detected word or line on the image to copy it directly.
- **Snip-and-Copy**: Toggle the **Snip & Copy** button and drag over any portion of the image to auto-copy its text.
- **Export**: Click **Save As...** to export to `.txt`, `.json`, or `.md`.

---

### 2. Running the Headless CLI

The CLI operates independently of any GUI libraries and outputs standard text directly to `stdout` or designated files.

```bash
# Extract and print text to stdout:
python cli.py --image path/to/document.png

# Save output to plain text:
python cli.py --image path/to/document.png --output result.txt

# Save structured JSON containing bounding boxes, coordinates, and confidence:
python cli.py --image path/to/document.png --format json --output result.json

# Save as formatted Markdown:
python cli.py --image path/to/document.png --format md --output result.md

# Apply preprocessing filters (contrast enhancement and binarization):
python cli.py --image path/to/document.png --preprocess --output result.txt
```

---

### 3. Programmatic Python API (AI and Automation Integration)

The `HeadlessOCRService` can be imported directly into Python applications, automated pipelines, or AI agents to process images locally without consuming multimodal vision API tokens:

```python
from core.headless_service import HeadlessOCRService

# Initialize the headless service
ocr = HeadlessOCRService()

# 1. Direct text extraction
text = ocr.extract_text("invoice.png", preprocess=True)
print("Extracted Content:\n", text)

# 2. Structured extraction with spatial metadata
result = ocr.process("invoice.png")
print(f"Average Confidence: {result.average_confidence * 100:.1f}%")
print(f"Detected Blocks: {len(result.blocks)}")

for block in result.blocks:
    print(f"[{block.confidence:.2f}] {block.text} at {block.box.coordinates}")
```

---

## AI Agent Integration & Vision Token Savings

Sending raw images and screenshots directly to commercial Multimodal LLMs (such as GPT-4o, Claude 3.5 Sonnet, or Gemini) incurs significant token overhead:

### Token Cost Comparison

| Document Type | Raw Image Sent to Vision LLM | Local Mini_OCR Text Extracted | Token Reduction |
| :--- | :--- | :--- | :--- |
| **Standard Screenshot (1080p)** | ~1,600 – 2,500 vision tokens | ~80 – 150 text tokens | **~94% Reduction** |
| **Full Page Text Document** | ~2,500 – 3,500 vision tokens | ~200 – 400 text tokens | **~90% Reduction** |
| **Cropped Snippet / Badge** | ~800 – 1,200 vision tokens | ~15 – 50 text tokens | **~97% Reduction** |
| **Multi-Turn Chat (5 turns)** | ~10,000+ vision tokens | ~500 – 1,000 text tokens | **~92% Total Savings** |

By running Mini_OCR locally on device hardware ($0 compute cost), downstream AI agents and RAG pipelines receive clean text payloads, drastically lowering API expenses and preventing context window bloat.

### Adding Mini_OCR as an AI Agent Skill

To integrate Mini_OCR into agent frameworks (such as Antigravity, AutoGen, or custom agent runbooks), create `.agents/skills/local-ocr/SKILL.md` in your target repository:

```markdown
---
name: local-ocr
description: >-
  Extract text, tables, or document content from local images (PNG, JPG, BMP, WebP)
  using the offline Mini_OCR engine to avoid vision token consumption.
---

# Local OCR Skill

Run the standalone CLI binary via shell:

```bash
mini_ocr.exe --image "path/to/image.png"
```
```

---

## Standalone Executables and Packaging

Build standalone Windows executables using the included PyInstaller specifications:

```bash
# Install PyInstaller
pip install pyinstaller

# Build Standalone Desktop GUI Application (Windowed, no terminal popup):
pyinstaller build_specs/mini_ocr_gui.spec

# Build Standalone Headless CLI Binary (Single-file executable):
pyinstaller build_specs/mini_ocr_cli.spec
```

Compiled binaries will be generated inside the `dist/` directory.

### Windows Installer (Setup.exe)
An Inno Setup configuration script is provided at `build_specs/setup_installer.iss` to package the compiled GUI application into a standard Windows installer wizard with Desktop and Start Menu shortcuts.

---

## Verification and Testing

Execute the automated test suite to verify image loading, bounding box geometry, preprocessing pipelines, OCR extraction, and exporters:

```bash
python test_suite.py
```

---

## Open Source Credits and Third-Party Licenses

Mini_OCR is built with the support of the open-source software ecosystem. We acknowledge the following libraries and projects:

- **RapidOCR** ([Apache License 2.0](https://github.com/RapidAI/RapidOCR/blob/main/LICENSE)): Fast and lightweight cross-platform OCR engine based on ONNX Runtime and PaddleOCR models.
- **ONNX Runtime** ([MIT License](https://github.com/microsoft/onnxruntime/blob/main/LICENSE)): High-performance cross-platform machine learning inferencing engine developed by Microsoft.
- **CustomTkinter** ([MIT License](https://github.com/TomSchimansky/CustomTkinter/blob/master/LICENSE)): Modern UI library for Python Tkinter developed by Tom Schimansky.
- **Pillow (PIL Fork)** ([HPND License](https://github.com/python-pillow/Pillow/blob/main/LICENSE)): Python Imaging Library for raster graphics processing.
- **OpenCV Python Headless** ([Apache License 2.0](https://github.com/opencv/opencv/blob/master/LICENSE)): Computer vision and image processing algorithms.
- **Pyperclip** ([BSD 3-Clause License](https://github.com/asweigart/pyperclip/blob/master/LICENSE.txt)): Cross-platform clipboard management utility.
- **PyTesseract** ([Apache License 2.0](https://github.com/madmaze/pytesseract/blob/master/LICENSE)): Optional Python wrapper for Google Tesseract OCR.

---

## License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Aniket Ajay Patil. All rights reserved.
