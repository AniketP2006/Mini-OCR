from typing import Optional
import pyperclip


class ClipboardService:
    """
    Manages text and image clipboard operations across Windows and Linux.
    """

    @staticmethod
    def copy_text(text: str) -> bool:
        """Copies text to the system clipboard."""
        if text is None:
            return False
        try:
            pyperclip.copy(text)
            return True
        except Exception:
            return False

    @staticmethod
    def get_text() -> Optional[str]:
        """Retrieves text from the system clipboard."""
        try:
            return pyperclip.paste()
        except Exception:
            return None
