import time
from typing import Optional, List
from PIL import Image
import numpy as np

from ocr_engine.base import BaseOCREngine
from core.models import OCRResult, TextBlock, BoundingBox


class RapidOCREngine(BaseOCREngine):
    """
    RapidOCR engine backend using ONNX runtime.
    Fast, highly optimized, and runs on CPU or GPU without external binaries.
    """

    def __init__(self):
        super().__init__(name="RapidOCR")
        self._engine = None

    def _get_engine(self):
        if self._engine is None:
            from rapidocr_onnxruntime import RapidOCR
            self._engine = RapidOCR()
        return self._engine

    def is_available(self) -> bool:
        try:
            from rapidocr_onnxruntime import RapidOCR
            return True
        except Exception:
            return False

    def process_image(
        self,
        image: Image.Image,
        languages: Optional[List[str]] = None
    ) -> OCRResult:
        engine = self._get_engine()
        start_time = time.time()

        img_np = np.array(image)
        # RapidOCR returns: (result_list, elapse_list)
        # Each item in result_list: [box_points, text, confidence]
        # box_points is [[x1,y1], [x2,y1], [x2,y2], [x1,y2]]
        ocr_res, _ = engine(img_np)

        blocks: List[TextBlock] = []
        if ocr_res:
            for idx, item in enumerate(ocr_res, start=1):
                poly_pts, text_val, conf_val = item
                box = BoundingBox.from_polygon([[int(p[0]), int(p[1])] for p in poly_pts])
                blocks.append(
                    TextBlock(
                        text=str(text_val).strip(),
                        confidence=float(conf_val),
                        box=box,
                        line_number=idx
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
