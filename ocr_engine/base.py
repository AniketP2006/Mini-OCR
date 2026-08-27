from abc import ABC, abstractmethod
from typing import Union, BinaryIO, Optional
from pathlib import Path
from PIL import Image
import numpy as np

from core.models import OCRResult
from core.image_loader import ImageLoader


class BaseOCREngine(ABC):
    """
    Abstract base class for all pluggable OCR engine backends.
    Any OCR backend (RapidOCR, EasyOCR, Tesseract, etc.) must implement this interface.
    """

    def __init__(self, name: str = "BaseEngine"):
        self.name = name

    @abstractmethod
    def is_available(self) -> bool:
        """Checks if the required engine libraries/dependencies are installed and operational."""
        pass

    @abstractmethod
    def process_image(
        self,
        image: Image.Image,
        languages: Optional[list] = None
    ) -> OCRResult:
        """
        Executes OCR on the provided PIL Image.
        Returns a standardized OCRResult domain object.
        """
        pass

    def run(
        self,
        source: Union[str, Path, bytes, BinaryIO, Image.Image, np.ndarray],
        languages: Optional[list] = None
    ) -> OCRResult:
        """Helper method that normalizes the input source and delegates to process_image."""
        pil_image = ImageLoader.load(source)
        return self.process_image(pil_image, languages=languages)
