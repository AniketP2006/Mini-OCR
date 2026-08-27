from typing import Union, BinaryIO, Optional, List, Dict, Tuple, Callable
from pathlib import Path
from PIL import Image
import numpy as np

from core.models import OCRResult, BoundingBox
from core.image_loader import ImageLoader
from core.clipboard import ClipboardService
from ocr_engine.factory import OCREngineFactory
from ocr_engine.base import BaseOCREngine
from preprocessor.image_filters import ImagePreprocessor
from exporters.factory import ExporterFactory


class OCRApp:
    """
    Main Service Facade and orchestrator for the OCR application.
    Can be used programmatically in scripts, APIs, or GUI layers.
    """

    def __init__(self, engine_name: Optional[str] = None):
        self.engine: BaseOCREngine = OCREngineFactory.create_engine(engine_name)
        self.clipboard = ClipboardService()

    def process_image(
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
        """
        Loads an image, optionally crops and preprocesses it, runs OCR, and optionally saves the output.
        """
        # 1. Ingest image
        image = ImageLoader.load(source)

        # 2. Apply crop if specified (x1, y1, x2, y2)
        if crop_box:
            if isinstance(crop_box, BoundingBox):
                coords = (crop_box.x1, crop_box.y1, crop_box.x2, crop_box.y2)
            else:
                coords = tuple(crop_box)
            # Ensure valid non-zero crop area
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

        # 5. Export to file if output path provided
        if output_path:
            exporter = ExporterFactory.get_exporter(format_type=format_type, output_path=Path(output_path))
            exporter.save_to_file(result, output_path)

        return result

    def process_pages_multithreaded(
        self,
        pages: List[Image.Image],
        preprocess: bool = False,
        callback: Optional[Callable[[int, OCRResult], None]] = None
    ) -> Dict[int, OCRResult]:
        """
        Executes OCR across multiple pages concurrently using ThreadPoolExecutor.
        Calls callback(page_idx, result) as each page completes.
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import os

        results: Dict[int, OCRResult] = {}
        max_workers = min(len(pages), max(1, os.cpu_count() or 4))

        def _worker(idx: int, page_img: Image.Image) -> Tuple[int, OCRResult]:
            # Create thread-safe instance if needed
            res = self.process_image(source=page_img, preprocess=preprocess)
            return idx, res

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_idx = {
                executor.submit(_worker, idx, page): idx
                for idx, page in enumerate(pages)
            }
            for future in as_completed(future_to_idx):
                idx, res = future.result()
                results[idx] = res
                if callback:
                    callback(idx, res)

        return results

    def copy_text_to_clipboard(self, text: str) -> bool:
        """Copies given text to system clipboard."""
        return self.clipboard.copy_text(text)

    def export_result(
        self,
        result: OCRResult,
        output_path: Union[str, Path],
        format_type: Optional[str] = None
    ) -> Path:
        """Saves an existing OCRResult to a designated file format."""
        exporter = ExporterFactory.get_exporter(format_type=format_type, output_path=Path(output_path))
        return exporter.save_to_file(result, output_path)
