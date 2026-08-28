# Mini_OCR v1.2.0

A lightweight, modular, and cross-platform Optical Character Recognition (OCR) and Universal Document Text Extraction engine for Windows and Linux.

---

## Table of Contents

- [Download Pre-Compiled Windows Releases (v1.2.0)](#download-pre-compiled-windows-releases-v120)
- [Overview](#overview)
- [Key Features in v1.2.0](#key-features-in-v120)
- [Architecture and Project Structure](#architecture-and-project-structure)
- [Installation and Setup](#installation-and-setup)
- [Usage Guide](#usage-guide)
  - [1. Desktop GUI Application](#1-desktop-gui-application)
  - [2. Headless CLI Engine](#2-headless-cli-engine)
  - [3. Programmatic Python API](#3-programmatic-python-api-ai-and-automation-integration)
- [AI Agent Integration & Vision Token Savings](#ai-agent-integration--vision-token-savings)
  - [Token Cost Comparison](#token-cost-comparison)
  - [Adding Mini_OCR as an AI Agent Skill](#adding-mini_ocr-as-an-ai-agent-skill)
- [Standalone Executables and Packaging](#standalone-executables-and-packaging)
  - [Windows Installer (Setup.exe)](#windows-installer-setupexe)
- [Verification and Testing](#verification-and-testing)
- [Open Source Credits and Third-Party Licenses](#open-source-credits-and-third-party-licenses)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Download Pre-Compiled Windows Releases (v1.2.0)

Pre-built standalone executables for Windows 10/11 are available on the [**GitHub Releases Page**](https://github.com/AniketP2006/Mini-OCR/releases/tag/v1.2.0):

| Download Package | Type | Description |
| :--- | :--- | :--- |
| **`Mini_OCR_v1.2.0_Windows_Installer_Setup.exe`** | **Windows Installer** | Standard installation wizard with Desktop & Start Menu shortcuts. |
| **`Mini_OCR_v1.2.0_Windows_Portable.zip`** | **Portable GUI** | Zero-install archive. Extract anywhere and double-click `Mini_OCR.exe`. |
| **`Mini_OCR_v1.2.0_Windows_CLI.exe`** | **Standalone CLI** | Single-file executable for terminal scripting, background workers, and AI agent skills. |

---

## Overview

Mini_OCR provides high-performance, offline text extraction from **Images (PNG, JPG, BMP, TIFF, WebP)**, **PDF Documents (.pdf)**, **Microsoft Word (.docx)**, and **Microsoft PowerPoint Presentations (.pptx)** without requiring external runtime binaries or third-party cloud APIs.

1. **Desktop GUI Application**: An interactive desktop interface featuring native dark-theme styling, Per-Monitor High-DPI scaling, continuous dynamic scrolling, interactive bounding box click-to-copy, snip-and-copy tools, and multi-format export capabilities.
2. **Headless CLI & AI Service**: A standalone, zero-GUI programmatic engine designed for automated pipelines, shell scripting, and AI/LLM token-reduction workflows.

---

## Key Features in v1.2.0

- **Multi-Format Document Support**:
  - **Images**: PNG, JPG, JPEG, BMP, WebP, TIFF, GIF.
  - **PDF Documents (.pdf)**: Instant native digital text block extraction (0ms OCR) + high-speed multi-page rasterization.
  - **Word Documents (.docx)**: Direct paragraph, table, and embedded image extraction via python-docx.
  - **PowerPoint Presentations (.pptx)**: Slide text, speaker notes, and embedded image extraction via python-pptx.
- **Smart Hybrid Extraction (0ms OCR)**: Automatically detects native selectable text across PDFs, Word docs, and presentations, completely bypassing heavy neural OCR compute unless a scanned page or image is detected.
- **Dynamic Continuous Scroll Canvas**: Smooth vertical scrolling with viewport caching and frosted glass loading overlays.
- **Asynchronous Background OCR**: Multithreaded background processing ensures the GUI never freezes during OCR.
- **Zero System Binary Dependencies**: Powered by an ONNX Runtime execution backend (`RapidOCR`), installing directly via standard package managers without external executable installers.
- **Direct Image-to-Clipboard Interactions**:
  - **Click-to-Copy**: Click any detected bounding box directly on the canvas to copy that specific word or phrase to the system clipboard.
  - **Snip-and-Copy**: Drag a rectangular selection over any page to immediately perform OCR and copy the extracted text.
  - **Copy All Text**: One-click aggregation and copy across all document pages.

---

## Architecture and Project Structure

```text
Mini_OCR/
├── core/
│   ├── headless_service.py   # Headless OCR service for CLI and AI workflows (no GUI dependencies)
│   ├── app.py                # Service orchestrator with system clipboard integration
│   ├── models.py             # Domain models (OCRResult, TextBlock, BoundingBox)
│   └── image_loader.py       # Unified multi-source loader (Images, PDFs, DOCX, PPTX, clipboard)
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

### 1. Desktop GUI Application

```bash
python main.py
```

- **Open File**: Click **Open File** or press `Ctrl + O` to open images, PDFs, DOCX, or PPTX files.
- **Paste Screenshot**: Press `Ctrl + V` to paste an image directly from the system clipboard.
- **Click-to-Copy**: Click any detected word or line on the image to copy it directly.
- **Snip-and-Copy**: Toggle the **Snip & Copy** button and drag over any portion of the page to auto-copy its text.
- **Copy All Text**: Click **Copy All Text** (or press `Ctrl + Shift + C`) to copy all recognized document text.
- **Export**: Click **Save As...** in the right panel to export recognized content to `.txt`, `.json`, or `.md`.

---

### 2. Headless CLI Engine

The CLI operates independently of any GUI libraries and extracts text from images, PDFs, DOCX, and PPTX files directly to `stdout` or designated files.

```bash
# Extract text from an image or scanned document:
python cli.py --image path/to/document.png

# Extract text from a multi-page PDF document:
python cli.py --image path/to/document.pdf --output result.txt

# Extract text from a Word document:
python cli.py --image path/to/document.docx --output result.txt

# Extract text and notes from a PowerPoint presentation:
python cli.py --image path/to/presentation.pptx --output result.txt

# Save structured JSON containing bounding boxes and confidence:
python cli.py --image path/to/document.pdf --format json --output result.json

# Save as formatted Markdown:
python cli.py --image path/to/document.png --format md --output result.md

# Apply preprocessing filters (contrast enhancement and binarization):
python cli.py --image path/to/document.png --preprocess --output result.txt
```

---

### 3. Programmatic Python API (AI and Automation Integration)

The `HeadlessOCRService` can be imported directly into Python applications, automated pipelines, or AI agents to process images and documents locally without consuming multimodal vision API tokens:

```python
from core.headless_service import HeadlessOCRService

# Initialize the headless service
ocr = HeadlessOCRService()

# 1. Direct text extraction from Image, PDF, DOCX, or PPTX
text = ocr.extract_text("quarterly_report.pdf")
print("Extracted Content:\n", text)

# 2. Structured extraction with spatial metadata
result = ocr.process("scanned_invoice.png", preprocess=True)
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
| **Multi-Page PDF (5 pages)** | ~10,000 – 15,000 vision tokens | ~1,000 – 2,000 text tokens | **~85% – 90% Reduction** |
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
  Extract text, tables, or document content from local images, PDFs, DOCX, or PPTX
  using the offline Mini_OCR engine to avoid vision token consumption.
---

# Local OCR Skill

Run the standalone CLI binary via shell:

```bash
mini_ocr.exe --image "path/to/document.pdf"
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

Execute the automated test suite to verify image loading, multi-page PDFs, DOCX, PPTX extraction, bounding box geometry, preprocessing pipelines, and exporters:

```bash
python test_suite.py
```

---

## Open Source Credits and Third-Party Licenses

Mini_OCR is built with the support of the open-source software ecosystem. We acknowledge the following libraries and projects:

- **RapidOCR** ([Apache License 2.0](https://github.com/RapidAI/RapidOCR/blob/main/LICENSE)): Fast and lightweight cross-platform OCR engine based on ONNX Runtime and PaddleOCR models.
- **PyMuPDF (fitz)** ([GNU AGPL / Commercial](https://github.com/pymupdf/PyMuPDF/blob/master/COPYING)): High-performance PDF and document rendering engine.
- **python-docx** ([MIT License](https://github.com/python-openxml/python-docx/blob/master/LICENSE)): Library for creating and updating Microsoft Word (.docx) files.
- **python-pptx** ([MIT License](https://github.com/scanny/python-pptx/blob/master/LICENSE)): Library for creating and updating Microsoft PowerPoint (.pptx) presentations.
- **ONNX Runtime** ([MIT License](https://github.com/microsoft/onnxruntime/blob/main/LICENSE)): High-performance cross-platform machine learning inferencing engine developed by Microsoft.
- **CustomTkinter** ([MIT License](https://github.com/TomSchimansky/CustomTkinter/blob/master/LICENSE)): Modern UI library for Python Tkinter developed by Tom Schimansky.
- **Pillow (PIL Fork)** ([HPND License](https://github.com/python-pillow/Pillow/blob/main/LICENSE)): Python Imaging Library for raster graphics processing.
- **OpenCV Python** ([Apache License 2.0](https://github.com/opencv/opencv/blob/master/LICENSE)): Computer vision and image processing algorithms.
- **Pyperclip** ([BSD 3-Clause License](https://github.com/asweigart/pyperclip/blob/master/LICENSE.txt)): Cross-platform clipboard management utility.
- **PyTesseract** ([Apache License 2.0](https://github.com/madmaze/pytesseract/blob/master/LICENSE)): Optional Python wrapper for Google Tesseract OCR.

---

## Disclaimer

Mini_OCR is provided for text extraction, document processing, and AI workflow automation. Optical character recognition accuracy depends on source image quality, document resolution, lighting conditions, and typography. Users are advised to review and verify mission-critical, legal, or financial document outputs independently. The software is provided "as is" without warranty of any kind under the MIT License.

---

## License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Aniket Ajay Patil. All rights reserved.
