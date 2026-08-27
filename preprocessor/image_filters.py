from typing import Optional
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import numpy as np


class ImagePreprocessor:
    """
    Modular image enhancement pipeline to improve OCR accuracy on noisy or low-contrast images.
    """

    @staticmethod
    def enhance_contrast(image: Image.Image, factor: float = 1.8) -> Image.Image:
        """Boosts image contrast."""
        enhancer = ImageEnhance.Contrast(image)
        return enhancer.enhance(factor)

    @staticmethod
    def enhance_sharpness(image: Image.Image, factor: float = 2.0) -> Image.Image:
        """Sharpens text edges."""
        enhancer = ImageEnhance.Sharpness(image)
        return enhancer.enhance(factor)

    @staticmethod
    def to_grayscale(image: Image.Image) -> Image.Image:
        """Converts to grayscale."""
        return ImageOps.grayscale(image)

    @staticmethod
    def adaptive_threshold(image: Image.Image) -> Image.Image:
        """
        Binarizes image (black & white) using Otsu/adaptive thresholding with OpenCV or PIL.
        """
        try:
            import cv2
            img_gray = np.array(image.convert("L"))
            # Apply Otsu binarization
            _, thresh = cv2.threshold(img_gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            return Image.fromarray(thresh).convert("RGB")
        except Exception:
            # Fallback to pure PIL point threshold
            gray = ImageOps.grayscale(image)
            return gray.point(lambda p: 255 if p > 128 else 0).convert("RGB")

    @staticmethod
    def denoise(image: Image.Image) -> Image.Image:
        """Applies median filter to remove speckle noise."""
        return image.filter(ImageFilter.MedianFilter(size=3))

    @staticmethod
    def invert_colors(image: Image.Image) -> Image.Image:
        """Inverts colors (useful for white text on dark background)."""
        rgb_image = image.convert("RGB")
        return ImageOps.invert(rgb_image)

    @classmethod
    def apply_standard_pipeline(
        cls,
        image: Image.Image,
        grayscale: bool = True,
        contrast_boost: bool = True,
        binarize: bool = False,
        denoise_image: bool = False
    ) -> Image.Image:
        """Applies a configurable chain of preprocessing filters."""
        processed = image.copy()

        if contrast_boost:
            processed = cls.enhance_contrast(processed, factor=1.5)
            processed = cls.enhance_sharpness(processed, factor=1.8)

        if grayscale and not binarize:
            processed = cls.to_grayscale(processed).convert("RGB")

        if binarize:
            processed = cls.adaptive_threshold(processed)

        if denoise_image:
            processed = cls.denoise(processed)

        return processed
