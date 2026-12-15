"""Ortak UI tema sabitleri, CustomTkinter/Dark-Tk uyumluluk katmanı ve yeniden kullanılabilir bileşenler."""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from typing import Any, Callable, Optional

from PIL import Image, ImageTk

try:
    import customtkinter as ctk  # type: ignore[import-not-found]

    HAS_CUSTOMTKINTER = True
except ImportError:
    HAS_CUSTOMTKINTER = False
    ctk = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Tema Paleti (Koyu Lacivert / Mavi / Mor)
# ---------------------------------------------------------------------------
BG_APP = "#060B18"
BG_SURFACE = "#0B1120"
BG_CARD = "#111827"
BG_CARD_ALT = "#1E293B"
BG_GRAPH = "#0F172A"

BORDER_SUBTLE = "#1E293B"
BORDER_ACCENT = "#334155"

ACCENT_BLUE = "#3B82F6"
ACCENT_BLUE_HOVER = "#2563EB"
ACCENT_PURPLE = "#8B5CF6"
ACCENT_PURPLE_HOVER = "#7C3AED"
ACCENT_EMERALD = "#10B981"
ACCENT_EMERALD_HOVER = "#059669"
ACCENT_AMBER = "#F59E0B"
ACCENT_AMBER_HOVER = "#D97706"
ACCENT_RED = "#EF4444"
ACCENT_RED_HOVER = "#DC2626"
ACCENT_TEAL = "#14B8A6"
ACCENT_SLATE = "#334155"
ACCENT_SLATE_HOVER = "#475569"

BG_BUYER_BUBBLE = "#0F1B33"
BG_SELLER_BUBBLE = "#1A1330"
BG_PLAYER_BUBBLE = "#1D1A12"
BG_SYSTEM_BUBBLE = "#0C1729"
BG_DISABLED = "#172033"

TEXT_PRIMARY = "#F8FAFC"
TEXT_SECONDARY = "#CBD5E1"
TEXT_MUTED = "#94A3B8"
TEXT_DISABLED = "#64748B"

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ASSETS_IMAGES_DIR = _PROJECT_ROOT / "assets" / "images"


# ---------------------------------------------------------------------------
# CustomTkinter Yoksa Devreye Giren İzole Dark-Tk Uyumluluk Katmanı
# ---------------------------------------------------------------------------
def _resolve_color(color: Any, fallback: str = BG_CARD) -> str:
    if color is None:
        return fallback
    if isinstance(color, (tuple, list)):
        if len(color) >= 2:
            color = color[1]
        elif len(color) == 1:
            color = color[0]
        else:
            return fallback
    text = str(color)
    if text.lower() == "transparent" or not text:
        return fallback
    return text


def _inherit_bg(master: Any, fallback: str = BG_CARD) -> str:
    if master is None:
        return fallback
    for attr in ("_fg_color_resolved",):
        val = getattr(master, attr, None)
        if isinstance(val, str) and val:
            return val
    try:
        bg = master.cget("bg")
        if isinstance(bg, str) and bg:
            return bg
    except Exception:
        pass
    return fallback


if not HAS_CUSTOMTKINTER:

    class _CompatCTkFont(tkfont.Font):
        """tkfont.Font tabanlı CTkFont uyumluluk sınıfı."""

        def __init__(
            self,
            family: Optional[str] = None,
            size: Optional[int] = None,
            weight: str = "normal",
            slant: str = "roman",
            underline: bool = False,
            overstrike: bool = False,
            **kwargs: Any,
        ) -> None:
            normalized_weight = "bold" if str(weight).lower() == "bold" else "normal"
            normalized_slant = "italic" if str(slant).lower() == "italic" else "roman"
            super().__init__(
                family=family or "Segoe UI",
                size=int(size) if size is not None else 13,
                weight=normalized_weight,
                slant=normalized_slant,
                underline=bool(underline),
                overstrike=bool(overstrike),
                **kwargs,
            )

    class _CompatCTkImage:
        """PIL.Image -> ImageTk.PhotoImage uyumluluk sarmalayıcısı."""

        def __init__(
            self,
            light_image: Optional[Image.Image] = None,
            dark_image: Optional[Image.Image] = None,
            size: tuple[int, int] = (20, 20),
        ) -> None:
            self._light_image = light_image
            self._dark_image = dark_image
            self._size = (max(1, int(size[0])), max(1, int(size[1])))
            self._photo: Optional[ImageTk.PhotoImage] = None

        def get_tk_image(self) -> Optional[ImageTk.PhotoImage]:
            if self._photo is not None:
                return self._photo
            source = self._dark_image or self._light_image
            if source is None:
                return None
            resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
            resized = source.resize(self._size, resample)
            self._photo = ImageTk.PhotoImage(resized)
            return self._photo

        def configure(self, **kwargs: Any) -> None:
            if "light_image" in kwargs:
                self._light_image = kwargs["light_image"]
                self._photo = None
            if "dark_image" in kwargs:
                self._dark_image = kwargs["dark_image"]
                self._photo = None
            if "size" in kwargs and kwargs["size"] is not None:
                s = kwargs["size"]
                self._size = (max(1, int(s[0])), max(1, int(s[1])))
                self._photo = None

    class _CompatCTk(tk.Tk):
        """Dark-navy stilize edilmiş CTk kök pencere uyumluluk sınıfı."""

        def __init__(self, fg_color: Any = BG_APP, **kwargs: Any) -> None:
            kwargs.pop("bg_color", None)
            super().__init__(**kwargs)
            self._fg_color_resolved = _resolve_color(fg_color, BG_APP)
            super().configure(bg=self._fg_color_resolved)

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            if "fg_color" in kwargs:
                self._fg_color_resolved = _resolve_color(kwargs.pop("fg_color"), BG_APP)
                kwargs["bg"] = self._fg_color_resolved
            kwargs.pop("bg_color", None)
            return super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)

        config = configure

    class _CompatCTkFrame(tk.Frame):
        """CustomTkinter CTkFrame uyumluluk sınıfı."""

        def __init__(
            self,
            master: Optional[tk.Misc] = None,
            width: Optional[int] = None,
            height: Optional[int] = None,
            corner_radius: Any = None,
            border_width: Optional[int] = None,
            bg_color: Any = "transparent",
            fg_color: Any = None,
            border_color: Any = None,
            **kwargs: Any,
        ) -> None:
            kwargs.pop("background_corner_colors", None)
            self._corner_radius = corner_radius
            parent_bg = _inherit_bg(master, BG_SURFACE)
            if fg_color == "transparent":
                resolved_fg = parent_bg
            elif fg_color is None:
                resolved_fg = BG_CARD
            else:
                resolved_fg = _resolve_color(fg_color, BG_CARD)
            self._fg_color_resolved = resolved_fg

            b_width = int(border_width) if border_width is not None else 0
            b_color = _resolve_color(border_color, BORDER_SUBTLE)
            self._border_width = b_width
            self._border_color = b_color

            frame_kwargs: dict[str, Any] = {
                "bg": resolved_fg,
                "bd": 0,
                "highlightthickness": max(0, min(3, b_width)),
                "highlightbackground": b_color if b_width > 0 else resolved_fg,
                "highlightcolor": b_color if b_width > 0 else resolved_fg,
            }
            if width is not None and width > 0:
                frame_kwargs["width"] = int(width)
            if height is not None and height > 0:
                frame_kwargs["height"] = int(height)
            frame_kwargs.update(kwargs)
            super().__init__(master, **frame_kwargs)

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            kwargs.pop("corner_radius", None)
            kwargs.pop("bg_color", None)
            kwargs.pop("background_corner_colors", None)
            if "fg_color" in kwargs:
                val = kwargs.pop("fg_color")
                if val == "transparent":
                    self._fg_color_resolved = _inherit_bg(self.master, BG_SURFACE)
                else:
                    self._fg_color_resolved = _resolve_color(val, BG_CARD)
                kwargs["bg"] = self._fg_color_resolved
                if self._border_width <= 0:
                    kwargs.setdefault("highlightbackground", self._fg_color_resolved)
                    kwargs.setdefault("highlightcolor", self._fg_color_resolved)
            if "border_width" in kwargs:
                bw = kwargs.pop("border_width")
                self._border_width = int(bw) if bw is not None else 0
                kwargs["highlightthickness"] = max(0, min(3, self._border_width))
                if self._border_width <= 0:
                    kwargs["highlightbackground"] = self._fg_color_resolved
                    kwargs["highlightcolor"] = self._fg_color_resolved
                else:
                    kwargs.setdefault("highlightbackground", self._border_color)
                    kwargs.setdefault("highlightcolor", self._border_color)
            if "border_color" in kwargs:
                self._border_color = _resolve_color(kwargs.pop("border_color"), BORDER_SUBTLE)
                if self._border_width > 0:
                    kwargs["highlightbackground"] = self._border_color
                    kwargs["highlightcolor"] = self._border_color
            return super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)

        config = configure

    class _CompatCTkScrollableFrame(tk.Frame):
        """Canvas + Scrollbar + fare tekeri destekli CTkScrollableFrame uyumluluk sınıfı."""

        _is_shim_scrollable = True

        def __init__(
            self,
            master: Optional[tk.Misc] = None,
            width: Optional[int] = None,
            height: Optional[int] = None,
            corner_radius: Any = None,
            border_width: Optional[int] = None,
            bg_color: Any = "transparent",
            fg_color: Any = None,
            border_color: Any = None,
            scrollbar_fg_color: Any = None,
            scrollbar_button_color: Any = None,
            scrollbar_button_hover_color: Any = None,
            label_fg_color: Any = None,
            label_text_color: Any = None,
            label_text: str = "",
            label_font: Any = None,
            label_anchor: str = "center",
            orientation: str = "vertical",
            **kwargs: Any,
        ) -> None:
            self._destroyed_shim = False
            self._orientation = orientation
            parent_bg = _inherit_bg(master, BG_SURFACE)
            if fg_color == "transparent":
                resolved_fg = parent_bg
            elif fg_color is None:
                resolved_fg = BG_CARD
            else:
                resolved_fg = _resolve_color(fg_color, BG_CARD)
            self._fg_color_resolved = resolved_fg

            outer_kwargs: dict[str, Any] = {
                "fg_color": resolved_fg,
                "border_width": border_width,
                "border_color": border_color,
                "corner_radius": corner_radius,
            }
            if width is not None and width > 0:
                outer_kwargs["width"] = int(width)
            if height is not None and height > 0:
                outer_kwargs["height"] = int(height)

            self._parent_frame = _CompatCTkFrame(master, **outer_kwargs)
            self._parent_frame.grid_rowconfigure(1 if label_text else 0, weight=1)
            self._parent_frame.grid_columnconfigure(0, weight=1)

            if label_text:
                lbl_bg = _resolve_color(label_fg_color, BG_CARD_ALT)
                lbl_fg = _resolve_color(label_text_color, TEXT_PRIMARY)
                self._header_label = tk.Label(
                    self._parent_frame,
                    text=label_text,
                    bg=lbl_bg,
                    fg=lbl_fg,
                    font=label_font,
                    anchor=label_anchor,
                    pady=4,
                )
                self._header_label.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=(4, 2))
                canvas_row = 1
            else:
                self._header_label = None
                canvas_row = 0

            canvas_kwargs: dict[str, Any] = {
                "bg": resolved_fg,
                "highlightthickness": 0,
                "bd": 0,
            }
            if width is not None and width > 0:
                canvas_kwargs["width"] = int(width)
            if height is not None and height > 0:
                canvas_kwargs["height"] = int(height)

            self._parent_canvas = tk.Canvas(self._parent_frame, **canvas_kwargs)
            self._parent_canvas.grid(row=canvas_row, column=0, sticky="nsew", padx=(2, 0), pady=2)

            sb_trough = _resolve_color(scrollbar_fg_color, BG_SURFACE)
            sb_btn = _resolve_color(scrollbar_button_color, BORDER_ACCENT)
            sb_hover = _resolve_color(scrollbar_button_hover_color, ACCENT_BLUE)
            self._scrollbar = tk.Scrollbar(
                self._parent_frame,
                orient=tk.VERTICAL if orientation == "vertical" else tk.HORIZONTAL,
                command=self._parent_canvas.yview if orientation == "vertical" else self._parent_canvas.xview,
                bg=sb_btn,
                troughcolor=sb_trough,
                activebackground=sb_hover,
                highlightthickness=0,
                bd=0,
                relief=tk.FLAT,
                width=10,
            )
            if orientation == "vertical":
                self._scrollbar.grid(row=canvas_row, column=1, sticky="ns", padx=(2, 2), pady=2)
                self._parent_canvas.configure(yscrollcommand=self._scrollbar.set)
            else:
                self._scrollbar.grid(row=canvas_row + 1, column=0, sticky="ew", padx=2, pady=(2, 2))
                self._parent_canvas.configure(xscrollcommand=self._scrollbar.set)

            super().__init__(self._parent_canvas, bg=resolved_fg, highlightthickness=0, bd=0, **kwargs)
            self._canvas_window_id = self._parent_canvas.create_window(
                (0, 0), window=self, anchor="nw"
            )

            self.bind("<Configure>", self._on_inner_configure)
            self._parent_canvas.bind("<Configure>", self._on_canvas_configure)
            self._ensure_mousewheel_hook()

        def _ensure_mousewheel_hook(self) -> None:
            try:
                toplevel = self._parent_frame.winfo_toplevel()
            except Exception:
                return
            if getattr(toplevel, "_shim_scroll_hook_installed", False):
                return
            setattr(toplevel, "_shim_scroll_hook_installed", True)

            def _find_scrollable(widget: Any) -> Optional[_CompatCTkScrollableFrame]:
                curr = widget
                while curr is not None:
                    if getattr(curr, "_is_shim_scrollable", False):
                        return curr
                    curr = getattr(curr, "master", None)
                return None

            def _dispatch_wheel(event: tk.Event[Any]) -> None:
                target = _find_scrollable(event.widget)
                if target is None or target._destroyed_shim:
                    return
                try:
                    if not target.winfo_exists():
                        return
                    canvas = target._parent_canvas
                    if getattr(event, "num", None) == 4:
                        delta = -2
                    elif getattr(event, "num", None) == 5:
                        delta = 2
                    else:
                        raw = getattr(event, "delta", 0)
                        delta = -1 if raw > 0 else 1
                    if target._orientation == "vertical":
                        canvas.yview_scroll(delta, "units")
                    else:
                        canvas.xview_scroll(delta, "units")
                except Exception:
                    pass

            toplevel.bind_all("<MouseWheel>", _dispatch_wheel, add="+")
            toplevel.bind_all("<Button-4>", _dispatch_wheel, add="+")
            toplevel.bind_all("<Button-5>", _dispatch_wheel, add="+")

        def _on_inner_configure(self, _event: tk.Event[Any]) -> None:
            if self._destroyed_shim:
                return
            try:
                bbox = self._parent_canvas.bbox("all")
                if bbox is not None:
                    self._parent_canvas.configure(scrollregion=bbox)
            except Exception:
                pass

        def _on_canvas_configure(self, event: tk.Event[Any]) -> None:
            if self._destroyed_shim:
                return
            try:
                if self._orientation == "vertical" and event.width > 1:
                    self._parent_canvas.itemconfigure(self._canvas_window_id, width=event.width)
                elif self._orientation == "horizontal" and event.height > 1:
                    self._parent_canvas.itemconfigure(self._canvas_window_id, height=event.height)
            except Exception:
                pass

        def pack(self, *args: Any, **kwargs: Any) -> Any:
            return self._parent_frame.pack(*args, **kwargs)

        def grid(self, *args: Any, **kwargs: Any) -> Any:
            return self._parent_frame.grid(*args, **kwargs)

        def place(self, *args: Any, **kwargs: Any) -> Any:
            return self._parent_frame.place(*args, **kwargs)

        def pack_forget(self) -> None:
            self._parent_frame.pack_forget()

        def grid_forget(self) -> None:
            self._parent_frame.grid_forget()

        def place_forget(self) -> None:
            self._parent_frame.place_forget()

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            outer_keys = ("fg_color", "border_width", "border_color", "corner_radius")
            outer_updates = {k: kwargs.pop(k) for k in list(kwargs.keys()) if k in outer_keys}
            if outer_updates:
                self._parent_frame.configure(**outer_updates)
                if "fg_color" in outer_updates:
                    self._fg_color_resolved = self._parent_frame._fg_color_resolved
                    self._parent_canvas.configure(bg=self._fg_color_resolved)
                    super().configure(bg=self._fg_color_resolved)
            kwargs.pop("scrollbar_fg_color", None)
            kwargs.pop("scrollbar_button_color", None)
            kwargs.pop("scrollbar_button_hover_color", None)
            return super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)

        config = configure

        def destroy(self) -> None:
            self._destroyed_shim = True
            try:
                super().destroy()
            except Exception:
                pass
            try:
                if self._parent_frame.winfo_exists():
                    self._parent_frame.destroy()
            except Exception:
                pass

    class _CompatCTkLabel(tk.Label):
        """CustomTkinter CTkLabel uyumluluk sınıfı."""

        def __init__(
            self,
            master: Optional[tk.Misc] = None,
            width: Any = None,
            height: Any = None,
            corner_radius: Any = None,
            bg_color: Any = "transparent",
            fg_color: Any = "transparent",
            text_color: Any = None,
            text_color_disabled: Any = None,
            text: str = "",
            font: Any = None,
            image: Any = None,
            compound: str = "center",
            anchor: str = "center",
            wraplength: int = 0,
            justify: str = "center",
            **kwargs: Any,
        ) -> None:
            self._fg_raw = fg_color
            if fg_color == "transparent" or fg_color is None:
                resolved_bg = _inherit_bg(master, BG_CARD)
            else:
                resolved_bg = _resolve_color(fg_color, BG_CARD)
            self._fg_color_resolved = resolved_bg
            resolved_fg = _resolve_color(text_color, TEXT_PRIMARY)

            self._ctk_image: Any = image
            self._tk_image_ref: Optional[ImageTk.PhotoImage] = None
            tk_img = self._extract_tk_image(image)

            lbl_kwargs: dict[str, Any] = {
                "text": text,
                "bg": resolved_bg,
                "fg": resolved_fg,
                "anchor": anchor,
                "justify": justify,
                "compound": compound if tk_img is not None else tk.NONE,
                "bd": 0,
                "highlightthickness": 0,
            }
            if font is not None:
                lbl_kwargs["font"] = font
            if tk_img is not None:
                lbl_kwargs["image"] = tk_img
            if wraplength and int(wraplength) > 0:
                lbl_kwargs["wraplength"] = int(wraplength)
            lbl_kwargs.update(kwargs)
            super().__init__(master, **lbl_kwargs)

        def _extract_tk_image(self, image: Any) -> Optional[ImageTk.PhotoImage]:
            if image is None:
                self._tk_image_ref = None
                return None
            if isinstance(image, _CompatCTkImage):
                self._tk_image_ref = image.get_tk_image()
                return self._tk_image_ref
            if isinstance(image, ImageTk.PhotoImage):
                self._tk_image_ref = image
                return image
            return None

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            kwargs.pop("corner_radius", None)
            kwargs.pop("bg_color", None)
            kwargs.pop("text_color_disabled", None)
            kwargs.pop("width", None)
            kwargs.pop("height", None)
            if "fg_color" in kwargs:
                val = kwargs.pop("fg_color")
                self._fg_raw = val
                if val == "transparent" or val is None:
                    self._fg_color_resolved = _inherit_bg(self.master, BG_CARD)
                else:
                    self._fg_color_resolved = _resolve_color(val, BG_CARD)
                kwargs["bg"] = self._fg_color_resolved
            if "text_color" in kwargs:
                kwargs["fg"] = _resolve_color(kwargs.pop("text_color"), TEXT_PRIMARY)
            if "image" in kwargs:
                img = kwargs.pop("image")
                self._ctk_image = img
                tk_img = self._extract_tk_image(img)
                kwargs["image"] = tk_img if tk_img is not None else ""
                if tk_img is not None and "compound" not in kwargs:
                    kwargs["compound"] = self.cget("compound") or "left"
            return super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)

        config = configure

    class _CompatCTkButton(tk.Button):
        """Hover efektli ve koyu temalı CTkButton uyumluluk sınıfı."""

        def __init__(
            self,
            master: Optional[tk.Misc] = None,
            width: Optional[int] = None,
            height: Optional[int] = None,
            corner_radius: Any = None,
            border_width: Optional[int] = None,
            border_spacing: int = 2,
            bg_color: Any = "transparent",
            fg_color: Any = None,
            hover_color: Any = None,
            border_color: Any = None,
            text_color: Any = None,
            text_color_disabled: Any = None,
            text: str = "",
            font: Any = None,
            image: Any = None,
            state: str = "normal",
            hover: bool = True,
            command: Optional[Callable[[], Any]] = None,
            compound: str = "left",
            anchor: str = "center",
            **kwargs: Any,
        ) -> None:
            kwargs.pop("background_corner_colors", None)
            self._fg_color = _resolve_color(fg_color, ACCENT_BLUE)
            self._hover_color = _resolve_color(hover_color, ACCENT_BLUE_HOVER)
            self._text_color = _resolve_color(text_color, TEXT_PRIMARY)
            self._text_color_disabled = _resolve_color(text_color_disabled, TEXT_DISABLED)
            self._border_width = int(border_width) if border_width is not None else 0
            self._border_color = _resolve_color(border_color, BORDER_ACCENT)
            self._hover_enabled = bool(hover)
            self._state_value = state

            self._ctk_image = image
            self._tk_image_ref: Optional[ImageTk.PhotoImage] = None
            tk_img = self._extract_tk_image(image)

            pady_px = 7
            if height is not None and int(height) > 22:
                pady_px = max(5, min(14, (int(height) - 22) // 2))

            btn_kwargs: dict[str, Any] = {
                "text": text,
                "bg": BG_DISABLED if state == "disabled" else self._fg_color,
                "fg": self._text_color,
                "activebackground": self._hover_color,
                "activeforeground": self._text_color,
                "disabledforeground": self._text_color_disabled,
                "relief": tk.FLAT,
                "overrelief": tk.FLAT,
                "bd": 0,
                "highlightthickness": max(0, min(2, self._border_width)) if self._border_width > 0 else 1,
                "highlightbackground": (
                    self._border_color if self._border_width > 0 else self._fg_color
                ),
                "highlightcolor": (
                    self._border_color if self._border_width > 0 else self._hover_color
                ),
                "padx": 12,
                "pady": pady_px,
                "anchor": anchor,
                "compound": compound if tk_img is not None else tk.NONE,
                "state": state,
                "cursor": "" if state == "disabled" else "hand2",
            }
            if font is not None:
                btn_kwargs["font"] = font
            if tk_img is not None:
                btn_kwargs["image"] = tk_img
            if command is not None:
                btn_kwargs["command"] = command
            btn_kwargs.update(kwargs)
            super().__init__(master, **btn_kwargs)

            self.bind("<Enter>", self._on_enter)
            self.bind("<Leave>", self._on_leave)

        def _extract_tk_image(self, image: Any) -> Optional[ImageTk.PhotoImage]:
            if image is None:
                self._tk_image_ref = None
                return None
            if isinstance(image, _CompatCTkImage):
                self._tk_image_ref = image.get_tk_image()
                return self._tk_image_ref
            if isinstance(image, ImageTk.PhotoImage):
                self._tk_image_ref = image
                return image
            return None

        def _on_enter(self, _event: tk.Event[Any]) -> None:
            if self._hover_enabled and self._state_value != "disabled":
                try:
                    super().configure(bg=self._hover_color)
                except Exception:
                    pass

        def _on_leave(self, _event: tk.Event[Any]) -> None:
            try:
                target_bg = BG_DISABLED if self._state_value == "disabled" else self._fg_color
                super().configure(bg=target_bg)
            except Exception:
                pass

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            kwargs.pop("corner_radius", None)
            kwargs.pop("bg_color", None)
            kwargs.pop("border_spacing", None)
            kwargs.pop("width", None)
            kwargs.pop("height", None)
            if "fg_color" in kwargs:
                self._fg_color = _resolve_color(kwargs.pop("fg_color"), ACCENT_BLUE)
            if "hover_color" in kwargs:
                self._hover_color = _resolve_color(kwargs.pop("hover_color"), ACCENT_BLUE_HOVER)
                kwargs["activebackground"] = self._hover_color
            if "text_color" in kwargs:
                self._text_color = _resolve_color(kwargs.pop("text_color"), TEXT_PRIMARY)
                kwargs["fg"] = self._text_color
                kwargs["activeforeground"] = self._text_color
            if "text_color_disabled" in kwargs:
                self._text_color_disabled = _resolve_color(
                    kwargs.pop("text_color_disabled"), TEXT_DISABLED
                )
                kwargs["disabledforeground"] = self._text_color_disabled
            if "border_width" in kwargs:
                bw = kwargs.pop("border_width")
                self._border_width = int(bw) if bw is not None else 0
                kwargs["highlightthickness"] = max(0, min(2, self._border_width)) if self._border_width > 0 else 1
            if "border_color" in kwargs:
                self._border_color = _resolve_color(kwargs.pop("border_color"), BORDER_ACCENT)
            if "state" in kwargs:
                self._state_value = str(kwargs["state"])
                kwargs["cursor"] = "" if self._state_value == "disabled" else "hand2"
            if "image" in kwargs:
                img = kwargs.pop("image")
                self._ctk_image = img
                tk_img = self._extract_tk_image(img)
                kwargs["image"] = tk_img if tk_img is not None else ""

            if self._state_value == "disabled":
                kwargs["bg"] = BG_DISABLED
                kwargs["highlightbackground"] = BORDER_SUBTLE
            else:
                kwargs["bg"] = self._fg_color
                kwargs["highlightbackground"] = (
                    self._border_color if self._border_width > 0 else self._fg_color
                )
            return super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)

        config = configure

    class _CompatCTkProgressBar(tk.Canvas):
        """Canvas tabanlı CTkProgressBar uyumluluk sınıfı."""

        def __init__(
            self,
            master: Optional[tk.Misc] = None,
            width: int = 200,
            height: int = 10,
            corner_radius: Any = None,
            border_width: Optional[int] = None,
            bg_color: Any = "transparent",
            fg_color: Any = None,
            border_color: Any = None,
            progress_color: Any = None,
            orientation: str = "horizontal",
            **kwargs: Any,
        ) -> None:
            self._track_color = _resolve_color(fg_color, BG_CARD_ALT)
            self._progress_color = _resolve_color(progress_color, ACCENT_BLUE)
            self._border_color = _resolve_color(border_color, BORDER_SUBTLE)
            self._value: float = 0.5
            self._orientation = orientation
            parent_bg = _inherit_bg(master, BG_CARD)
            super().__init__(
                master,
                width=max(40, int(width)),
                height=max(6, int(height)),
                bg=parent_bg,
                highlightthickness=0,
                bd=0,
            )
            self.bind("<Configure>", lambda _e: self._redraw())
            self._redraw()

        def set(self, value: float) -> None:
            self._value = max(0.0, min(1.0, float(value)))
            self._redraw()

        def get(self) -> float:
            return self._value

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            kwargs.pop("corner_radius", None)
            kwargs.pop("border_width", None)
            kwargs.pop("bg_color", None)
            if "fg_color" in kwargs:
                self._track_color = _resolve_color(kwargs.pop("fg_color"), BG_CARD_ALT)
            if "progress_color" in kwargs:
                self._progress_color = _resolve_color(kwargs.pop("progress_color"), ACCENT_BLUE)
            if "border_color" in kwargs:
                self._border_color = _resolve_color(kwargs.pop("border_color"), BORDER_SUBTLE)
            res = super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)
            self._redraw()
            return res

        config = configure

        def _redraw(self) -> None:
            try:
                self.delete("all")
                w = self.winfo_width()
                h = self.winfo_height()
                if w <= 1:
                    w = int(self.cget("width") or 200)
                if h <= 1:
                    h = int(self.cget("height") or 10)
                self.create_rectangle(0, 0, w, h, fill=self._track_color, outline=self._border_color, width=1)
                if self._value > 0.0:
                    fill_w = max(2, int(round(w * self._value)))
                    self.create_rectangle(0, 0, fill_w, h, fill=self._progress_color, outline="")
            except Exception:
                pass

    class _CompatCTkSegmentedButton(_CompatCTkFrame):
        """values / command / set / get destekli CTkSegmentedButton uyumluluk sınıfı."""

        def __init__(
            self,
            master: Optional[tk.Misc] = None,
            width: Optional[int] = None,
            height: Optional[int] = 32,
            corner_radius: Any = None,
            border_width: Optional[int] = 1,
            bg_color: Any = "transparent",
            fg_color: Any = None,
            selected_color: Any = None,
            selected_hover_color: Any = None,
            unselected_color: Any = None,
            unselected_hover_color: Any = None,
            text_color: Any = None,
            text_color_disabled: Any = None,
            values: Optional[list[str]] = None,
            font: Any = None,
            command: Optional[Callable[[str], Any]] = None,
            **kwargs: Any,
        ) -> None:
            self._seg_fg = _resolve_color(fg_color, BG_SURFACE)
            self._selected_color = _resolve_color(selected_color, ACCENT_BLUE)
            self._selected_hover = _resolve_color(selected_hover_color, ACCENT_BLUE_HOVER)
            self._unselected_color = _resolve_color(unselected_color, BG_CARD_ALT)
            self._unselected_hover = _resolve_color(unselected_hover_color, BORDER_ACCENT)
            self._text_color = _resolve_color(text_color, TEXT_PRIMARY)
            self._font = font
            self._command = command
            self._height = height or 32
            self._values: list[str] = list(values or [])
            self._current_value: str = self._values[0] if self._values else ""
            self._buttons: dict[str, _CompatCTkButton] = {}

            super().__init__(
                master,
                width=width,
                fg_color=self._seg_fg,
                border_width=border_width if border_width is not None else 1,
                border_color=BORDER_ACCENT,
                corner_radius=corner_radius,
            )
            self._rebuild_buttons()

        def _rebuild_buttons(self) -> None:
            for btn in self._buttons.values():
                btn.destroy()
            self._buttons.clear()
            for idx, val in enumerate(self._values):
                self.grid_columnconfigure(idx, weight=1)
                btn = _CompatCTkButton(
                    self,
                    text=val,
                    font=self._font,
                    height=self._height,
                    fg_color=self._unselected_color,
                    hover_color=self._unselected_hover,
                    text_color=self._text_color,
                    border_width=0,
                    command=lambda v=val: self._on_select(v),
                )
                btn.grid(row=0, column=idx, sticky="ew", padx=2, pady=2)
                self._buttons[val] = btn
            self._refresh_selection_visuals()

        def _refresh_selection_visuals(self) -> None:
            for val, btn in self._buttons.items():
                if val == self._current_value:
                    btn.configure(
                        fg_color=self._selected_color,
                        hover_color=self._selected_hover,
                        text_color=TEXT_PRIMARY,
                    )
                else:
                    btn.configure(
                        fg_color=self._unselected_color,
                        hover_color=self._unselected_hover,
                        text_color=TEXT_SECONDARY,
                    )

        def _on_select(self, value: str) -> None:
            self._current_value = value
            self._refresh_selection_visuals()
            if self._command is not None:
                self._command(value)

        def set(self, value: str) -> None:
            if value in self._buttons:
                self._current_value = value
                self._refresh_selection_visuals()

        def get(self) -> str:
            return self._current_value

        def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
            rebuild = False
            if "values" in kwargs:
                self._values = list(kwargs.pop("values") or [])
                if self._values and self._current_value not in self._values:
                    self._current_value = self._values[0]
                rebuild = True
            if "command" in kwargs:
                self._command = kwargs.pop("command")
            if "selected_color" in kwargs:
                self._selected_color = _resolve_color(kwargs.pop("selected_color"), ACCENT_BLUE)
            if "selected_hover_color" in kwargs:
                self._selected_hover = _resolve_color(
                    kwargs.pop("selected_hover_color"), ACCENT_BLUE_HOVER
                )
            if "unselected_color" in kwargs:
                self._unselected_color = _resolve_color(
                    kwargs.pop("unselected_color"), BG_CARD_ALT
                )
            if "unselected_hover_color" in kwargs:
                self._unselected_hover = _resolve_color(
                    kwargs.pop("unselected_hover_color"), BORDER_ACCENT
                )
            if "text_color" in kwargs:
                self._text_color = _resolve_color(kwargs.pop("text_color"), TEXT_PRIMARY)
            if "font" in kwargs:
                self._font = kwargs.pop("font")
                rebuild = True
            res = super().configure(cnf, **kwargs) if cnf is not None else super().configure(**kwargs)
            if rebuild:
                self._rebuild_buttons()
            else:
                self._refresh_selection_visuals()
            return res

        config = configure

    class _CompatCtkNamespace:
        CTk = _CompatCTk
        CTkFrame = _CompatCTkFrame
        CTkScrollableFrame = _CompatCTkScrollableFrame
        CTkLabel = _CompatCTkLabel
        CTkButton = _CompatCTkButton
        CTkProgressBar = _CompatCTkProgressBar
        CTkSegmentedButton = _CompatCTkSegmentedButton
        CTkFont = _CompatCTkFont
        CTkImage = _CompatCTkImage

        @staticmethod
        def set_appearance_mode(_mode: str) -> None:
            return None

        @staticmethod
        def set_default_color_theme(_theme: str) -> None:
            return None

    ctk = _CompatCtkNamespace()  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Yardımcı Fonksiyonlar
# ---------------------------------------------------------------------------
def make_font(size: int, weight: str = "normal", family: str = "Segoe UI") -> Any:
    """Kök pencere oluştuktan sonra CustomTkinter / Tk uyumlu font üretir."""
    normalized_weight = "bold" if str(weight).lower() == "bold" else "normal"
    return ctk.CTkFont(family=family, size=size, weight=normalized_weight)


def load_image(filename: str, size: tuple[int, int]) -> Optional[Any]:
    """assets/images altından PNG yükleyip CTkImage döndürür (import anında çağrılmaz)."""
    path = _ASSETS_IMAGES_DIR / filename
    if not path.is_file():
        return None
    try:
        with Image.open(path) as raw:
            img = raw.convert("RGBA")
        return ctk.CTkImage(light_image=img, dark_image=img, size=size)
    except Exception:
        return None


def format_tl(value: Optional[int]) -> str:
    """Tamsayı fiyatı Türkçe binlik ayraçlı TL metnine çevirir."""
    if value is None:
        return "-"
    return f"{int(value):,} TL".replace(",", ".")


def scroll_to_bottom(scrollable_frame: Any) -> None:
    """CTkScrollableFrame veya shim içerisindeki Canvas'ı en alta kaydırır."""
    try:
        canvas = getattr(scrollable_frame, "_parent_canvas", None)
        if canvas is not None:
            scrollable_frame.update_idletasks()
            canvas.yview_moveto(1.0)
    except Exception:
        pass


def _bind_click_recursive(widget: Any, callback: Callable[[Any], None]) -> None:
    try:
        widget.bind("<Button-1>", callback, add="+")
        if hasattr(widget, "configure"):
            try:
                widget.configure(cursor="hand2")
            except Exception:
                pass
    except Exception:
        pass
    for child in widget.winfo_children():
        _bind_click_recursive(child, callback)


# ---------------------------------------------------------------------------
# Yeniden Kullanılabilir UI Bileşenleri
# ---------------------------------------------------------------------------
class MetricGaugeCard(ctk.CTkFrame):
    """Başlık, büyük değer, renk kodlu ilerleme çubuğu ve alt bilgi gösteren metrik kartı."""

    def __init__(
        self,
        master: Any,
        title: str,
        initial_value: str = "-",
        ratio: float = 1.0,
        subtitle: str = "",
        accent_color: str = ACCENT_BLUE,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", BG_CARD)
        kwargs.setdefault("border_color", BORDER_SUBTLE)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("corner_radius", 12)
        super().__init__(master, **kwargs)

        self._accent_color = accent_color
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        header.grid_columnconfigure(0, weight=1)

        self._title_label = ctk.CTkLabel(
            header,
            text=title,
            font=make_font(12, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        )
        self._title_label.grid(row=0, column=0, sticky="w")

        self._value_label = ctk.CTkLabel(
            header,
            text=initial_value,
            font=make_font(15, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="e",
        )
        self._value_label.grid(row=0, column=1, sticky="e")

        self._progress = ctk.CTkProgressBar(
            self,
            height=9,
            corner_radius=5,
            fg_color=BG_CARD_ALT,
            progress_color=accent_color,
        )
        self._progress.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 4))
        self._progress.set(max(0.0, min(1.0, float(ratio))))

        self._subtitle_label = ctk.CTkLabel(
            self,
            text=subtitle,
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
        )
        self._subtitle_label.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 10))

    def update_metric(
        self,
        value_text: str,
        ratio: float,
        subtitle: str = "",
        accent_color: Optional[str] = None,
    ) -> None:
        clamped = max(0.0, min(1.0, float(ratio)))
        color = accent_color or self._accent_color
        self._value_label.configure(text=value_text)
        self._progress.configure(progress_color=color)
        self._progress.set(clamped)
        self._subtitle_label.configure(text=subtitle)


class AgentStatusCard(ctk.CTkFrame):
    """Alıcı veya Satıcı ajanının aktif strateji, teklif ve son karar gerekçesini gösterir."""

    def __init__(
        self,
        master: Any,
        role_title: str,
        accent_color: str,
        badge_text: str = "",
        offer_text: str = "-",
        action_text: str = "Bekleniyor",
        reason_text: str = "Pazarlık başlatılmaya hazır.",
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", BG_CARD)
        kwargs.setdefault("border_color", accent_color)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("corner_radius", 12)
        super().__init__(master, **kwargs)

        self._accent_color = accent_color
        self.grid_columnconfigure(0, weight=1)

        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        top_row.grid_columnconfigure(0, weight=1)

        self._role_label = ctk.CTkLabel(
            top_row,
            text=role_title,
            font=make_font(13, "bold"),
            text_color=accent_color,
            fg_color="transparent",
            anchor="w",
        )
        self._role_label.grid(row=0, column=0, sticky="w")

        self._badge_label = ctk.CTkLabel(
            top_row,
            text=f" {badge_text} " if badge_text else "",
            font=make_font(11, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color=BG_CARD_ALT,
            corner_radius=6,
            anchor="e",
        )
        self._badge_label.grid(row=0, column=1, sticky="e")

        mid_row = ctk.CTkFrame(self, fg_color="transparent")
        mid_row.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 4))
        mid_row.grid_columnconfigure(0, weight=1)

        self._action_label = ctk.CTkLabel(
            mid_row,
            text=action_text,
            font=make_font(12, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        )
        self._action_label.grid(row=0, column=0, sticky="w")

        self._offer_label = ctk.CTkLabel(
            mid_row,
            text=offer_text,
            font=make_font(14, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="e",
        )
        self._offer_label.grid(row=0, column=1, sticky="e")

        self._reason_label = ctk.CTkLabel(
            self,
            text=reason_text,
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=290,
        )
        self._reason_label.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 10))

    def update_status(
        self,
        badge_text: str,
        action_text: str,
        offer_text: str,
        reason_text: str,
    ) -> None:
        self._badge_label.configure(text=f" {badge_text} " if badge_text else "")
        self._action_label.configure(text=action_text)
        self._offer_label.configure(text=offer_text)
        self._reason_label.configure(text=reason_text)


class ChatBubble(ctk.CTkFrame):
    """Pazarlık sohbetindeki mesajı gönderen rolüne göre biçimlendiren kart."""

    _STYLE_MAP: dict[str, tuple[str, str, str]] = {
        "buyer": (BG_BUYER_BUBBLE, ACCENT_BLUE, ACCENT_BLUE),
        "seller": (BG_SELLER_BUBBLE, ACCENT_PURPLE, ACCENT_PURPLE),
        "player": (BG_PLAYER_BUBBLE, ACCENT_AMBER, ACCENT_AMBER),
        "system": (BG_SYSTEM_BUBBLE, BORDER_ACCENT, ACCENT_EMERALD),
    }

    def __init__(
        self,
        master: Any,
        sender: str,
        sender_title: str,
        round_number: int,
        text: str,
        reason: str = "",
        price: Optional[int] = None,
        badge: str = "",
        **kwargs: Any,
    ) -> None:
        bg_color, border_color, accent_color = self._STYLE_MAP.get(
            sender, (BG_CARD_ALT, BORDER_ACCENT, TEXT_SECONDARY)
        )
        kwargs.setdefault("fg_color", bg_color)
        kwargs.setdefault("border_color", border_color)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("corner_radius", 12)
        super().__init__(master, **kwargs)

        self.grid_columnconfigure(0, weight=1)
        self._last_wrap = 480

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        header.grid_columnconfigure(1, weight=1)

        round_text = "Başlangıç" if round_number == 0 else f"Tur {round_number}"
        round_pill = ctk.CTkLabel(
            header,
            text=f" {round_text} ",
            font=make_font(10, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color=BG_CARD_ALT,
            corner_radius=6,
        )
        round_pill.grid(row=0, column=0, sticky="w", padx=(0, 8))

        title_lbl = ctk.CTkLabel(
            header,
            text=sender_title,
            font=make_font(12, "bold"),
            text_color=accent_color,
            fg_color="transparent",
            anchor="w",
        )
        title_lbl.grid(row=0, column=1, sticky="w")

        right_col = 2
        if badge:
            badge_lbl = ctk.CTkLabel(
                header,
                text=f" {badge} ",
                font=make_font(10, "bold"),
                text_color=TEXT_PRIMARY,
                fg_color=BG_CARD_ALT,
                corner_radius=6,
            )
            badge_lbl.grid(row=0, column=right_col, sticky="e", padx=(6, 0))
            right_col += 1

        if price is not None:
            price_lbl = ctk.CTkLabel(
                header,
                text=f" {format_tl(price)} ",
                font=make_font(11, "bold"),
                text_color=TEXT_PRIMARY,
                fg_color=accent_color,
                corner_radius=6,
            )
            price_lbl.grid(row=0, column=right_col, sticky="e", padx=(6, 0))

        self._msg_label = ctk.CTkLabel(
            self,
            text=text,
            font=make_font(13),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=self._last_wrap,
        )
        self._msg_label.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 4))

        self._reason_label: Optional[Any] = None
        if reason:
            self._reason_label = ctk.CTkLabel(
                self,
                text=f"Gerekçe: {reason}",
                font=make_font(11),
                text_color=TEXT_MUTED,
                fg_color="transparent",
                anchor="w",
                justify="left",
                wraplength=self._last_wrap,
            )
            self._reason_label.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 10))
        else:
            self._msg_label.grid_configure(pady=(2, 10))

        self.bind("<Configure>", self._on_resize, add="+")

    def _on_resize(self, event: tk.Event[Any]) -> None:
        target = max(240, int(event.width) - 32)
        if abs(target - self._last_wrap) > 14:
            self._last_wrap = target
            try:
                self._msg_label.configure(wraplength=target)
                if self._reason_label is not None:
                    self._reason_label.configure(wraplength=target)
            except Exception:
                pass


class ProductCard(ctk.CTkFrame):
    """Ana menüde seçilebilir ürün kartı (ikon, özellikler ve fiyat etiketleri)."""

    def __init__(
        self,
        master: Any,
        product: Any,
        on_select: Callable[[str], None],
        selected: bool = False,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", BG_CARD)
        kwargs.setdefault("border_color", ACCENT_BLUE if selected else BORDER_SUBTLE)
        kwargs.setdefault("border_width", 2 if selected else 1)
        kwargs.setdefault("corner_radius", 14)
        super().__init__(master, **kwargs)

        self.product = product
        self._on_select = on_select
        self._selected = selected
        self._images: list[Any] = []

        self.grid_columnconfigure(1, weight=1)

        icon_name = f"{product.icon_key or product.category.value}.png"
        icon_img = load_image(icon_name, (68, 68))
        if icon_img is not None:
            self._images.append(icon_img)

        icon_box = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_ACCENT,
            border_width=1,
            corner_radius=12,
            width=84,
            height=84,
        )
        icon_box.grid(row=0, column=0, rowspan=3, sticky="n", padx=(14, 12), pady=14)
        icon_label = ctk.CTkLabel(
            icon_box,
            text="" if icon_img is not None else product.category.display_name[:2].upper(),
            image=icon_img,
            font=make_font(16, "bold"),
            text_color=ACCENT_BLUE,
            fg_color="transparent",
        )
        icon_label.pack(padx=8, pady=8)

        # Üst satır: Kategori + Kondisyon rozeti + Seçim göstergesi
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=(14, 2))
        top_row.grid_columnconfigure(0, weight=1)

        cat_badge = ctk.CTkLabel(
            top_row,
            text=f" {product.category.display_name.upper()} ",
            font=make_font(10, "bold"),
            text_color=ACCENT_BLUE,
            fg_color=BG_SURFACE,
            corner_radius=6,
            anchor="w",
        )
        cat_badge.grid(row=0, column=0, sticky="w")

        self._status_pill = ctk.CTkLabel(
            top_row,
            text=" SEÇİLİ " if selected else f" {product.condition} ",
            font=make_font(10, "bold"),
            text_color=TEXT_PRIMARY if selected else TEXT_MUTED,
            fg_color=ACCENT_BLUE if selected else BG_CARD_ALT,
            corner_radius=6,
            anchor="e",
        )
        self._status_pill.grid(row=0, column=1, sticky="e")

        title_lbl = ctk.CTkLabel(
            self,
            text=product.name,
            font=make_font(16, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        )
        title_lbl.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=(2, 4))

        specs_lines = [f"• {spec}" for spec in product.specs[:3]]
        specs_lbl = ctk.CTkLabel(
            self,
            text="\n".join(specs_lines),
            font=make_font(11),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=340,
        )
        specs_lbl.grid(row=2, column=1, sticky="ew", padx=(0, 14), pady=(0, 8))

        # Fiyat özet şeridi
        price_bar = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=10,
        )
        price_bar.grid(row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 14))
        for col in range(3):
            price_bar.grid_columnconfigure(col, weight=1)

        self._make_price_tag(price_bar, 0, "Açılış Fiyatı", format_tl(product.initial_price), TEXT_PRIMARY)
        self._make_price_tag(price_bar, 1, "Hedef Fiyat", format_tl(product.buyer_target_price), ACCENT_EMERALD)
        self._make_price_tag(price_bar, 2, "Maks. Bütçe", format_tl(product.buyer_max_budget), ACCENT_PURPLE)

        _bind_click_recursive(self, lambda _e: self._on_select(self.product.id))

    @staticmethod
    def _make_price_tag(parent: Any, column: int, label: str, value: str, color: str) -> None:
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=0, column=column, sticky="ew", padx=8, pady=6)
        ctk.CTkLabel(
            cell,
            text=label,
            font=make_font(10),
            text_color=TEXT_MUTED,
            fg_color="transparent",
        ).pack(anchor="w")
        ctk.CTkLabel(
            cell,
            text=value,
            font=make_font(12, "bold"),
            text_color=color,
            fg_color="transparent",
        ).pack(anchor="w")

    def set_selected(self, selected: bool) -> None:
        self._selected = selected
        if selected:
            self.configure(border_color=ACCENT_BLUE, border_width=2)
            self._status_pill.configure(
                text=" SEÇİLİ ",
                fg_color=ACCENT_BLUE,
                text_color=TEXT_PRIMARY,
            )
        else:
            self.configure(border_color=BORDER_SUBTLE, border_width=1)
            self._status_pill.configure(
                text=f" {self.product.condition} ",
                fg_color=BG_CARD_ALT,
                text_color=TEXT_MUTED,
            )
