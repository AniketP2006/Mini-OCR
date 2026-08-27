from exporters.base import BaseExporter
from core.models import OCRResult


class TextExporter(BaseExporter):
    """Exports OCRResult as plain text (.txt)."""

    def __init__(self):
        super().__init__(file_extension="txt")

    def export(self, result: OCRResult) -> str:
        return result.text
