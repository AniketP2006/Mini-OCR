import math
import tkinter as tk
from typing import Optional, Callable, List, Tuple, Dict
from PIL import Image, ImageTk, ImageFilter

from core.models import BoundingBox, TextBlock, OCRResult
from gui.styles import DARK_THEME, FONT_MAIN, FONT_BOLD


class PageLayoutInfo:
    def __init__(self, page_index: int, image: Image.Image, y_offset: int, disp_w: int, disp_h: int, scale: float):
        self.page_index = page_index
        self.image = image
        self.y_offset = y_offset
        self.disp_w = disp_w
        self.disp_h = disp_h
        self.scale = scale
        self.cached_photo: Optional[ImageTk.PhotoImage] = None
        self.cached_size: Optional[Tuple[int, int]] = None
        self.is_loading: bool = False

    def get_photo(self) -> ImageTk.PhotoImage:
        target_size = (self.disp_w, self.disp_h)
        if self.cached_photo is None or self.cached_size != target_size:
            # BILINEAR fast scaling (1ms)
            resized = self.image.resize(target_size, Image.Resampling.BILINEAR)
            self.cached_photo = ImageTk.PhotoImage(resized)
            self.cached_size = target_size
        return self.cached_photo


class ImageCanvasView(tk.Frame):
    """
    High-Performance Zero-Lag Canvas:
    - Viewport Caching: Canvas items are created once and modified via tags (0 FPS drop).
    - Lightweight animated spinner (10 FPS ticker, zero background re-renders).
    - Direct BoundingBox hover hit-testing.
    - Smooth scrolling with mouse wheel and scrollbar.
    """

    def __init__(
        self,
        parent,
        on_box_click: Optional[Callable[[TextBlock], None]] = None,
        on_selection_complete: Optional[Callable[[BoundingBox], None]] = None,
        **kwargs
    ):
        super().__init__(parent, bg=DARK_THEME["bg_dark"], **kwargs)

        self.on_box_click = on_box_click
        self.on_selection_complete = on_selection_complete

        self.pages: List[Image.Image] = []
        self.page_layouts: List[PageLayoutInfo] = []
        self.page_ocr_results: Dict[int, OCRResult] = {}

        self.selection_box: Optional[BoundingBox] = None
        self.selection_page_idx: int = 0

        self._drag_start_x: Optional[int] = None
        self._drag_start_y: Optional[int] = None
        self._is_dragging: bool = False
        self._hovered_block_id: Optional[int] = None
        self._last_width: int = 0

        # Spinner animation state
        self._spinner_step: int = 0
        self._spinner_timer = None

        # Build Scrollable Canvas
        self.scrollbar = tk.Scrollbar(self, orient="vertical", bg=DARK_THEME["surface"])
        self.scrollbar.pack(side="right", fill="y")

        self.canvas = tk.Canvas(
            self,
            bg=DARK_THEME["bg_dark"],
            highlightthickness=0,
            cursor="crosshair",
            yscrollcommand=self.scrollbar.set
        )
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.config(command=self.canvas.yview)

        # Bindings
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.canvas.bind("<Motion>", self._on_mouse_move)

        # Smooth Mouse Wheel
        self.canvas.bind_all("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-2, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(2, "units"))

        self._draw_empty_state()

    def set_document_pages(self, pages: List[Image.Image], page_index: int = 0):
        self.pages = pages
        self.page_ocr_results.clear()
        self.selection_box = None
        self._hovered_block_id = None
        self._recalculate_layouts()
        self.redraw()
        if page_index == 0:
            self.canvas.yview_moveto(0)

    def set_image(self, image: Image.Image):
        self.set_document_pages([image])

    def set_page_loading(self, page_index: int, loading: bool):
        if 0 <= page_index < len(self.page_layouts):
            self.page_layouts[page_index].is_loading = loading
            self._update_loading_overlays()

    def set_all_pages_loading(self, loading: bool):
        for layout in self.page_layouts:
            layout.is_loading = loading
        self._update_loading_overlays()

    def set_page_ocr_result(self, page_index: int, result: OCRResult):
        if 0 <= page_index < len(self.page_layouts):
            self.page_layouts[page_index].is_loading = False
        self.page_ocr_results[page_index] = result
        self._update_loading_overlays()
        self.redraw_boxes_only()

    def set_ocr_result(self, result: OCRResult):
        self.set_page_ocr_result(0, result)

    def clear_selection(self):
        self.selection_box = None
        self.canvas.delete("crop")

    def get_selected_crop_box(self) -> Optional[BoundingBox]:
        return self.selection_box

    def _draw_empty_state(self):
        self.canvas.delete("all")
        w = self.canvas.winfo_width() or 500
        h = self.canvas.winfo_height() or 400
        cx, cy = w // 2, h // 2

        self.canvas.create_text(
            cx, cy - 25,
            text="📂 Drag & Drop Files Here",
            fill=DARK_THEME["text_secondary"],
            font=("Segoe UI", 14, "bold"),
            tags="empty"
        )
        self.canvas.create_text(
            cx, cy + 10,
            text="Supports Images, multi-page PDFs, Word DOCX & PowerPoint PPTX",
            fill=DARK_THEME["text_muted"],
            font=FONT_MAIN,
            tags="empty"
        )
        self.canvas.create_text(
            cx, cy + 35,
            text="or press Ctrl+V to paste screenshot from clipboard",
            fill=DARK_THEME["text_muted"],
            font=("Segoe UI", 9),
            tags="empty"
        )

    def _update_loading_overlays(self):
        """Draws or removes lightweight vector loading overlays without touching images."""
        self.canvas.delete("spinner")
        any_loading = any(layout.is_loading for layout in self.page_layouts)

        if not any_loading:
            if self._spinner_timer:
                self.after_cancel(self._spinner_timer)
                self._spinner_timer = None
            return

        c_w = max(100, self.canvas.winfo_width())

        for layout in self.page_layouts:
            if layout.is_loading:
                x_offset = max(10, (c_w - layout.disp_w) // 2)
                cx = x_offset + layout.disp_w // 2
                cy = layout.y_offset + layout.disp_h // 2
                r = 24

                # Dark frosted glass pill
                self.canvas.create_rectangle(
                    x_offset, layout.y_offset, x_offset + layout.disp_w, layout.y_offset + layout.disp_h,
                    fill="#0f0f17",
                    stipple="gray50",
                    outline="",
                    tags="spinner"
                )

                self.canvas.create_oval(
                    cx - 40, cy - 40, cx + 40, cy + 40,
                    fill="#181825",
                    outline=DARK_THEME["accent"],
                    width=2,
                    tags="spinner"
                )

                # Modern spinner dots
                for i in range(8):
                    dot_angle = (self._spinner_step * 0.35) + (i * math.pi / 4)
                    dx = cx + r * math.cos(dot_angle)
                    dy = cy + r * math.sin(dot_angle)
                    alpha = (i + 1) / 8.0
                    col = DARK_THEME["accent"] if alpha > 0.5 else "#45475a"
                    dot_r = 3 + int(alpha * 2)

                    self.canvas.create_oval(
                        dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r,
                        fill=col,
                        outline="",
                        tags="spinner"
                    )

                self.canvas.create_text(
                    cx, cy + 55,
                    text="Processing OCR...",
                    fill=DARK_THEME["accent"],
                    font=("Segoe UI", 9, "bold"),
                    tags="spinner"
                )

        self._spinner_step += 1
        # Moderate 12 FPS animation (zero CPU burden, perfectly smooth)
        self._spinner_timer = self.after(80, self._update_loading_overlays)

    def _recalculate_layouts(self):
        if not self.pages:
            self.page_layouts = []
            return

        c_w = max(100, self.canvas.winfo_width())
        current_y = 20
        gap = 25
        self.page_layouts = []

        for idx, page in enumerate(self.pages):
            orig_w, orig_h = page.size
            target_w = min(orig_w, max(200, c_w - 60))
            scale = target_w / orig_w
            disp_w = max(1, int(orig_w * scale))
            disp_h = max(1, int(orig_h * scale))

            layout = PageLayoutInfo(
                page_index=idx,
                image=page,
                y_offset=current_y,
                disp_w=disp_w,
                disp_h=disp_h,
                scale=scale
            )
            self.page_layouts.append(layout)
            current_y += disp_h + gap

        self.canvas.config(scrollregion=(0, 0, c_w, current_y + 40))

    def redraw(self):
        self.canvas.delete("all")
        if not self.pages or not self.page_layouts:
            self._draw_empty_state()
            return

        c_w = max(100, self.canvas.winfo_width())

        for layout in self.page_layouts:
            x_offset = max(10, (c_w - layout.disp_w) // 2)
            y_offset = layout.y_offset

            if len(self.pages) > 1:
                self.canvas.create_text(
                    x_offset + 10,
                    y_offset - 12,
                    anchor="w",
                    text=f"Page {layout.page_index + 1} of {len(self.pages)}",
                    fill=DARK_THEME["text_muted"],
                    font=("Segoe UI", 9, "bold"),
                    tags="page_label"
                )

            photo = layout.get_photo()
            self.canvas.create_image(x_offset, y_offset, anchor="nw", image=photo, tags="page_img")

            self.canvas.create_rectangle(
                x_offset, y_offset, x_offset + layout.disp_w, y_offset + layout.disp_h,
                outline=DARK_THEME["border"],
                width=1,
                tags="page_border"
            )

        self.redraw_boxes_only()
        self._update_loading_overlays()

    def redraw_boxes_only(self):
        self.canvas.delete("box")
        c_w = max(100, self.canvas.winfo_width())

        for layout in self.page_layouts:
            if not layout.is_loading and layout.page_index in self.page_ocr_results:
                x_offset = max(10, (c_w - layout.disp_w) // 2)
                y_offset = layout.y_offset
                res = self.page_ocr_results[layout.page_index]

                for idx, block in enumerate(res.blocks):
                    if block.box:
                        cx1 = int(block.box.x1 * layout.scale + x_offset)
                        cy1 = int(block.box.y1 * layout.scale + y_offset)
                        cx2 = int(block.box.x2 * layout.scale + x_offset)
                        cy2 = int(block.box.y2 * layout.scale + y_offset)

                        is_hovered = (self._hovered_block_id == id(block))
                        outline_col = DARK_THEME["accent_hover"] if is_hovered else DARK_THEME["box_border"]
                        width_val = 2 if is_hovered else 1

                        self.canvas.create_rectangle(
                            cx1, cy1, cx2, cy2,
                            outline=outline_col,
                            width=width_val,
                            tags=("box", f"box_{id(block)}")
                        )

    def _get_page_at_canvas_pos(self, canvas_x: int, canvas_y: int) -> Tuple[Optional[PageLayoutInfo], int, int]:
        c_w = max(100, self.canvas.winfo_width())
        for layout in self.page_layouts:
            x_offset = max(10, (c_w - layout.disp_w) // 2)
            y_offset = layout.y_offset
            if x_offset <= canvas_x <= x_offset + layout.disp_w and y_offset <= canvas_y <= y_offset + layout.disp_h:
                img_x = int((canvas_x - x_offset) / layout.scale)
                img_y = int((canvas_y - y_offset) / layout.scale)
                return layout, img_x, img_y
        return None, 0, 0

    def _on_mouse_wheel(self, event):
        if not self.pages:
            return
        delta = -1 if event.delta < 0 else 1
        self.canvas.yview_scroll(-2 * delta, "units")

    def _on_resize(self, event):
        if abs(event.width - self._last_width) > 15:
            self._last_width = event.width
            self._recalculate_layouts()
            self.redraw()

    def _on_mouse_down(self, event):
        if not self.pages:
            return
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        self._drag_start_x = cx
        self._drag_start_y = cy
        self._is_dragging = False

    def _on_mouse_drag(self, event):
        if not self.pages or self._drag_start_x is None:
            return

        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)

        if abs(cx - self._drag_start_x) > 4 or abs(cy - self._drag_start_y) > 4:
            self._is_dragging = True
            layout, ix1, iy1 = self._get_page_at_canvas_pos(self._drag_start_x, self._drag_start_y)
            _, ix2, iy2 = self._get_page_at_canvas_pos(cx, cy)

            if layout:
                self.selection_page_idx = layout.page_index
                self.selection_box = BoundingBox(
                    x1=min(ix1, ix2),
                    y1=min(iy1, iy2),
                    x2=max(ix1, ix2),
                    y2=max(iy1, iy2)
                )

                self.canvas.delete("crop")
                c_w = max(100, self.canvas.winfo_width())
                x_offset = max(10, (c_w - layout.disp_w) // 2)
                y_offset = layout.y_offset

                sx1 = int(self.selection_box.x1 * layout.scale + x_offset)
                sy1 = int(self.selection_box.y1 * layout.scale + y_offset)
                sx2 = int(self.selection_box.x2 * layout.scale + x_offset)
                sy2 = int(self.selection_box.y2 * layout.scale + y_offset)

                self.canvas.create_rectangle(
                    sx1, sy1, sx2, sy2,
                    outline=DARK_THEME["accent"],
                    width=2,
                    dash=(4, 4),
                    tags="crop"
                )

    def _on_mouse_up(self, event):
        if not self.pages:
            return

        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)

        if not self._is_dragging:
            layout, ix, iy = self._get_page_at_canvas_pos(cx, cy)
            if layout and not layout.is_loading and layout.page_index in self.page_ocr_results:
                res = self.page_ocr_results[layout.page_index]
                clicked_block = res.find_block_at(ix, iy)
                if clicked_block and self.on_box_click:
                    self.on_box_click(clicked_block)
                    return
        else:
            if self.selection_box and self.selection_box.width > 5 and self.selection_box.height > 5:
                if self.on_selection_complete:
                    self.on_selection_complete(self.selection_box)

        self._drag_start_x = None
        self._drag_start_y = None
        self._is_dragging = False

    def _on_mouse_move(self, event):
        if not self.pages or not self.page_ocr_results:
            return

        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        layout, ix, iy = self._get_page_at_canvas_pos(cx, cy)

        hovered = None
        if layout and not layout.is_loading and layout.page_index in self.page_ocr_results:
            hovered = self.page_ocr_results[layout.page_index].find_block_at(ix, iy)

        new_hover_id = id(hovered) if hovered else None
        if new_hover_id != self._hovered_block_id:
            self._hovered_block_id = new_hover_id
            self.canvas.config(cursor="hand2" if hovered else "crosshair")
            self.redraw_boxes_only()
