from exporters.base import BaseExporter
from core.models import OCRResult


class JSONExporter(BaseExporter):
    """Exports OCRResult as structured JSON with bounding boxes and confidence metrics (.json)."""

    def __init__(self, indent: int = 2):
        super().__init__(file_extension="json")
        self.indent = indent

    def export(self, result: OCRResult) -> str:
        return result.to_json(indent=self.indent)
