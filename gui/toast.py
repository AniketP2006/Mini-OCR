import tkinter as tk
from typing import Optional
from gui.styles import DARK_THEME, FONT_BOLD


class ToastNotification:
    """
    Floating animated toast notification for visual feedback (e.g. 'Copied to Clipboard!').
    """

    def __init__(self, parent: tk.Widget):
        self.parent = parent
        self._toast_window: Optional[tk.Toplevel] = None
        self._after_id: Optional[str] = None

    def show(self, message: str, duration_ms: int = 1800, success: bool = True):
        """Displays a non-intrusive notification overlay near the top-center of the window."""
        if self._toast_window and self._toast_window.winfo_exists():
            if self._after_id:
                self.parent.after_cancel(self._after_id)
            self._toast_window.destroy()

        toast = tk.Toplevel(self.parent)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        self._toast_window = toast

        bg_color = DARK_THEME["success"] if success else DARK_THEME["danger"]
        fg_color = "#11111b"

        frame = tk.Frame(
            toast,
            bg=bg_color,
            padx=16,
            pady=8,
            highlightthickness=1,
            highlightbackground="#ffffff"
        )
        frame.pack(fill="both", expand=True)

        label = tk.Label(
            frame,
            text=f"✓  {message}" if success else f"✕  {message}",
            bg=bg_color,
            fg=fg_color,
            font=FONT_BOLD
        )
        label.pack()

        # Center toast relative to parent window
        self.parent.update_idletasks()
        p_x = self.parent.winfo_rootx()
        p_y = self.parent.winfo_rooty()
        p_w = self.parent.winfo_width()

        t_w = label.winfo_reqwidth() + 40
        t_h = label.winfo_reqheight() + 20
        pos_x = p_x + (p_w // 2) - (t_w // 2)
        pos_y = p_y + 60

        toast.geometry(f"{t_w}x{t_h}+{pos_x}+{pos_y}")

        # Auto-dismiss
        self._after_id = self.parent.after(duration_ms, self._dismiss)

    def _dismiss(self):
        if self._toast_window and self._toast_window.winfo_exists():
            self._toast_window.destroy()
            self._toast_window = None
