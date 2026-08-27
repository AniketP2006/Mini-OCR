import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional, List, Dict
from pathlib import Path
from PIL import Image


def enable_high_dpi_awareness():
    """
    Enables native per-monitor High-DPI awareness on Windows and configures
    proper font/canvas scaling on Linux to prevent blurry, low-resolution rendering.
    """
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


from core.app import OCRApp
from core.models import BoundingBox, TextBlock, OCRResult
from core.image_loader import DocumentLoader, ImageLoader
from ocr_engine.factory import OCREngineFactory
from gui.canvas_view import ImageCanvasView
from gui.text_panel import TextResultPanel
from gui.toast import ToastNotification
from gui.styles import DARK_THEME, FONT_MAIN, FONT_BOLD, FONT_TITLE


class MainWindow(tk.Tk):
    """
    Main application window for Mini_OCR Studio.
    Features:
    - Continuous dynamic scroll canvas for multi-page PDFs, Word docs, and PowerPoint slides.
    - Background multi-threaded processing with streaming real-time text updates.
    - Copy All text across all pages.
    - Click-to-copy bounding boxes and Snip & Copy tools.
    """

    def __init__(self):
        enable_high_dpi_awareness()
        super().__init__()

        if sys.platform.startswith("linux"):
            try:
                screen_dpi = self.winfo_fpixels('1i')
                scaling_factor = screen_dpi / 72.0
                self.tk.call('tk', 'scaling', scaling_factor)
            except Exception:
                pass

        self.title("Mini_OCR Studio")
        self.geometry("1100x750")
        self.minsize(800, 500)
        self.configure(bg=DARK_THEME["bg_dark"])

        self._set_app_icon()

        # Core app facade
        self.app = OCRApp()
        self.loaded_pages: List[Image.Image] = []
        self.current_file_path: Optional[Path] = None
        self.all_pages_text: Dict[int, str] = {}
        self.is_processing: bool = False

        # Mode flags
        self.snip_mode = tk.BooleanVar(value=False)
        self.preprocess_enabled = tk.BooleanVar(value=False)

        self.toast = ToastNotification(self)

        self._build_ui()
        self._setup_keybindings()

    def _set_app_icon(self):
        root_dir = Path(__file__).resolve().parent.parent
        icon_ico = root_dir / "assets" / "icon.ico"
        icon_png = root_dir / "assets" / "icon.png"

        if icon_ico.exists() and sys.platform.startswith("win"):
            try:
                self.iconbitmap(str(icon_ico))
            except Exception:
                pass
        elif icon_png.exists():
            try:
                icon_img = tk.PhotoImage(file=str(icon_png))
                self.iconphoto(True, icon_img)
            except Exception:
                pass

    def _build_ui(self):
        # 1. Top Header Toolbar
        self.toolbar = tk.Frame(self, bg=DARK_THEME["surface"], padx=16, pady=10)
        self.toolbar.pack(fill="x", side="top")

        lbl_app = tk.Label(
            self.toolbar,
            text="⚡ Mini_OCR",
            font=FONT_TITLE,
            fg=DARK_THEME["accent"],
            bg=DARK_THEME["surface"]
        )
        lbl_app.pack(side="left", padx=(0, 16))

        # Open File Button
        self.btn_open = tk.Button(
            self.toolbar,
            text="📂 Open File",
            font=FONT_MAIN,
            bg=DARK_THEME["surface_light"],
            fg=DARK_THEME["text_primary"],
            activebackground=DARK_THEME["accent"],
            activeforeground="#11111b",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._open_file_dialog
        )
        self.btn_open.pack(side="left", padx=(0, 6))

        # Paste Screenshot Button
        self.btn_paste = tk.Button(
            self.toolbar,
            text="📋 Paste (Ctrl+V)",
            font=FONT_MAIN,
            bg=DARK_THEME["surface_light"],
            fg=DARK_THEME["text_primary"],
            activebackground=DARK_THEME["accent"],
            activeforeground="#11111b",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._paste_from_clipboard
        )
        self.btn_paste.pack(side="left", padx=(0, 12))

        # Snip & Copy Toggle Button
        self.btn_snip = tk.Button(
            self.toolbar,
            text="✂️ Snip & Copy",
            font=FONT_MAIN,
            bg=DARK_THEME["surface_light"],
            fg=DARK_THEME["text_primary"],
            activebackground=DARK_THEME["accent"],
            activeforeground="#11111b",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._toggle_snip_mode
        )
        self.btn_snip.pack(side="left", padx=(0, 6))

        # Run OCR Whole Document
        self.btn_ocr_all = tk.Button(
            self.toolbar,
            text="🔍 OCR Document",
            font=FONT_BOLD,
            bg=DARK_THEME["accent"],
            fg="#11111b",
            activebackground=DARK_THEME["accent_hover"],
            activeforeground="#11111b",
            relief="flat",
            padx=14,
            pady=4,
            cursor="hand2",
            command=self._run_ocr_multithreaded
        )
        self.btn_ocr_all.pack(side="left", padx=(0, 6))

        # Copy All Button
        self.btn_copy_all = tk.Button(
            self.toolbar,
            text="📋 Copy All Text",
            font=FONT_MAIN,
            bg=DARK_THEME["surface_light"],
            fg=DARK_THEME["text_primary"],
            activebackground=DARK_THEME["accent"],
            activeforeground="#11111b",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._copy_all_document_text
        )
        self.btn_copy_all.pack(side="left", padx=(0, 12))

        # Preprocessing Toggles
        chk_pre = tk.Checkbutton(
            self.toolbar,
            text="Enhance",
            variable=self.preprocess_enabled,
            font=FONT_MAIN,
            fg=DARK_THEME["text_secondary"],
            bg=DARK_THEME["surface"],
            selectcolor=DARK_THEME["bg_dark"],
            activebackground=DARK_THEME["surface"],
            activeforeground=DARK_THEME["text_primary"]
        )
        chk_pre.pack(side="left", padx=(0, 6))

        # Engine selector dropdown on the right
        available_engines = OCREngineFactory.get_available_engines() or ["rapidocr", "tesseract"]
        self.engine_var = tk.StringVar(value=available_engines[0])
        lbl_engine = tk.Label(
            self.toolbar,
            text="Engine:",
            font=FONT_MAIN,
            fg=DARK_THEME["text_muted"],
            bg=DARK_THEME["surface"]
        )
        lbl_engine.pack(side="right", padx=(6, 4))

        self.cmb_engine = ttk.Combobox(
            self.toolbar,
            values=available_engines,
            textvariable=self.engine_var,
            state="readonly",
            width=12
        )
        self.cmb_engine.pack(side="right")
        self.cmb_engine.bind("<<ComboboxSelected>>", self._on_engine_change)

        # 2. Main Content Split View
        self.main_split = tk.PanedWindow(
            self,
            orient="horizontal",
            bg=DARK_THEME["border"],
            sashwidth=4,
            sashrelief="flat"
        )
        self.main_split.pack(fill="both", expand=True, padx=12, pady=12)

        # Left: Dynamic Scroll Canvas
        self.canvas_view = ImageCanvasView(
            self.main_split,
            on_box_click=self._on_box_clicked,
            on_selection_complete=self._on_selection_made
        )
        self.main_split.add(self.canvas_view, minsize=400)

        # Right: Extracted Text Panel
        self.text_panel = TextResultPanel(
            self.main_split,
            on_copy_click=self._copy_all_document_text
        )
        self.main_split.add(self.text_panel, minsize=320)

        # 3. Bottom Status Bar
        self.status_bar = tk.Frame(self, bg=DARK_THEME["surface"], padx=16, pady=6)
        self.status_bar.pack(fill="x", side="bottom")

        self.lbl_status = tk.Label(
            self.status_bar,
            text="Ready. Open or drag & drop images, PDFs, Word DOCX or PowerPoint PPTX files.",
            font=FONT_MAIN,
            fg=DARK_THEME["text_secondary"],
            bg=DARK_THEME["surface"]
        )
        self.lbl_status.pack(side="left")

        self.progress_bar = ttk.Progressbar(self.status_bar, orient="horizontal", mode="indeterminate", length=140)

    def _setup_keybindings(self):
        self.bind("<Control-v>", lambda e: self._paste_from_clipboard())
        self.bind("<Control-V>", lambda e: self._paste_from_clipboard())
        self.bind("<Control-o>", lambda e: self._open_file_dialog())
        self.bind("<Control-O>", lambda e: self._open_file_dialog())
        self.bind("<Control-Shift-C>", lambda e: self._copy_all_document_text())
        self.bind("<Control-Shift-c>", lambda e: self._copy_all_document_text())
        self.bind("<Escape>", lambda e: self.canvas_view.clear_selection())

    def _open_file_dialog(self):
        file_path = filedialog.askopenfilename(
            title="Open Image or Document",
            filetypes=[
                ("All Supported Files", "*.png *.jpg *.jpeg *.bmp *.webp *.tiff *.tif *.pdf *.docx *.pptx"),
                ("Images", "*.png *.jpg *.jpeg *.bmp *.webp *.tiff *.tif"),
                ("Documents (*.pdf, *.docx, *.pptx)", "*.pdf *.docx *.pptx"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            self.load_file_from_path(Path(file_path))

    def load_file_from_path(self, path: Path):
        try:
            pages, pre_results = DocumentLoader.load_document_smart(path)
            if not pages:
                raise ValueError("Could not extract pages or images from file.")

            self.loaded_pages = pages
            self.current_file_path = path
            self.all_pages_text = {}

            self.canvas_view.set_document_pages(pages)

            # Pre-populate any native text extracted instantly (0ms)
            pages_needing_ocr: List[int] = []
            for p_idx in range(len(pages)):
                if p_idx in pre_results:
                    self.canvas_view.set_page_ocr_result(p_idx, pre_results[p_idx])
                    self.all_pages_text[p_idx] = pre_results[p_idx].text
                else:
                    pages_needing_ocr.append(p_idx)

            self._update_aggregated_text_panel()

            if pages_needing_ocr:
                page_info = f" ({len(pages)} page{'s' if len(pages) > 1 else ''})" if len(pages) > 1 else ""
                self.lbl_status.config(
                    text=f"Loaded: {path.name}{page_info}. Running OCR on {len(pages_needing_ocr)} scanned page(s)..."
                )
                self._run_ocr_for_pages(pages_needing_ocr)
            else:
                self.lbl_status.config(
                    text=f"Loaded: {path.name}. Extracted 100% digital text directly (0ms OCR)!"
                )
                self.toast.show("Text Extracted Instantly!")
        except Exception as e:
            messagebox.showerror("Open Error", f"Could not load file:\n{e}")

    def _paste_from_clipboard(self):
        try:
            image = DocumentLoader.from_clipboard()
            self.loaded_pages = [image]
            self.current_file_path = None
            self.all_pages_text = {}
            self.canvas_view.set_document_pages([image])
            self.lbl_status.config(
                text=f"Pasted from clipboard ({image.width}x{image.height}px). Processing..."
            )
            self._run_ocr_for_pages([0])
        except Exception as e:
            self.toast.show("No image in clipboard", duration_ms=2000, success=False)

    def _run_ocr_multithreaded(self):
        if not self.loaded_pages or self.is_processing:
            return
        self._run_ocr_for_pages(list(range(len(self.loaded_pages))))

    def _run_ocr_for_pages(self, page_indices: List[int]):
        if not page_indices or self.is_processing:
            return

        self.is_processing = True
        self.btn_ocr_all.config(state="disabled")
        self.progress_bar.pack(side="right", padx=6)
        self.progress_bar.start(10)

        # Only activate loading spinner on pages actually undergoing OCR
        for idx in page_indices:
            self.canvas_view.set_page_loading(idx, True)

        def _bg_task():
            total = len(page_indices)
            completed_count = 0

            for p_idx in page_indices:
                if p_idx < len(self.loaded_pages):
                    page_img = self.loaded_pages[p_idx]
                    res = self.app.process_image(
                        source=page_img,
                        preprocess=self.preprocess_enabled.get()
                    )
                    completed_count += 1
                    self.all_pages_text[p_idx] = res.text
                    self.after(0, lambda p=p_idx, r=res, c=completed_count, t=total: self._on_page_ocr_completed(p, r, c, t))

            self.after(0, self._on_all_ocr_finished)

        threading.Thread(target=_bg_task, daemon=True).start()

    def _on_page_ocr_completed(self, page_idx: int, result: OCRResult, completed_count: int, total_pages: int):
        self.canvas_view.set_page_ocr_result(page_idx, result)
        self._update_aggregated_text_panel()
        self.lbl_status.config(text=f"Processed page {completed_count}/{total_pages}...")

    def _on_all_ocr_finished(self):
        self.is_processing = False
        self.btn_ocr_all.config(state="normal")
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.lbl_status.config(text=f"OCR complete for all {len(self.loaded_pages)} page(s). Click any box or 'Copy All Text'.")
        self.toast.show("OCR Complete!")

    def _update_aggregated_text_panel(self):
        if not self.all_pages_text:
            return
        combined = []
        for p_idx in range(len(self.loaded_pages)):
            if p_idx in self.all_pages_text:
                if len(self.loaded_pages) > 1:
                    combined.append(f"--- Page {p_idx + 1} ---\n{self.all_pages_text[p_idx]}")
                else:
                    combined.append(self.all_pages_text[p_idx])
        self.text_panel.set_custom_text("\n\n".join(combined))

    def _copy_all_document_text(self, text: Optional[str] = None):
        """Copies all text extracted from all pages in the document to clipboard."""
        full_text = self.text_panel.get_text()
        if full_text:
            self.app.copy_text_to_clipboard(full_text)
            self.toast.show(f"Copied all text ({len(full_text.split())} words)!")
            self.lbl_status.config(text=f"All {len(full_text.split())} words copied to system clipboard.")
        else:
            self.toast.show("No text to copy", success=False)

    def _on_selection_made(self, crop_box: BoundingBox):
        if self.snip_mode.get():
            page_idx = self.canvas_view.selection_page_idx
            if page_idx < len(self.loaded_pages):
                page_img = self.loaded_pages[page_idx]

                # Run Selection OCR in background thread (never blocks UI)
                def _bg_crop_ocr():
                    try:
                        res = self.app.process_image(
                            source=page_img,
                            crop_box=crop_box,
                            preprocess=self.preprocess_enabled.get()
                        )
                        if res.text:
                            self.app.copy_text_to_clipboard(res.text)
                            snippet = res.text if len(res.text) <= 30 else f"{res.text[:27]}..."
                            self.after(0, lambda: self._on_snip_completed(snippet, res.text))
                    except Exception as e:
                        self.after(0, lambda: self.toast.show(f"Snip failed: {e}", success=False))

                threading.Thread(target=_bg_crop_ocr, daemon=True).start()

    def _on_snip_completed(self, snippet: str, full_text: str):
        self.toast.show(f"Snip Copied: '{snippet}'")
        self.lbl_status.config(text=f"Snip Copied '{full_text}'")

    def _on_box_clicked(self, block: TextBlock):
        """Direct Copy From Image: copies clicked word/line to clipboard."""
        if block and block.text:
            self.app.copy_text_to_clipboard(block.text)
            snippet = block.text if len(block.text) <= 30 else f"{block.text[:27]}..."
            self.toast.show(f"Copied: '{snippet}'")
            self.lbl_status.config(text=f"Copied '{block.text}' to clipboard.")

    def _toggle_snip_mode(self):
        is_active = not self.snip_mode.get()
        self.snip_mode.set(is_active)
        if is_active:
            self.btn_snip.config(bg=DARK_THEME["accent"], fg="#11111b")
            self.toast.show("Snip & Copy Active: Drag over any page to auto-copy!")
            self.lbl_status.config(text="Snip & Copy mode: Drag a rectangle over any page to immediately copy its text.")
        else:
            self.btn_snip.config(bg=DARK_THEME["surface_light"], fg=DARK_THEME["text_primary"])
            self.lbl_status.config(text="Snip & Copy deactivated.")

    def _on_engine_change(self, event):
        new_engine = self.engine_var.get()
        self.app = OCRApp(engine_name=new_engine)
        self.toast.show(f"Switched engine to {new_engine}")
        if self.loaded_pages:
            self._run_ocr_multithreaded()
