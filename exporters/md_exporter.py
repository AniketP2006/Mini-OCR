from exporters.base import BaseExporter
from core.models import OCRResult


class MarkdownExporter(BaseExporter):
    """Exports OCRResult as formatted Markdown document (.md)."""

    def __init__(self):
        super().__init__(file_extension="md")

    def export(self, result: OCRResult) -> str:
        lines = [
            "# OCR Extracted Document",
            "",
            "## Summary Metrics",
            f"- **Engine**: {result.engine_name}",
            f"- **Average Confidence**: {result.average_confidence * 100:.1f}%",
            f"- **Word Count**: {result.word_count}",
            f"- **Processing Time**: {result.duration_seconds:.3f}s",
            f"- **Dimensions**: {result.image_width}x{result.image_height}px",
            "",
            "---",
            "",
            "## Extracted Content",
            "",
            result.text,
            ""
        ]
        return "\n".join(lines)
