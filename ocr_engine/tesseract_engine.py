import time
import shutil
from pathlib import Path
from typing import Optional, List
from PIL import Image

from ocr_engine.base import BaseOCREngine
from core.models import OCRResult, TextBlock, BoundingBox


class TesseractEngine(BaseOCREngine):
    """
    Tesseract OCR engine wrapper using pytesseract.
    Automatically detects standard Windows and Linux installation paths.
    """

    COMMON_WINDOWS_PATHS = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\Anike\AppData\Local\Tesseract-OCR\tesseract.exe",
    ]

    def __init__(self):
        super().__init__(name="Tesseract")
        self._configure_binary_path()

    def _configure_binary_path(self):
        """Attempts to locate the tesseract executable on Windows or Linux."""
        try:
            import pytesseract
            if shutil.which("tesseract"):
                return

            # Check standard Windows paths if not in PATH
            for p in self.COMMON_WINDOWS_PATHS:
                if Path(p).exists():
                    pytesseract.pytesseract.tesseract_cmd = p
                    return
        except ImportError:
            pass

    def is_available(self) -> bool:
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def process_image(
        self,
        image: Image.Image,
        languages: Optional[List[str]] = None
    ) -> OCRResult:
        import pytesseract
        from pytesseract import Output

        start_time = time.time()
        lang_str = "+".join(languages) if languages else "eng"

        data = pytesseract.image_to_data(
            image,
            lang=lang_str,
            output_type=Output.DICT
        )

        blocks: List[TextBlock] = []
        n_boxes = len(data["text"])

        for i in range(n_boxes):
            word_text = data["text"][i].strip()
            conf_val = float(data["conf"][i])

            if word_text and conf_val > 0:
                x = data["left"][i]
                y = data["top"][i]
                w = data["width"][i]
                h = data["height"][i]
                box = BoundingBox(x1=x, y1=y, x2=x + w, y2=y + h)
                blocks.append(
                    TextBlock(
                        text=word_text,
                        confidence=conf_val / 100.0,
                        box=box,
                        line_number=data["line_num"][i]
                    )
                )

        duration = time.time() - start_time
        return OCRResult(
            blocks=blocks,
            image_width=image.width,
            image_height=image.height,
            duration_seconds=duration,
            engine_name=self.name
        )
