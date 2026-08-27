from typing import Dict, Type, Optional
from pathlib import Path

from exporters.base import BaseExporter
from exporters.text_exporter import TextExporter
from exporters.json_exporter import JSONExporter
from exporters.md_exporter import MarkdownExporter


class ExporterFactory:
    """Factory and registry for format exporters."""

    _REGISTRY: Dict[str, Type[BaseExporter]] = {
        "txt": TextExporter,
        "text": TextExporter,
        "json": JSONExporter,
        "md": MarkdownExporter,
        "markdown": MarkdownExporter,
    }

    @classmethod
    def get_exporter(cls, format_type: Optional[str] = None, output_path: Optional[Path] = None) -> BaseExporter:
        """
        Infers the best exporter either from explicit format string or output file extension.
        Defaults to TextExporter.
        """
        if format_type:
            clean = format_type.lower().strip().lstrip(".")
            if clean in cls._REGISTRY:
                return cls._REGISTRY[clean]()

        if output_path:
            ext = Path(output_path).suffix.lower().lstrip(".")
            if ext in cls._REGISTRY:
                return cls._REGISTRY[ext]()

        return TextExporter()
