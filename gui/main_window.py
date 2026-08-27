import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional
from pathlib import Path
from PIL import Image


def enable_high_dpi_awareness():
    """
    Enables native per-monitor High-DPI awareness on Windows and configures
    proper font/canvas scaling on Linux to prevent blurry, low-resolution rendering.
    """
    if sys.platform.startswith("win"):
        # Windows Per-Monitor DPI awareness (v2 preferred, v1 fallback)
        try:
            import ctypes
            # PROCESS_PER_MONITOR_DPI_AWARE_V2 = 2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


from core.app import OCRApp
from core.models import BoundingBox, TextBlock, OCRResult
from core.image_loader import ImageLoader
from ocr_engine.factory import OCREngineFactory
from gui.canvas_view import ImageCanvasView
from gui.text_panel import TextResultPanel
from gui.toast import ToastNotification
from gui.styles import DARK_THEME, FONT_MAIN, FONT_BOLD, FONT_TITLE


class MainWindow(tk.Tk):
    """
    Main application window for Desktop OCR Studio.
    Provides sleek modern dark UI, drag & drop, selection/crop overlay,
    direct click-to-copy from image, Snip-to-Copy tool, and multi-format saving.
    """

    def __init__(self):
        # Enable OS-level High-DPI awareness before Tk initialization
        enable_high_dpi_awareness()

        super().__init__()

        # Linux / X11 & Wayland High-DPI font scaling calculation
        if sys.platform.startswith("linux"):
            try:
                screen_dpi = self.winfo_fpixels('1i')
                scaling_factor = screen_dpi / 72.0
                self.tk.call('tk', 'scaling', scaling_factor)
            except Exception:
                pass

        self.title("Mini_OCR Studio")
        self.geometry("1100x700")
        self.minsize(800, 550)
        self.configure(bg=DARK_THEME["bg_dark"])

        # Set Window Icon
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
        if icon_path.exists():
            try:
                self.iconbitmap(default=str(icon_path))
            except Exception:
                pass

        # Core app facade
        self.app = OCRApp()
        self.current_image: Optional[Image.Image] = None
        self.current_image_path: Optional[Path] = None

        # Mode flags
        self.snip_mode = tk.BooleanVar(value=False)
        self.preprocess_enabled = tk.BooleanVar(value=False)
        self.binarize_enabled = tk.BooleanVar(value=False)

        self.toast = ToastNotification(self)

        self._build_ui()
        self._setup_keybindings()

    def _build_ui(self):
        # 1. Top Header Toolbar
        self.toolbar = tk.Frame(self, bg=DARK_THEME["surface"], padx=16, pady=10)
        self.toolbar.pack(fill="x", side="top")

        # App Title
        lbl_app = tk.Label(
            self.toolbar,
            text="⚡ Mini_OCR",
            font=FONT_TITLE,
            fg=DARK_THEME["accent"],
            bg=DARK_THEME["surface"]
        )
        lbl_app.pack(side="left", padx=(0, 20))

        # Open File Button
        self.btn_open = tk.Button(
            self.toolbar,
            text="📂 Open Image",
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
        self.btn_paste.pack(side="left", padx=(0, 16))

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
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._toggle_snip_mode
        )
        self.btn_snip.pack(side="left", padx=(0, 6))

        # Run OCR Full Button
        self.btn_ocr_all = tk.Button(
            self.toolbar,
            text="🔍 OCR Whole Image",
            font=FONT_BOLD,
            bg=DARK_THEME["accent"],
            fg="#11111b",
            activebackground=DARK_THEME["accent_hover"],
            activeforeground="#11111b",
            relief="flat",
            padx=14,
            pady=4,
            cursor="hand2",
            command=self._run_ocr_full
        )
        self.btn_ocr_all.pack(side="left", padx=(0, 6))

        # OCR Selection Button
        self.btn_ocr_sel = tk.Button(
            self.toolbar,
            text="⚡ OCR Selection",
            font=FONT_MAIN,
            bg=DARK_THEME["surface_light"],
            fg=DARK_THEME["text_primary"],
            activebackground=DARK_THEME["accent"],
            activeforeground="#11111b",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._run_ocr_selection
        )
        self.btn_ocr_sel.pack(side="left", padx=(0, 16))

        # Preprocessing Toggles
        chk_pre = tk.Checkbutton(
            self.toolbar,
            text="Enhance Contrast",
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

        # Left: Interactive Canvas
        self.canvas_view = ImageCanvasView(
            self.main_split,
            on_box_click=self._on_box_clicked,
            on_selection_complete=self._on_selection_made
        )
        self.main_split.add(self.canvas_view, minsize=350)

        # Right: Extracted Text Panel
        self.text_panel = TextResultPanel(
            self.main_split,
            on_copy_click=self._on_copy_text
        )
        self.main_split.add(self.text_panel, minsize=300)

        # 3. Bottom Status Bar
        self.status_bar = tk.Frame(self, bg=DARK_THEME["surface"], padx=16, pady=6)
        self.status_bar.pack(fill="x", side="bottom")

        self.lbl_status = tk.Label(
            self.status_bar,
            text="Ready. Open an image or press Ctrl+V to paste screenshot. Tip: Click any word on the image to copy it directly!",
            font=("Segoe UI", 10),
            fg=DARK_THEME["text_secondary"],
            bg=DARK_THEME["surface"]
        )
        self.lbl_status.pack(side="left")

    def _setup_keybindings(self):
        self.bind("<Control-v>", lambda e: self._paste_from_clipboard())
        self.bind("<Control-V>", lambda e: self._paste_from_clipboard())
        self.bind("<Control-o>", lambda e: self._open_file_dialog())
        self.bind("<Control-O>", lambda e: self._open_file_dialog())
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
            pages = DocumentLoader.load_all_pages_as_images(path)
            if not pages:
                # Check for digital text only
                native_text = DocumentLoader.extract_native_document_text(path)
                if native_text:
                    self.text_panel.set_result(OCRResult(blocks=[TextBlock(text=native_text, confidence=1.0)]))
                    self.lbl_status.config(text=f"Loaded digital text from: {path.name}")
                    return
                raise ValueError("Could not extract pages or images from file.")

            self.loaded_pages = pages
            self.current_image_path = path
            self.current_image = pages[0]
            self.canvas_view.set_document_pages(pages, page_index=0)

            page_info = f" ({len(pages)} page{'s' if len(pages) > 1 else ''})" if len(pages) > 1 else ""
            self.lbl_status.config(
                text=f"Loaded: {path.name}{page_info}. Running OCR..."
            )
            # Auto-run OCR on open
            self._run_ocr_full()
        except Exception as e:
            messagebox.showerror("Open Error", f"Could not load file:\n{e}")

    def _paste_from_clipboard(self):
        try:
            image = ImageLoader.from_clipboard()
            self.current_image = image
            self.current_image_path = None
            self.canvas_view.set_image(image)
            self.lbl_status.config(
                text=f"Pasted from clipboard ({image.width}x{image.height}px). Running OCR..."
            )
            self._run_ocr_full()
        except Exception as e:
            self.toast.show("No image in clipboard", duration_ms=2000, success=False)

    def _run_ocr_full(self):
        if self.current_image is None:
            messagebox.showinfo("OCR", "Please open or paste an image first.")
            return

        self.lbl_status.config(text="Processing OCR...")
        self.update_idletasks()

        try:
            result = self.app.process_image(
                source=self.current_image,
                preprocess=self.preprocess_enabled.get()
            )
            self.canvas_view.set_ocr_result(result)
            self.text_panel.set_result(result)
            self.lbl_status.config(
                text=f"Completed in {result.duration_seconds:.2f}s. Click any bounding box on the image to copy!"
            )
        except Exception as e:
            messagebox.showerror("OCR Error", f"Failed to run OCR:\n{e}")
            self.lbl_status.config(text="OCR failed.")

    def _run_ocr_selection(self):
        crop_box = self.canvas_view.get_selected_crop_box()
        if not crop_box or self.current_image is None:
            messagebox.showinfo("Selection OCR", "Please draw a selection box over the image first.")
            return

        self._execute_crop_ocr(crop_box, auto_copy=False)

    def _execute_crop_ocr(self, crop_box: BoundingBox, auto_copy: bool = False):
        try:
            result = self.app.process_image(
                source=self.current_image,
                crop_box=crop_box,
                preprocess=self.preprocess_enabled.get()
            )
            self.text_panel.set_result(result)

            if auto_copy and result.text:
                self.app.copy_text_to_clipboard(result.text)
                self.toast.show(f"Snip Copied: '{result.text[:30]}...'" if len(result.text) > 30 else f"Snip Copied: '{result.text}'")

            self.lbl_status.config(text=f"Selection OCR completed in {result.duration_seconds:.2f}s.")
        except Exception as e:
            messagebox.showerror("OCR Error", f"Selection OCR failed:\n{e}")

    def _on_selection_made(self, crop_box: BoundingBox):
        if self.snip_mode.get():
            # If in Snip & Copy mode, immediately OCR the selection and copy to clipboard!
            self._execute_crop_ocr(crop_box, auto_copy=True)

    def _on_box_clicked(self, block: TextBlock):
        """Direct Copy From Image: copies clicked word/line to clipboard."""
        if block and block.text:
            self.app.copy_text_to_clipboard(block.text)
            snippet = block.text if len(block.text) <= 30 else f"{block.text[:27]}..."
            self.toast.show(f"Copied: '{snippet}'")
            self.lbl_status.config(text=f"Copied '{block.text}' to clipboard.")

    def _on_copy_text(self, text: str):
        self.app.copy_text_to_clipboard(text)
        self.toast.show("All text copied to clipboard!")
        self.lbl_status.config(text="All text copied to clipboard.")

    def _toggle_snip_mode(self):
        is_active = not self.snip_mode.get()
        self.snip_mode.set(is_active)
        if is_active:
            self.btn_snip.config(bg=DARK_THEME["accent"], fg="#11111b")
            self.toast.show("Snip & Copy Active: Drag over any text to auto-copy!")
            self.lbl_status.config(text="Snip & Copy mode: Drag a rectangle over any image area to immediately copy its text.")
        else:
            self.btn_snip.config(bg=DARK_THEME["surface_light"], fg=DARK_THEME["text_primary"])
            self.lbl_status.config(text="Snip & Copy deactivated.")

    def _on_engine_change(self, event):
        new_engine = self.engine_var.get()
        self.app = OCRApp(engine_name=new_engine)
        self.toast.show(f"Switched engine to {new_engine}")
        if self.current_image:
            self._run_ocr_full()
