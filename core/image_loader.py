import io
import os
from pathlib import Path
from typing import Union, BinaryIO, List, Tuple, Optional
from PIL import Image, ImageGrab, ImageOps, ImageDraw, ImageFont
import numpy as np


class DocumentLoader:
    """
    Unified multi-format document and image ingestion service.
    Supports:
    - Standard Raster Images (.png, .jpg, .jpeg, .bmp, .webp, .tiff, .gif)
    - PDF Documents (.pdf) - multi-page rasterization & native text
    - Microsoft Word (.docx) - direct text & page card rendering
    - Microsoft PowerPoint (.pptx) - slide text & slide card rendering
    - In-Memory streams, NumPy arrays, PIL Images, & System Clipboard
    """

    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff", ".tif", ".gif"}
    DOCUMENT_EXTENSIONS = {".pdf", ".docx", ".pptx"}

    @classmethod
    def is_supported_file(cls, path: Union[str, Path]) -> bool:
        p = Path(path)
        ext = p.suffix.lower()
        return ext in cls.IMAGE_EXTENSIONS or ext in cls.DOCUMENT_EXTENSIONS

    @classmethod
    def load_single_image(cls, source: Union[str, Path, bytes, BinaryIO, Image.Image, np.ndarray]) -> Image.Image:
        """Loads and normalizes a single image to RGB PIL format."""
        if isinstance(source, (str, Path)):
            path = Path(source).resolve()
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")

            ext = path.suffix.lower()
            if ext in cls.DOCUMENT_EXTENSIONS:
                pages = cls.load_all_pages_as_images(path)
                if pages:
                    return pages[0]
                raise ValueError(f"Could not render page from document: {path}")
            else:
                image = Image.open(path)

        elif isinstance(source, bytes):
            image = Image.open(io.BytesIO(source))

        elif hasattr(source, "read"):
            image = Image.open(source)

        elif isinstance(source, Image.Image):
            image = source

        elif isinstance(source, np.ndarray):
            image = Image.fromarray(source)
        else:
            raise TypeError(f"Unsupported input type: {type(source)}")

        try:
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass

        if image.mode != "RGB":
            image = image.convert("RGB")

        return image

    @classmethod
    def load_all_pages_as_images(cls, path: Union[str, Path]) -> List[Image.Image]:
        """
        Loads all pages or slides of a file as a list of PIL Images.
        For standard images, returns a 1-element list.
        For PDFs, returns all pages rendered as images.
        For DOCX/PPTX, renders each slide/page into a document canvas card so OCR & visual viewing always works.
        """
        p = Path(path).resolve()
        ext = p.suffix.lower()

        if ext == ".pdf":
            return cls.load_pdf_pages(p)
        elif ext == ".docx":
            return cls.load_docx_as_images(p)
        elif ext == ".pptx":
            return cls.load_pptx_as_images(p)
        else:
            return [cls.load_single_image(p)]

    @classmethod
    def load_pdf_pages(cls, pdf_path: Union[str, Path], dpi: int = 150) -> List[Image.Image]:
        """Renders each page of a PDF as a high-resolution PIL Image using PyMuPDF."""
        try:
            import pymupdf
            doc = pymupdf.open(str(pdf_path))
        except ImportError:
            import fitz
            doc = fitz.open(str(pdf_path))

        images = []
        zoom = dpi / 72.0
        try:
            mat = pymupdf.Matrix(zoom, zoom)
        except Exception:
            import fitz
            mat = fitz.Matrix(zoom, zoom)

        for page in doc:
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)
        doc.close()
        return images

    @classmethod
    def _create_text_card_image(cls, title: str, lines: List[str], width: int = 800, height: int = 1000) -> Image.Image:
        """Renders a clean white document page image from text lines for OCR and visual viewing."""
        img = Image.new("RGB", (width, height), color="white")
        draw = ImageDraw.Draw(img)

        # Load clean font
        try:
            title_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
            body_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
        except Exception:
            title_font = ImageFont.load_default()
            body_font = ImageFont.load_default()

        # Draw Title
        draw.text((40, 40), title, fill=(30, 30, 30), font=title_font)
        draw.line((40, 75, width - 40, 75), fill=(200, 200, 200), width=2)

        # Draw Body Text with wrapping
        y = 95
        max_chars_per_line = 70
        for line in lines:
            if y > height - 60:
                break
            # Simple line wrap
            words = line.split(" ")
            current_line = ""
            for word in words:
                if len(current_line) + len(word) + 1 <= max_chars_per_line:
                    current_line += (" " if current_line else "") + word
                else:
                    draw.text((40, y), current_line, fill=(40, 40, 40), font=body_font)
                    y += 24
                    current_line = word
                    if y > height - 60:
                        break
            if current_line and y <= height - 60:
                draw.text((40, y), current_line, fill=(40, 40, 40), font=body_font)
                y += 28

        return img

    @classmethod
    def load_docx_as_images(cls, docx_path: Union[str, Path]) -> List[Image.Image]:
        """Extracts text and renders DOCX pages as readable document images."""
        import docx
        doc = docx.Document(str(docx_path))
        lines = []
        for p in doc.paragraphs:
            if p.text.strip():
                lines.append(p.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_str = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                if row_str:
                    lines.append(row_str)

        # Also extract any embedded images in the docx
        embedded = cls.extract_embedded_images(docx_path)
        if not lines and embedded:
            return embedded

        # Chunk lines into pages of ~25 lines each
        pages = []
        chunk_size = 25
        if not lines:
            lines = ["(Empty Word Document)"]

        for idx in range(0, len(lines), chunk_size):
            chunk = lines[idx:idx + chunk_size]
            page_img = cls._create_text_card_image(
                title=f"{Path(docx_path).name} - Page {len(pages) + 1}",
                lines=chunk
            )
            pages.append(page_img)

        # Append any embedded images
        pages.extend(embedded)
        return pages

    @classmethod
    def load_pptx_as_images(cls, pptx_path: Union[str, Path]) -> List[Image.Image]:
        """Extracts each PowerPoint slide and renders it as an individual slide canvas image."""
        import pptx
        prs = pptx.Presentation(str(pptx_path))
        pages = []

        for i, slide in enumerate(prs.slides, 1):
            slide_title = f"Slide {i}"
            slide_lines = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            slide_lines.append(text)
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    slide_lines.append(f"[Speaker Notes]: {notes}")

            if not slide_lines:
                slide_lines = ["(Empty Slide or Visual Shapes)"]

            slide_img = cls._create_text_card_image(
                title=f"{Path(pptx_path).name} - Slide {i}",
                lines=slide_lines,
                width=960,
                height=540  # 16:9 widescreen presentation proportion
            )
            pages.append(slide_img)

        # Append any embedded images in the PPT
        embedded = cls.extract_embedded_images(pptx_path)
        pages.extend(embedded)
        return pages if pages else [cls._create_text_card_image("Empty Presentation", ["No slides found."])]

    @classmethod
    def extract_native_document_text(cls, path: Union[str, Path]) -> Optional[str]:
        """Extracts digital native text directly from PDF, DOCX, or PPTX without OCR."""
        p = Path(path).resolve()
        ext = p.suffix.lower()

        if ext == ".pdf":
            try:
                import pymupdf
                doc = pymupdf.open(str(p))
            except ImportError:
                import fitz
                doc = fitz.open(str(p))
            full_text = []
            for i, page in enumerate(doc, 1):
                page_text = page.get_text().strip()
                if page_text:
                    full_text.append(f"--- Page {i} ---\n{page_text}")
            doc.close()
            return "\n\n".join(full_text) if full_text else None

        elif ext == ".docx":
            import docx
            doc = docx.Document(str(p))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                    if row_text:
                        paragraphs.append(row_text)
            return "\n\n".join(paragraphs) if paragraphs else None

        elif ext == ".pptx":
            import pptx
            prs = pptx.Presentation(str(p))
            slides_text = []
            for i, slide in enumerate(prs.slides, 1):
                slide_lines = [f"--- Slide {i} ---"]
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for paragraph in shape.text_frame.paragraphs:
                            if paragraph.text.strip():
                                slide_lines.append(paragraph.text.strip())
                if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                    notes = slide.notes_slide.notes_text_frame.text.strip()
                    if notes:
                        slide_lines.append(f"[Notes]: {notes}")
                if len(slide_lines) > 1:
                    slides_text.append("\n".join(slide_lines))
            return "\n\n".join(slides_text) if slides_text else None

        return None

    @classmethod
    def extract_embedded_images(cls, path: Union[str, Path]) -> List[Image.Image]:
        """Extracts all embedded raster images from DOCX, PPTX, or PDF files."""
        p = Path(path).resolve()
        ext = p.suffix.lower()
        images: List[Image.Image] = []

        if ext == ".docx":
            import docx
            doc = docx.Document(str(p))
            for rel in doc.part.rels.values():
                if "image" in rel.target_ref:
                    img_bytes = rel.target_part.blob
                    images.append(cls.load_single_image(img_bytes))

        elif ext == ".pptx":
            import pptx
            prs = pptx.Presentation(str(p))
            for slide in prs.slides:
                for shape in slide.shapes:
                    if shape.shape_type == pptx.enum.shapes.MSO_SHAPE_TYPE.PICTURE:
                        img_bytes = shape.image.blob
                        images.append(cls.load_single_image(img_bytes))

        elif ext == ".pdf":
            try:
                import pymupdf
                doc = pymupdf.open(str(p))
            except ImportError:
                import fitz
                doc = fitz.open(str(p))
            for page in doc:
                for img_info in page.get_images():
                    xref = img_info[0]
                    base_img = doc.extract_image(xref)
                    images.append(cls.load_single_image(base_img["image"]))
            doc.close()

        return images

    @staticmethod
    def from_clipboard() -> Image.Image:
        """Grabs an image from the system clipboard."""
        image = ImageGrab.grabclipboard()
        if image is None:
            raise ValueError("No image found on clipboard.")
        if isinstance(image, list):
            for item in image:
                p = Path(item)
                if DocumentLoader.is_supported_file(p):
                    return DocumentLoader.load_single_image(p)
            raise ValueError("Clipboard files are not supported images or documents.")
        if isinstance(image, Image.Image):
            return DocumentLoader.load_single_image(image)
        raise ValueError("Unsupported clipboard format.")


ImageLoader = DocumentLoader
