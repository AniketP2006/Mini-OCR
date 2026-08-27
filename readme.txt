================================================================================
                     MODERN DESKTOP OCR STUDIO (PYTHON)
================================================================================

Overview:
---------
A modular, high-performance desktop OCR software engineered with a strict two-tier 
separation:

1. CONSUMER DESKTOP APP (GUI + CLI):
   - Modern Dark-themed interface with interactive canvas.
   - Read-only extracted text view (with copy and multi-format save).
   - Direct click-to-copy bounding boxes & snip-to-copy tool.
   - Built-in High-DPI support for Windows and Linux.

2. HEADLESS CLI & AI INTEGRATION ENGINE (Zero GUI Dependencies):
   - Ultra-fast headless service for AI agents, bash scripts, and pipelines.
   - Extracts text and outputs to stdout, .txt, .json, or .md.
   - Ready to build into standalone single-file executables.

Directory Structure:
--------------------
OCR_EX/
├── .venv/                   # Virtual environment
├── core/
│   ├── headless_service.py  # Pure headless OCR service for AI / CLI (No GUI)
│   ├── app.py               # Full service facade (includes clipboard manager)
│   ├── models.py            # OCRResult, TextBlock, BoundingBox
│   └── image_loader.py      # Unified multi-source image loader
├── ocr_engine/              # Pluggable backends (RapidOCR, Tesseract, Factory)
├── preprocessor/            # Image filters (contrast, thresholding, grayscale)
├── exporters/               # Exporters (.txt, .json, .md)
├── gui/                     # CustomTkinter modern dark UI (Read-only text editor)
├── build_specs/             # Standalone installer / binary build specs (PyInstaller)
│   ├── ocr_gui.spec         # Spec for Consumer GUI application
│   └── ocr_cli.spec         # Spec for Standalone Headless CLI executable
├── cli.py                   # Standalone Headless CLI entry point
├── main.py                  # Consumer GUI launch script
├── requirements.txt         # Dependencies
├── readme.txt               # Project documentation
├── command_help.txt         # Command reference guide
└── test_suite.py            # Automated test suite

Setup & Installation:
---------------------
1. Activate virtual environment:
   Windows:  .venv\Scripts\activate
   Linux:    source .venv/bin/activate

2. Install dependencies:
   pip install -r requirements.txt

3. Launch Consumer GUI:
   python main.py

4. Run Headless CLI (AI Integration):
   python cli.py --image path/to/image.png
