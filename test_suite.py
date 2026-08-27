"""
End-to-End Test & Verification Suite for Mini_OCR Multi-Format Engine
"""
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from core.models import BoundingBox, TextBlock, OCRResult
from core.image_loader import DocumentLoader
from core.headless_service import HeadlessOCRService


class TestMiniOCRMultiFormat(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.test_dir = Path("test_artifacts")
        cls.test_dir.mkdir(exist_ok=True)

        # 1. Generate clean test image
        cls.img_path = cls.test_dir / "test_image.png"
        img = Image.new("RGB", (400, 150), color="white")
        draw = ImageDraw.Draw(img)
        draw.text((30, 30), "INVOICE TOTAL", fill="black")
        draw.text((30, 70), "AMOUNT $950.00", fill="black")
        img.save(cls.img_path)

        # 2. Generate a test PDF with PyMuPDF
        import fitz
        cls.pdf_path = cls.test_dir / "test_doc.pdf"
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 100), "Confidential PDF Report", fontsize=20)
        page.insert_text((50, 150), "Section 1: Performance Analysis", fontsize=12)
        doc.save(str(cls.pdf_path))
        doc.close()

        # 3. Generate a test Word DOCX
        import docx
        cls.docx_path = cls.test_dir / "test_doc.docx"
        doc = docx.Document()
        doc.add_heading("Project Proposal Document", 0)
        doc.add_paragraph("This is a native Word document test paragraph.")
        doc.save(str(cls.docx_path))

        # 4. Generate a test PowerPoint PPTX
        import pptx
        cls.pptx_path = cls.test_dir / "test_pres.pptx"
        prs = pptx.Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        slide.shapes.title.text = "Quarterly Business Review"
        slide.placeholders[1].text = "Key Results and Financial Metrics"
        prs.save(str(cls.pptx_path))

    def test_01_image_extraction(self):
        """Test OCR extraction on standard image."""
        service = HeadlessOCRService()
        text = service.extract_text(self.img_path)
        self.assertTrue("INVOICE" in text.upper() or "TOTAL" in text.upper() or "950" in text)

    def test_02_pdf_extraction(self):
        """Test extraction from PDF documents."""
        service = HeadlessOCRService()
        # Test native digital text extraction
        native_text = service.extract_text(self.pdf_path)
        self.assertIn("Confidential PDF Report", native_text)

        # Test rasterized OCR extraction
        pages = DocumentLoader.load_all_pages_as_images(self.pdf_path)
        self.assertEqual(len(pages), 1)
        self.assertGreater(pages[0].width, 500)

    def test_03_docx_extraction(self):
        """Test text extraction from Microsoft Word DOCX."""
        service = HeadlessOCRService()
        text = service.extract_text(self.docx_path)
        self.assertIn("Project Proposal Document", text)
        self.assertIn("native Word document", text)

    def test_04_pptx_extraction(self):
        """Test text extraction from Microsoft PowerPoint PPTX."""
        service = HeadlessOCRService()
        text = service.extract_text(self.pptx_path)
        self.assertIn("Quarterly Business Review", text)
        self.assertIn("Financial Metrics", text)

    def test_05_export_formats(self):
        """Test structured exporting on multi-format documents."""
        service = HeadlessOCRService()
        json_out = self.test_dir / "multi_out.json"
        res = service.process(self.img_path, output_path=json_out, format_type="json")
        self.assertTrue(json_out.exists())
        self.assertGreater(len(res.blocks), 0)


if __name__ == "__main__":
    unittest.main()
