# Mini_OCR ⚡

A lightweight, modular, and cross-platform desktop OCR (Optical Character Recognition) application and headless CLI engine for **Windows & Linux**.

---

## 🌟 Key Highlights

- **Zero External Binaries**: Powered by an ONNX-runtime backend (`RapidOCR`), installing seamlessly via `pip` with zero external system installer dependencies.
- **Direct Copy From Image**:
  - **Click-to-Copy**: Click any detected word or line directly on the image to copy it instantly to the clipboard.
  - **Snip & Copy**: Drag a selection box over any part of an image to immediately OCR and copy that region.
- **Modern Dark UI**: Clean, high-DPI-aware dark theme with responsive image canvas, zoom, and crop tools.
- **Two-Tier Architecture**:
  - **Consumer Desktop App (`main.py`)**: Full-featured dark-themed desktop GUI with read-only output viewer.
  - **Headless CLI & AI Engine (`cli.py`)**: Zero GUI dependencies, pipeable to other CLI tools, AI pipelines, and agent workflows to save vision tokens.
- **Multi-Format Exporters**: Plain text (`.txt`), structured JSON with coordinates & confidence (`.json`), and Markdown (`.md`).
- **Image Preprocessing Pipeline**: Built-in contrast enhancement, grayscale conversion, and adaptive Otsu binarization.

---

## 📦 Project Structure

```text
Mini_OCR/
├── core/
│   ├── headless_service.py  # Zero-GUI OCR service for AI / CLI integration
│   ├── app.py               # Full application orchestrator & clipboard facade
│   ├── models.py            # OCRResult, TextBlock, BoundingBox (with hit-testing)
│   └── image_loader.py      # Unified multi-source loader (paths, bytes, PIL, clipboard)
├── ocr_engine/              # Pluggable backends (RapidOCR ONNX, Tesseract, Factory)
├── preprocessor/            # Image filters (contrast, thresholding, grayscale)
├── exporters/               # Exporters (.txt, .json, .md)
├── gui/                     # Modern Dark GUI (Canvas, Toast, Read-only Editor)
├── build_specs/             # Standalone installer / binary build specs (PyInstaller)
├── cli.py                   # Standalone Headless CLI entry point
├── main.py                  # Consumer Desktop GUI launch script
├── requirements.txt         # Dependencies
├── test_suite.py            # Automated test suite
└── LICENSE                  # MIT License
```

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
git clone https://github.com/your-username/Mini_OCR.git
cd Mini_OCR

# Create and activate virtual environment
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### 2. Running the Desktop GUI

```bash
python main.py
```

- **Open Image**: Click `Open Image` or press `Ctrl + O`.
- **Paste Screenshot**: Press `Ctrl + V` to paste screenshots directly from your clipboard.
- **Direct Copy**: Click any word/box on the image to copy it directly.
- **Snip & Copy**: Click `Snip & Copy` and drag over any area to auto-copy its text.

---

### 3. Running the Headless CLI (For AI & Automation)

```bash
# Print extracted text directly to stdout:
python cli.py --image path/to/image.png

# Save output to a text file:
python cli.py --image path/to/image.png --output result.txt

# Save as structured JSON (includes bounding boxes, coordinates & confidence):
python cli.py --image path/to/image.png --format json --output result.json

# Save as formatted Markdown:
python cli.py --image path/to/image.png --format md --output result.md

# Apply image enhancement & contrast boost before OCR:
python cli.py --image path/to/image.png --preprocess --output result.txt
```

---

## 🤖 Python API for AI Integration

Use `HeadlessOCRService` directly in your AI agent workflows, RAG pipelines, or scripts to avoid expensive vision API tokens:

```python
from core.headless_service import HeadlessOCRService

ocr = HeadlessOCRService()

# Extract plain text string directly (Zero LLM vision tokens needed):
text = ocr.extract_text("receipt.png")
print("Extracted Text:\n", text)

# Extract structured result with bounding boxes:
result = ocr.process("invoice.png")
print(f"Confidence: {result.average_confidence * 100:.1f}%")
print(f"Detected Blocks: {len(result.blocks)}")
```

---

## 🛠️ Building Standalone Binaries (PyInstaller)

To compile standalone binaries that run without requiring Python installed:

```bash
pip install pyinstaller

# Build Consumer Desktop GUI Executable:
pyinstaller build_specs/mini_ocr_gui.spec

# Build Headless CLI Single-File Binary:
pyinstaller build_specs/mini_ocr_cli.spec
```

The compiled binaries will be output into the `dist/` directory.

---

## 🧪 Running Tests

```bash
python test_suite.py
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
