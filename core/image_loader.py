import io
from pathlib import Path
from typing import Union, BinaryIO
from PIL import Image, ImageGrab, ImageOps
import numpy as np


class ImageLoader:
    """
    Platform-independent image ingestion service.
    Loads and normalizes images from file paths, raw byte streams,
    NumPy arrays, PIL Images, or the system clipboard.
    """

    @staticmethod
    def load(source: Union[str, Path, bytes, BinaryIO, Image.Image, np.ndarray]) -> Image.Image:
        """
        Loads an image from various input sources and standardizes it to a PIL Image (RGB format).
        Automatically corrects EXIF orientation metadata.
        """
        image: Image.Image

        if isinstance(source, (str, Path)):
            path = Path(source).resolve()
            if not path.exists() or not path.is_file():
                raise FileNotFoundError(f"Image file does not exist: {path}")
            image = Image.open(path)

        elif isinstance(source, bytes):
            image = Image.open(io.BytesIO(source))

        elif hasattr(source, "read"):
            image = Image.open(source)

        elif isinstance(source, Image.Image):
            image = source

        elif isinstance(source, np.ndarray):
            # NumPy array handling (e.g. OpenCV BGR or Grayscale/RGB)
            if len(source.shape) == 2:
                image = Image.fromarray(source)
            elif len(source.shape) == 3 and source.shape[2] == 3:
                # Standard RGB conversion
                image = Image.fromarray(source)
            else:
                image = Image.fromarray(source)
        else:
            raise TypeError(f"Unsupported image input type: {type(source)}")

        # Ensure EXIF orientation is respected (e.g., rotated mobile phone photos)
        try:
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass

        # Convert to RGB mode if in RGBA / Palette / Grayscale
        if image.mode != "RGB":
            image = image.convert("RGB")

        return image

    @staticmethod
    def from_clipboard() -> Image.Image:
        """
        Grabs an image directly from the system clipboard (e.g. from Snipping Tool / Ctrl+V).
        Raises ValueError if clipboard does not contain valid image data.
        """
        image = ImageGrab.grabclipboard()
        if image is None:
            raise ValueError("No image data found on the system clipboard.")

        if isinstance(image, list):
            # If files were copied, load the first valid image
            for item in image:
                p = Path(item)
                if p.suffix.lower() in [".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff", ".gif"]:
                    return ImageLoader.load(p)
            raise ValueError("Clipboard contains files, but none are recognized image formats.")

        if isinstance(image, Image.Image):
            return ImageLoader.load(image)

        raise ValueError("Clipboard content cannot be converted to an image.")
