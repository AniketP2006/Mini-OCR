from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional
import json


@dataclass
class BoundingBox:
    """Represents a rectangular bounding box with coordinate helpers."""
    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def width(self) -> int:
        return max(0, self.x2 - self.x1)

    @property
    def height(self) -> int:
        return max(0, self.y2 - self.y1)

    @property
    def coordinates(self) -> Tuple[int, int, int, int]:
        return (self.x1, self.y1, self.x2, self.y2)

    @property
    def polygon(self) -> List[List[int]]:
        """Returns 4-point polygon representation [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]."""
        return [
            [self.x1, self.y1],
            [self.x2, self.y1],
            [self.x2, self.y2],
            [self.x1, self.y2],
        ]

    def contains_point(self, px: int, py: int) -> bool:
        """Determines if a click point (px, py) falls inside this bounding box."""
        min_x, max_x = min(self.x1, self.x2), max(self.x1, self.x2)
        min_y, max_y = min(self.y1, self.y2), max(self.y1, self.y2)
        return min_x <= px <= max_x and min_y <= py <= max_y

    def to_dict(self) -> Dict[str, Any]:
        return {
            "x1": self.x1,
            "y1": self.y1,
            "x2": self.x2,
            "y2": self.y2,
            "width": self.width,
            "height": self.height,
            "polygon": self.polygon,
        }

    @classmethod
    def from_polygon(cls, poly: List[List[int]]) -> "BoundingBox":
        """Calculates axis-aligned bounding box from arbitrary polygon vertices."""
        xs = [pt[0] for pt in poly]
        ys = [pt[1] for pt in poly]
        return cls(x1=int(min(xs)), y1=int(min(ys)), x2=int(max(xs)), y2=int(max(ys)))


@dataclass
class TextBlock:
    """Represents a single recognized text block/line with confidence and geometry."""
    text: str
    confidence: float
    box: Optional[BoundingBox] = None
    line_number: int = 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "confidence": round(self.confidence, 4),
            "line_number": self.line_number,
            "box": self.box.to_dict() if self.box else None,
        }


@dataclass
class OCRResult:
    """Complete domain model representing the extracted OCR results and execution metrics."""
    blocks: List[TextBlock] = field(default_factory=list)
    image_width: int = 0
    image_height: int = 0
    duration_seconds: float = 0.0
    engine_name: str = "unknown"

    @property
    def text(self) -> str:
        """Concatenated full text from all blocks in natural reading order."""
        return "\n".join([b.text for b in self.blocks if b.text.strip()])

    @property
    def average_confidence(self) -> float:
        """Calculates average confidence score across all blocks (0.0 to 1.0)."""
        if not self.blocks:
            return 0.0
        scores = [b.confidence for b in self.blocks]
        return sum(scores) / len(scores)

    @property
    def word_count(self) -> int:
        """Total words extracted."""
        return len(self.text.split())

    def find_block_at(self, x: int, y: int) -> Optional[TextBlock]:
        """Finds the text block containing image coordinate (x, y)."""
        for block in self.blocks:
            if block.box and block.box.contains_point(x, y):
                return block
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "word_count": self.word_count,
            "average_confidence": round(self.average_confidence, 4),
            "duration_seconds": round(self.duration_seconds, 4),
            "engine": self.engine_name,
            "image_dimensions": {
                "width": self.image_width,
                "height": self.image_height,
            },
            "blocks": [b.to_dict() for b in self.blocks],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)
