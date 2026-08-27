import tkinter as tk
from typing import Optional, Callable, List, Tuple
from PIL import Image, ImageTk

from core.models import BoundingBox, TextBlock, OCRResult
from gui.styles import DARK_THEME, FONT_MAIN


class ImageCanvasView(tk.Canvas):
    """
    Interactive dark-themed image canvas supporting:
    - Responsive image rendering & aspect ratio fitting.
    - Drag & drop visual hint.
    - Rectangular crop / selection overlay tool.
    - Clickable text bounding boxes for direct copy from image.
    - Hover highlights over detected text blocks.
    """

    def __init__(
        self,
        parent,
        on_box_click: Optional[Callable[[TextBlock], None]] = None,
        on_selection_complete: Optional[Callable[[BoundingBox], None]] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            bg=DARK_THEME["bg_dark"],
            highlightthickness=0,
            cursor="crosshair",
            **kwargs
        )

        self.on_box_click = on_box_click
        self.on_selection_complete = on_selection_complete

        self.original_image: Optional[Image.Image] = None
        self.display_image: Optional[ImageTk.PhotoImage] = None
        self.scale_factor: float = 1.0
        self.offset_x: int = 0
        self.offset_y: int = 0

        self.ocr_result: Optional[OCRResult] = None
        self.selection_box: Optional[BoundingBox] = None
        self.pages: List[Image.Image] = []
        self.current_page_idx: int = 0

        # Drag selection state
        self._drag_start_x: Optional[int] = None
        self._drag_start_y: Optional[int] = None
        self._is_dragging: bool = False
        self._hovered_block: Optional[TextBlock] = None

        # Bindings
        self.bind("<Configure>", self._on_resize)
        self.bind("<ButtonPress-1>", self._on_mouse_down)
        self.bind("<B1-Motion>", self._on_mouse_drag)
        self.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.bind("<Motion>", self._on_mouse_move)

        self._draw_empty_state()

    def set_document_pages(self, pages: List[Image.Image], page_index: int = 0):
        """Loads multiple document pages or presentation slides."""
        self.pages = pages
        self.current_page_idx = max(0, min(len(pages) - 1, page_index))
        if self.pages:
            self.set_image(self.pages[self.current_page_idx])

    def next_page(self) -> bool:
        if self.current_page_idx < len(self.pages) - 1:
            self.current_page_idx += 1
            self.set_image(self.pages[self.current_page_idx])
            return True
        return False

    def prev_page(self) -> bool:
        if self.current_page_idx > 0:
            self.current_page_idx -= 1
            self.set_image(self.pages[self.current_page_idx])
            return True
        return False

    def set_image(self, image: Image.Image):
        """Loads a new PIL Image and renders it."""
        self.original_image = image
        self.ocr_result = None
        self.selection_box = None
        self._hovered_block = None
        self.redraw()

    def set_ocr_result(self, result: OCRResult):
        """Attaches OCR result to draw bounding boxes and enable direct click-to-copy."""
        self.ocr_result = result
        self.redraw()

    def clear_selection(self):
        """Clears any active crop / selection rectangle."""
        self.selection_box = None
        self.redraw()

    def get_selected_crop_box(self) -> Optional[BoundingBox]:
        """Returns the current selection bounding box in original image pixel coordinates."""
        return self.selection_box

    def _draw_empty_state(self):
        self.delete("all")
        w = self.winfo_width() or 500
        h = self.winfo_height() or 400
        cx, cy = w // 2, h // 2

        self.create_text(
            cx, cy - 20,
            text="📂 Drag & Drop an Image Here",
            fill=DARK_THEME["text_secondary"],
            font=("Segoe UI", 14, "bold"),
            tags="empty"
        )
        self.create_text(
            cx, cy + 15,
            text="or click 'Open Image' / Press Ctrl+V to paste screenshot",
            fill=DARK_THEME["text_muted"],
            font=FONT_MAIN,
            tags="empty"
        )

    def redraw(self):
        """Recalculates scaling, offsets, and draws image, bounding boxes, and crop overlay."""
        self.delete("all")
        if self.original_image is None:
            self._draw_empty_state()
            return

        c_w = max(10, self.winfo_width())
        c_h = max(10, self.winfo_height())
        orig_w, orig_h = self.original_image.size

        # Fit image in canvas maintaining aspect ratio
        self.scale_factor = min(c_w / orig_w, c_h / orig_h)
        disp_w = max(1, int(orig_w * self.scale_factor))
        disp_h = max(1, int(orig_h * self.scale_factor))

        self.offset_x = (c_w - disp_w) // 2
        self.offset_y = (c_h - disp_h) // 2

        # Resample and draw image with high-quality Lanczos sinc filter
        resized = self.original_image.resize((disp_w, disp_h), Image.Resampling.LANCZOS)
        self.display_image = ImageTk.PhotoImage(resized)
        self.create_image(self.offset_x, self.offset_y, anchor="nw", image=self.display_image)

        # Draw OCR Bounding Boxes if available
        if self.ocr_result and self.ocr_result.blocks:
            for block in self.ocr_result.blocks:
                if block.box:
                    cx1, cy1 = self._img_to_canvas_coords(block.box.x1, block.box.y1)
                    cx2, cy2 = self._img_to_canvas_coords(block.box.x2, block.box.y2)

                    is_hovered = (self._hovered_block == block)
                    outline_col = DARK_THEME["accent_hover"] if is_hovered else DARK_THEME["box_border"]
                    width_val = 2 if is_hovered else 1

                    self.create_rectangle(
                        cx1, cy1, cx2, cy2,
                        outline=outline_col,
                        width=width_val,
                        tags="box"
                    )

        # Draw Crop / Selection Box if active
        if self.selection_box:
            sx1, sy1 = self._img_to_canvas_coords(self.selection_box.x1, self.selection_box.y1)
            sx2, sy2 = self._img_to_canvas_coords(self.selection_box.x2, self.selection_box.y2)

            self.create_rectangle(
                sx1, sy1, sx2, sy2,
                outline=DARK_THEME["accent"],
                width=2,
                dash=(4, 4),
                tags="crop"
            )

    def _img_to_canvas_coords(self, ix: int, iy: int) -> Tuple[int, int]:
        cx = int(ix * self.scale_factor + self.offset_x)
        cy = int(iy * self.scale_factor + self.offset_y)
        return cx, cy

    def _canvas_to_img_coords(self, cx: int, cy: int) -> Tuple[int, int]:
        if self.original_image is None or self.scale_factor == 0:
            return 0, 0
        ix = int((cx - self.offset_x) / self.scale_factor)
        iy = int((cy - self.offset_y) / self.scale_factor)
        orig_w, orig_h = self.original_image.size
        ix = max(0, min(orig_w, ix))
        iy = max(0, min(orig_h, iy))
        return ix, iy

    def _on_resize(self, event):
        self.redraw()

    def _on_mouse_down(self, event):
        if self.original_image is None:
            return

        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._is_dragging = False

    def _on_mouse_drag(self, event):
        if self.original_image is None or self._drag_start_x is None:
            return

        # Determine if drag distance exceeds threshold
        if abs(event.x - self._drag_start_x) > 4 or abs(event.y - self._drag_start_y) > 4:
            self._is_dragging = True

            ix1, iy1 = self._canvas_to_img_coords(self._drag_start_x, self._drag_start_y)
            ix2, iy2 = self._canvas_to_img_coords(event.x, event.y)

            self.selection_box = BoundingBox(
                x1=min(ix1, ix2),
                y1=min(iy1, iy2),
                x2=max(ix1, ix2),
                y2=max(iy1, iy2)
            )
            self.redraw()

    def _on_mouse_up(self, event):
        if self.original_image is None:
            return

        if not self._is_dragging:
            # It was a click! Check if user clicked a bounding box
            ix, iy = self._canvas_to_img_coords(event.x, event.y)
            if self.ocr_result:
                clicked_block = self.ocr_result.find_block_at(ix, iy)
                if clicked_block and self.on_box_click:
                    self.on_box_click(clicked_block)
                    return
        else:
            # Selection drag finished
            if self.selection_box and self.selection_box.width > 5 and self.selection_box.height > 5:
                if self.on_selection_complete:
                    self.on_selection_complete(self.selection_box)

        self._drag_start_x = None
        self._drag_start_y = None
        self._is_dragging = False

    def _on_mouse_move(self, event):
        if self.original_image is None or not self.ocr_result:
            return

        ix, iy = self._canvas_to_img_coords(event.x, event.y)
        hovered = self.ocr_result.find_block_at(ix, iy)

        if hovered != self._hovered_block:
            self._hovered_block = hovered
            self.config(cursor="hand2" if hovered else "crosshair")
            self.redraw()
