from abc import ABC, abstractmethod
from pathlib import Path
from typing import Union
from core.models import OCRResult


class BaseExporter(ABC):
    """
    Abstract base class for all file and memory exporters.
    """

    def __init__(self, file_extension: str):
        self.file_extension = file_extension.lstrip(".")

    @abstractmethod
    def export(self, result: OCRResult) -> str:
        """Serializes the OCRResult into the target format string."""
        pass

    def save_to_file(self, result: OCRResult, output_path: Union[str, Path]) -> Path:
        """Exports the OCRResult and saves it to a file with proper UTF-8 encoding."""
        path = Path(output_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)

        content = self.export(result)
        path.write_text(content, encoding="utf-8")
        return path
