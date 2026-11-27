"""Light and dark theme palettes and rounded UI primitives for TaskFlow."""

import tkinter as tk

LIGHT_COLORS = {
    "bg_app": "#F4F1FF",
    "bg_card": "#FFFFFF",
    "bg_card_completed": "#FAF8FF",
    "bg_input": "#F9F7FF",
    "bg_pill": "#EDE9FE",
    "border": "#E3DCFC",
    "border_strong": "#C4B5FD",
    "primary": "#7C3AED",
    "primary_hover": "#6D28D9",
    "primary_text": "#5B21B6",
    "text_dark": "#1E1B4B",
    "text_muted": "#6B7280",
    "text_completed": "#9CA3AF",
    "success": "#059669",
    "success_bg": "#ECFDF5",
    "pending": "#6D28D9",
    "pending_bg": "#F3E8FF",
    "danger": "#DC2626",
    "danger_bg": "#FEE2E2",
    "danger_hover": "#FECACA",
    "warning": "#B45309",
    "warning_bg": "#FEF3C7",
    "priority_high": "#DC2626",
    "priority_high_bg": "#FEE2E2",
    "priority_medium": "#EA580C",
    "priority_medium_bg": "#FFEDD5",
    "priority_low": "#059669",
    "priority_low_bg": "#ECFDF5",
    "due_text": "#4C1D95",
    "due_bg": "#EDE9FE",
    "overdue": "#DC2626",
    "overdue_bg": "#FEE2E2",
    "secondary_btn_bg": "#EDE9FE",
    "secondary_btn_fg": "#5B21B6",
    "secondary_btn_hover": "#DDD6FE",
    "scrollbar_bg": "#E9E3FF",
    "scrollbar_thumb": "#C4B5FD",
    "scrollbar_active": "#A78BFA",
}

DARK_COLORS = {
    "bg_app": "#0F172A",
    "bg_card": "#1E293B",
    "bg_card_completed": "#162032",
    "bg_input": "#0F172A",
    "bg_pill": "#2E2654",
    "border": "#334155",
    "border_strong": "#5B4B8A",
    "primary": "#8B5CF6",
    "primary_hover": "#7C3AED",
    "primary_text": "#C4B5FD",
    "text_dark": "#F8FAFC",
    "text_muted": "#94A3B8",
    "text_completed": "#64748B",
    "success": "#34D399",
    "success_bg": "#064E3B",
    "pending": "#C4B5FD",
    "pending_bg": "#2E2654",
    "danger": "#FCA5A5",
    "danger_bg": "#7F1D1D",
    "danger_hover": "#991B1B",
    "warning": "#FDBA74",
    "warning_bg": "#7C2D12",
    "priority_high": "#FCA5A5",
    "priority_high_bg": "#7F1D1D",
    "priority_medium": "#FDBA74",
    "priority_medium_bg": "#7C2D12",
    "priority_low": "#6EE7B7",
    "priority_low_bg": "#064E3B",
    "due_text": "#DDD6FE",
    "due_bg": "#2E2654",
    "overdue": "#FCA5A5",
    "overdue_bg": "#7F1D1D",
    "secondary_btn_bg": "#2E2654",
    "secondary_btn_fg": "#DDD6FE",
    "secondary_btn_hover": "#3B306B",
    "scrollbar_bg": "#1E293B",
    "scrollbar_thumb": "#475569",
    "scrollbar_active": "#8B5CF6",
}

THEMES = {
    "light": LIGHT_COLORS,
    "dark": DARK_COLORS,
}

# Preserve COLORS symbol for backward compatibility.
COLORS = LIGHT_COLORS


def get_palette(theme_name: str) -> dict[str, str]:
    """Return the color palette dictionary for the requested theme."""
    return THEMES.get(theme_name, LIGHT_COLORS)


FONTS = {
    "brand": ("Segoe UI", 22, "bold"),
    "subtitle": ("Segoe UI", 10),
    "section": ("Segoe UI", 11, "bold"),
    "stat_value": ("Segoe UI", 18, "bold"),
    "stat_label": ("Segoe UI", 9, "bold"),
    "card_title": ("Segoe UI", 11, "bold"),
    "card_title_done": ("Segoe UI", 11, "overstrike"),
    "card_desc": ("Segoe UI", 10),
    "card_desc_done": ("Segoe UI", 10, "overstrike"),
    "badge": ("Segoe UI", 8, "bold"),
    "button": ("Segoe UI", 10, "bold"),
    "small_button": ("Segoe UI", 9, "bold"),
    "input": ("Segoe UI", 10),
    "empty_title": ("Segoe UI", 13, "bold"),
    "empty_body": ("Segoe UI", 10),
}


def draw_rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float,
    fill: str,
    outline: str = "",
    width: int = 1,
) -> int:
    """Draw a smooth rounded rectangle onto a Tkinter Canvas."""
    r = max(0.0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + r, y1,
        x1 + r, y1,
        x2 - r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(
        points,
        smooth=True,
        splinesteps=24,
        fill=fill,
        outline=outline,
        width=width,
    )


class RoundedCard(tk.Canvas):
    """Canvas-backed container that renders rounded borders around an inner Frame."""

    def __init__(
        self,
        parent: tk.Misc,
        bg_outer: str = COLORS["bg_app"],
        bg_inner: str = COLORS["bg_card"],
        border_color: str = COLORS["border"],
        radius: int = 14,
        pad_x: int = 16,
        pad_y: int = 12,
        border_width: int = 1,
    ) -> None:
        super().__init__(
            parent,
            bg=bg_outer,
            highlightthickness=0,
            bd=0,
        )
        self.bg_inner = bg_inner
        self.border_color = border_color
        self.radius = radius
        self.pad_x = pad_x
        self.pad_y = pad_y
        self.border_width = border_width

        self.body = tk.Frame(self, bg=bg_inner)
        self._window_id = self.create_window(
            pad_x,
            pad_y,
            window=self.body,
            anchor="nw",
        )
        self._rect_id: int | None = None

        self.bind("<Configure>", self._on_canvas_configure)
        self.body.bind("<Configure>", self._on_body_configure)

    def set_colors(
        self,
        bg_outer: str,
        bg_inner: str,
        border_color: str,
    ) -> None:
        """Update outer, inner, and border colors and redraw the card."""
        self.bg_inner = bg_inner
        self.border_color = border_color
        self.configure(bg=bg_outer)
        self.body.configure(bg=bg_inner)
        self._redraw()

    def _on_body_configure(self, _event: tk.Event) -> None:
        """Resize canvas height to fit inner content."""
        req_height = self.body.winfo_reqheight() + (self.pad_y * 2)
        if req_height > 0 and self.winfo_height() != req_height:
            self.configure(height=req_height)
            self._redraw()

    def _on_canvas_configure(self, event: tk.Event) -> None:
        """Keep the inner frame stretched horizontally and redraw rounded card."""
        inner_width = max(1, event.width - (self.pad_x * 2))
        self.itemconfigure(self._window_id, width=inner_width)
        self._redraw(width=event.width, height=event.height)

    def _redraw(self, width: int | None = None, height: int | None = None) -> None:
        """Redraw the rounded background and border."""
        w = width if width is not None else self.winfo_width()
        h = height if height is not None else self.winfo_height()
        if w <= 2 or h <= 2:
            return
        if self._rect_id is not None:
            self.delete(self._rect_id)
        self._rect_id = draw_rounded_rect(
            self,
            1,
            1,
            w - 2,
            h - 2,
            radius=self.radius,
            fill=self.bg_inner,
            outline=self.border_color,
            width=self.border_width,
        )
        self.lower(self._rect_id)
