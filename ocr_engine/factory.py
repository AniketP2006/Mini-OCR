from typing import Dict, Type, List, Optional
from ocr_engine.base import BaseOCREngine
from ocr_engine.rapidocr_engine import RapidOCREngine
from ocr_engine.tesseract_engine import TesseractEngine


class OCREngineFactory:
    """
    Dynamic OCR engine registry and factory.
    Discovers available engines and selects the best operational default.
    """

    _REGISTRY: Dict[str, Type[BaseOCREngine]] = {
        "rapidocr": RapidOCREngine,
        "tesseract": TesseractEngine,
    }

    @classmethod
    def register_engine(cls, name: str, engine_cls: Type[BaseOCREngine]):
        """Registers a new custom OCR engine backend dynamically."""
        cls._REGISTRY[name.lower()] = engine_cls

    @classmethod
    def get_available_engines(cls) -> List[str]:
        """Returns list of all currently installed & working OCR engine names."""
        available = []
        for name, engine_cls in cls._REGISTRY.items():
            try:
                inst = engine_cls()
                if inst.is_available():
                    available.append(name)
            except Exception:
                pass
        return available

    @classmethod
    def create_engine(cls, engine_name: Optional[str] = None) -> BaseOCREngine:
        """
        Creates an OCR engine instance. If no name specified or requested engine
        is not available, automatically falls back to an available engine.
        """
        # If specific engine requested
        if engine_name:
            clean_name = engine_name.lower().strip()
            if clean_name in cls._REGISTRY:
                inst = cls._REGISTRY[clean_name]()
                return inst
            raise ValueError(
                f"Unknown OCR engine '{engine_name}'. Registered engines: {list(cls._REGISTRY.keys())}"
            )

        # Auto-selection logic: Prefer RapidOCR, then Tesseract, or first available
        for preferred in ["rapidocr", "tesseract"]:
            if preferred in cls._REGISTRY:
                try:
                    inst = cls._REGISTRY[preferred]()
                    if inst.is_available():
                        return inst
                except Exception:
                    pass

        # Fallback to any registered engine
        for name, engine_cls in cls._REGISTRY.items():
            try:
                inst = engine_cls()
                if inst.is_available():
                    return inst
            except Exception:
                pass

        # Default instance if none pass is_available check yet
        return RapidOCREngine()
