from typing import Optional, Union, BinaryIO, List
from pathlib import Path
from PIL import Image
import numpy as np

from core.models import OCRResult, BoundingBox
from core.image_loader import ImageLoader
from ocr_engine.factory import OCREngineFactory
from ocr_engine.base import BaseOCREngine
from preprocessor.image_filters import ImagePreprocessor
from exporters.factory import ExporterFactory


class HeadlessOCRService:
    """
    Lightweight, standalone OCR engine service designed specifically for CLI,
    AI pipelines, MCP servers, and background agents.
    Has zero GUI or Tkinter dependencies.
    """

    def __init__(self, engine_name: Optional[str] = "rapidocr"):
        self.engine: BaseOCREngine = OCREngineFactory.create_engine(engine_name)

    def extract_text(
        self,
        source: Union[str, Path, bytes, BinaryIO, Image.Image, np.ndarray],
        crop_box: Optional[Union[BoundingBox, tuple]] = None,
        preprocess: bool = False,
        binarize: bool = False,
        contrast_boost: bool = False,
        languages: Optional[List[str]] = None,
    ) -> str:
        """Runs OCR and returns pure extracted text string directly."""
        result = self.process(
            source=source,
            crop_box=crop_box,
            preprocess=preprocess,
            binarize=binarize,
            contrast_boost=contrast_boost,
            languages=languages
        )
        return result.text

    def process(
        self,
        source: Union[str, Path, bytes, BinaryIO, Image.Image, np.ndarray],
        crop_box: Optional[Union[BoundingBox, tuple]] = None,
        preprocess: bool = False,
        binarize: bool = False,
        contrast_boost: bool = False,
        languages: Optional[List[str]] = None,
        output_path: Optional[Union[str, Path]] = None,
        format_type: Optional[str] = None
    ) -> OCRResult:
        """Runs OCR and returns structured OCRResult domain object."""
        # 1. Ingest image from path, bytes, or PIL Image
        image = ImageLoader.load(source)

        # 2. Apply sub-region crop if requested
        if crop_box:
            if isinstance(crop_box, BoundingBox):
                coords = (crop_box.x1, crop_box.y1, crop_box.x2, crop_box.y2)
            else:
                coords = tuple(crop_box)
            if coords[2] > coords[0] and coords[3] > coords[1]:
                image = image.crop(coords)

        # 3. Apply preprocessing if requested
        if preprocess or binarize or contrast_boost:
            image = ImagePreprocessor.apply_standard_pipeline(
                image,
                contrast_boost=contrast_boost or preprocess,
                binarize=binarize,
                grayscale=True
            )

        # 4. Run OCR engine
        result = self.engine.process_image(image, languages=languages)

        # 5. Export to disk if path provided
        if output_path:
            exporter = ExporterFactory.get_exporter(format_type=format_type, output_path=Path(output_path))
            exporter.save_to_file(result, output_path)

        return result
