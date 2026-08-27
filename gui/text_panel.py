import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Callable
from pathlib import Path

from core.models import OCRResult
from exporters.factory import ExporterFactory
from gui.styles import DARK_THEME, FONT_MAIN, FONT_BOLD, FONT_MONO


class TextResultPanel(tk.Frame):
    """
    Side panel displaying extracted text in an editable dark text area,
    along with confidence metrics, quick copy, and multi-format save actions.
    """

    def __init__(
        self,
        parent,
        on_copy_click: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        super().__init__(parent, bg=DARK_THEME["surface"], padx=12, pady=12, **kwargs)
        self.on_copy_click = on_copy_click
        self.current_result: Optional[OCRResult] = None

        self._build_ui()

    def _build_ui(self):
        # 1. Header Toolbar
        header_frame = tk.Frame(self, bg=DARK_THEME["surface"])
        header_frame.pack(fill="x", pady=(0, 8))

        lbl_title = tk.Label(
            header_frame,
            text="Extracted Text",
            font=FONT_BOLD,
            fg=DARK_THEME["text_primary"],
            bg=DARK_THEME["surface"]
        )
        lbl_title.pack(side="left")

        # Copy All Button
        self.btn_copy = tk.Button(
            header_frame,
            text="📋 Copy All",
            font=FONT_MAIN,
            bg=DARK_THEME["surface_light"],
            fg=DARK_THEME["text_primary"],
            activebackground=DARK_THEME["accent"],
            activeforeground="#11111b",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._handle_copy_all
        )
        self.btn_copy.pack(side="right", padx=(4, 0))

        # Save Button
        self.btn_save = tk.Button(
            header_frame,
            text="💾 Save As...",
            font=FONT_MAIN,
            bg=DARK_THEME["accent"],
            fg="#11111b",
            activebackground=DARK_THEME["accent_hover"],
            activeforeground="#11111b",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._handle_save_dialog
        )
        self.btn_save.pack(side="right")

        # 2. Text Editor Area
        text_frame = tk.Frame(self, bg=DARK_THEME["bg_dark"])
        text_frame.pack(fill="both", expand=True)

        self.scrollbar = tk.Scrollbar(text_frame)
        self.scrollbar.pack(side="right", fill="y")

        self.text_editor = tk.Text(
            text_frame,
            wrap="word",
            bg=DARK_THEME["bg_dark"],
            fg=DARK_THEME["text_primary"],
            insertbackground=DARK_THEME["accent"],
            selectbackground=DARK_THEME["surface_light"],
            selectforeground=DARK_THEME["text_primary"],
            font=FONT_MONO,
            relief="flat",
            padx=10,
            pady=10,
            yscrollcommand=self.scrollbar.set
        )
        self.text_editor.pack(fill="both", expand=True)
        self.scrollbar.config(command=self.text_editor.yview)

        # 3. Status / Stats Bar
        self.stats_frame = tk.Frame(self, bg=DARK_THEME["surface"])
        self.stats_frame.pack(fill="x", pady=(8, 0))

        self.lbl_stats = tk.Label(
            self.stats_frame,
            text="Words: 0 | Confidence: -- | Time: --",
            font=("Segoe UI", 10),
            fg=DARK_THEME["text_muted"],
            bg=DARK_THEME["surface"]
        )
        self.lbl_stats.pack(side="left")

    def set_result(self, result: OCRResult):
        """Populates the text editor and stats from OCRResult."""
        self.current_result = result
        self.text_editor.config(state="normal")
        self.text_editor.delete("1.0", tk.END)
        self.text_editor.insert(tk.END, result.text)
        self.text_editor.config(state="disabled")

        conf_pct = f"{result.average_confidence * 100:.1f}%" if result.average_confidence > 0 else "N/A"
        time_str = f"{result.duration_seconds:.2f}s"
        self.lbl_stats.config(
            text=f"Words: {result.word_count}  |  Confidence: {conf_pct}  |  Time: {time_str}"
        )

    def set_custom_text(self, text: str):
        """Overrides editor content with multi-page aggregated document text."""
        self.text_editor.config(state="normal")
        self.text_editor.delete("1.0", tk.END)
        self.text_editor.insert(tk.END, text)
        self.text_editor.config(state="disabled")
        word_cnt = len(text.split())
        self.lbl_stats.config(
            text=f"Total Document Words: {word_cnt}"
        )

    def get_text(self) -> str:
        """Returns current editor text."""
        return self.text_editor.get("1.0", tk.END).strip()

    def _handle_copy_all(self):
        text = self.get_text()
        if text and self.on_copy_click:
            self.on_copy_click(text)

    def _handle_save_dialog(self):
        if not self.current_result:
            messagebox.showinfo("Save", "No OCR text to save.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Save OCR Output",
            defaultextension=".txt",
            filetypes=[
                ("Text File (*.txt)", "*.txt"),
                ("JSON Data (*.json)", "*.json"),
                ("Markdown Document (*.md)", "*.md"),
                ("All Files (*.*)", "*.*")
            ]
        )

        if file_path:
            try:
                exporter = ExporterFactory.get_exporter(output_path=Path(file_path))
                exporter.save_to_file(self.current_result, file_path)
                messagebox.showinfo("Success", f"File saved successfully to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save file:\n{e}")
