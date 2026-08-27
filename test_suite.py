"""
End-to-End Test & Verification Suite for Desktop OCR Application
"""
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from core.models import BoundingBox, TextBlock, OCRResult
from core.image_loader import ImageLoader
from core.app import OCRApp
from exporters.factory import ExporterFactory
from preprocessor.image_filters import ImagePreprocessor


class TestOCRApplication(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Create a synthetic image with distinct text for automated testing
        cls.test_dir = Path("test_artifacts")
        cls.test_dir.mkdir(exist_ok=True)
        cls.test_image_path = cls.test_dir / "synthetic_test.png"

        # Generate 400x150 white image with clean black text
        img = Image.new("RGB", (400, 150), color="white")
        draw = ImageDraw.Draw(img)
        draw.text((30, 30), "HELLO WORLD", fill="black")
        draw.text((30, 70), "INVOICE #98765", fill="black")
        img.save(cls.test_image_path)

    def test_01_bounding_box_hit_testing(self):
        """Test BoundingBox geometry and click collision detection for Direct Copy."""
        box = BoundingBox(x1=20, y1=20, x2=150, y2=60)
        self.assertEqual(box.width, 130)
        self.assertEqual(box.height, 40)
        self.assertTrue(box.contains_point(50, 40))   # Inside
        self.assertFalse(box.contains_point(10, 10))  # Outside
        self.assertFalse(box.contains_point(200, 50)) # Outside

    def test_02_image_loader(self):
        """Test loading from path, PIL Image, and byte stream."""
        img_from_path = ImageLoader.load(self.test_image_path)
        self.assertEqual(img_from_path.size, (400, 150))

        raw_bytes = self.test_image_path.read_bytes()
        img_from_bytes = ImageLoader.load(raw_bytes)
        self.assertEqual(img_from_bytes.size, (400, 150))

    def test_03_preprocessor(self):
        """Test contrast and grayscale filters."""
        img = ImageLoader.load(self.test_image_path)
        processed = ImagePreprocessor.apply_standard_pipeline(img, grayscale=True, contrast_boost=True)
        self.assertIsNotNone(processed)
        self.assertEqual(processed.size, (400, 150))

    def test_04_rapidocr_extraction(self):
        """Test actual OCR text extraction using default RapidOCR ONNX backend."""
        app = OCRApp(engine_name="rapidocr")
        result = app.process_image(self.test_image_path)

        self.assertIsInstance(result, OCRResult)
        self.assertGreater(len(result.blocks), 0)
        self.assertTrue("HELLO" in result.text.upper() or "WORLD" in result.text.upper() or "98765" in result.text)

    def test_05_crop_area_ocr(self):
        """Test sub-region / crop OCR extraction."""
        app = OCRApp(engine_name="rapidocr")
        # Crop only the top portion containing "HELLO WORLD"
        crop = BoundingBox(x1=20, y1=20, x2=380, y2=65)
        result = app.process_image(self.test_image_path, crop_box=crop)

        self.assertIsInstance(result, OCRResult)
        self.assertTrue("HELLO" in result.text.upper() or "WORLD" in result.text.upper())

    def test_06_exporters(self):
        """Test exporting to TXT, JSON, and Markdown files."""
        app = OCRApp(engine_name="rapidocr")
        result = app.process_image(self.test_image_path)

        # 1. Text export
        txt_path = self.test_dir / "out.txt"
        app.export_result(result, txt_path, format_type="txt")
        self.assertTrue(txt_path.exists())
        self.assertGreater(len(txt_path.read_text(encoding="utf-8")), 0)

        # 2. JSON export
        json_path = self.test_dir / "out.json"
        app.export_result(result, json_path, format_type="json")
        self.assertTrue(json_path.exists())
        self.assertIn('"blocks"', json_path.read_text(encoding="utf-8"))

        # 3. Markdown export
        md_path = self.test_dir / "out.md"
        app.export_result(result, md_path, format_type="md")
        self.assertTrue(md_path.exists())
        self.assertIn("# OCR Extracted Document", md_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
