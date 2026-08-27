from typing import Optional, Union, BinaryIO, List
from pathlib import Path
from PIL import Image
import numpy as np

from core.models import OCRResult, TextBlock, BoundingBox
from core.image_loader import DocumentLoader, ImageLoader
from ocr_engine.factory import OCREngineFactory
from ocr_engine.base import BaseOCREngine
from preprocessor.image_filters import ImagePreprocessor
from exporters.factory import ExporterFactory


class HeadlessOCRService:
    """
    Lightweight, standalone OCR engine service designed specifically for CLI,
    AI pipelines, MCP servers, and background agents.
    Supports Images, PDFs (multi-page), DOCX, and PPTX documents.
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
        use_native_text_first: bool = True
    ) -> str:
        """Runs extraction and returns pure text string directly."""
        # Check if source is a digital document (PDF/DOCX/PPTX) with native text
        if use_native_text_first and isinstance(source, (str, Path)):
            native_text = DocumentLoader.extract_native_document_text(source)
            if native_text and len(native_text.strip()) > 10:
                return native_text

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
        """Processes images or multi-page documents and returns structured OCRResult."""
        # 1. Ingest all pages/frames as images
        if isinstance(source, (str, Path)):
            path = Path(source).resolve()
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")
            pages = DocumentLoader.load_all_pages_as_images(path)
        else:
            pages = [DocumentLoader.load_single_image(source)]

        all_blocks: List[TextBlock] = []
        total_duration = 0.0
        max_w = 0
        total_h = 0

        for page_idx, image in enumerate(pages, 1):
            # Apply crop if requested (only on single page)
            if crop_box and len(pages) == 1:
                if isinstance(crop_box, BoundingBox):
                    coords = (crop_box.x1, crop_box.y1, crop_box.x2, crop_box.y2)
                else:
                    coords = tuple(crop_box)
                if coords[2] > coords[0] and coords[3] > coords[1]:
                    image = image.crop(coords)

            # Apply preprocessing filters
            if preprocess or binarize or contrast_boost:
                image = ImagePreprocessor.apply_standard_pipeline(
                    image,
                    contrast_boost=contrast_boost or preprocess,
                    binarize=binarize,
                    grayscale=True
                )

            res = self.engine.process_image(image, languages=languages)
            total_duration += res.duration_seconds
            max_w = max(max_w, res.image_width)
            total_h += res.image_height

            # Offset block coordinates and line numbers if multi-page
            for block in res.blocks:
                block.line_number += len(all_blocks)
                all_blocks.append(block)

        combined_result = OCRResult(
            blocks=all_blocks,
            image_width=max_w,
            image_height=total_h,
            duration_seconds=total_duration,
            engine_name=self.engine.name
        )

        # 2. Export to disk if path provided
        if output_path:
            exporter = ExporterFactory.get_exporter(format_type=format_type, output_path=Path(output_path))
            exporter.save_to_file(combined_result, output_path)

        return combined_result
