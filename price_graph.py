"""Pazarlık fiyat geçmişi grafiği ve veri serisi çıkarımı (Matplotlib + Tk.Canvas fallback)."""

from __future__ import annotations

import math
import tkinter as tk
from typing import Any, Optional

from models import PricePoint

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    HAS_MATPLOTLIB = True
except ImportError:
    FigureCanvasTkAgg = None
    Figure = None
    FuncFormatter = None
    MaxNLocator = None
    HAS_MATPLOTLIB = False


BG_CARD = "#0F172A"
BG_PLOT = "#0B1120"
GRID_COLOR = "#1E293B"
BORDER_COLOR = "#334155"
TEXT_PRIMARY = "#F8FAFC"
TEXT_SECONDARY = "#CBD5E1"
TEXT_MUTED = "#94A3B8"

COLOR_INITIAL = "#94A3B8"
COLOR_BUYER = "#3B82F6"
COLOR_SELLER = "#A855F7"
COLOR_DEAL = "#10B981"
COLOR_DEAL_BG = "#064E3B"
COLOR_DEAL_EDGE = "#ECFDF5"
COLOR_TARGET = "#F59E0B"


def _format_tl(value: float | int) -> str:
    """Fiyat değerini Türkçe binlik ayraçlı metne çevirir."""
    return f"{int(round(value)):,}".replace(",", ".")


def extract_series(
    price_history: list[PricePoint],
    initial_price: int,
    final_price: Optional[int] = None,
) -> dict[str, Any]:
    """Fiyat geçmişi listesinden grafik serilerini saf veri sözlüğü olarak çıkarır."""
    ordered_points = sorted(price_history, key=lambda point: point.round_number)

    rounds: list[int] = []
    seen_rounds: set[int] = set()
    buyer_rounds: list[int] = []
    buyer_prices: list[int] = []
    seller_rounds: list[int] = []
    seller_prices: list[int] = []
    deal_round: Optional[int] = None
    deal_price: Optional[int] = None

    for point in ordered_points:
        r_num = int(point.round_number)
        if r_num not in seen_rounds:
            seen_rounds.add(r_num)
            rounds.append(r_num)

        if point.buyer_offer is not None:
            buyer_rounds.append(r_num)
            buyer_prices.append(int(point.buyer_offer))

        if point.seller_offer is not None:
            seller_rounds.append(r_num)
            seller_prices.append(int(point.seller_offer))

        if point.deal_price is not None:
            deal_round = r_num
            deal_price = int(point.deal_price)

    if final_price is not None:
        deal_price = int(final_price)
        if deal_round is None and rounds:
            deal_round = rounds[-1]

    return {
        "rounds": rounds,
        "initial_price": int(initial_price),
        "buyer_rounds": buyer_rounds,
        "buyer_prices": buyer_prices,
        "seller_rounds": seller_rounds,
        "seller_prices": seller_prices,
        "deal_round": deal_round,
        "deal_price": deal_price,
    }


class PriceGraphWidget(tk.Frame):
    """Pazarlık turları boyunca alıcı/satıcı fiyat hareketlerini çizen karanlık tema bileşeni."""

    def __init__(self, master: Optional[tk.Misc] = None, **kwargs: Any) -> None:
        kwargs.pop("fg_color", None)
        kwargs.setdefault("bg", BG_CARD)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(master, **kwargs)

        self._last_series: dict[str, Any] = extract_series([], 0, None)
        self._last_target_price: Optional[int] = None

        self.figure: Any = None
        self.canvas: Any = None
        self.tk_canvas: Optional[tk.Canvas] = None

        if HAS_MATPLOTLIB and Figure is not None and FigureCanvasTkAgg is not None:
            self.figure = Figure(figsize=(5.8, 3.2), dpi=100, facecolor=BG_CARD)
            self.canvas = FigureCanvasTkAgg(self.figure, master=self)
            widget = self.canvas.get_tk_widget()
            widget.configure(bg=BG_CARD, highlightthickness=0)
            widget.pack(fill=tk.BOTH, expand=True)
        else:
            self.tk_canvas = tk.Canvas(
                self,
                bg=BG_CARD,
                highlightthickness=0,
                bd=0,
                width=560,
                height=260,
            )
            self.tk_canvas.pack(fill=tk.BOTH, expand=True)
            self.tk_canvas.bind("<Configure>", self._on_canvas_configure)

        self.update_graph([], 0, None, None)

    def _on_canvas_configure(self, _event: tk.Event[Any]) -> None:
        self._render_tk_canvas(self._last_series, self._last_target_price)

    def update_graph(
        self,
        price_history: list[PricePoint],
        initial_price: int,
        final_price: Optional[int] = None,
        target_price: Optional[int] = None,
    ) -> None:
        """Grafiği güncel fiyat serileriyle yeniden çizer."""
        series = extract_series(price_history, initial_price, final_price)
        self._last_series = series
        self._last_target_price = target_price

        if HAS_MATPLOTLIB and self.figure is not None and self.canvas is not None:
            self._render_matplotlib(series, target_price)
        elif self.tk_canvas is not None:
            self._render_tk_canvas(series, target_price)

    @staticmethod
    def _compute_bounds(
        series: dict[str, Any],
        target_price: Optional[int],
    ) -> tuple[float, float, float, float]:
        all_rounds: list[int] = list(series["rounds"])
        if series["deal_round"] is not None:
            all_rounds.append(int(series["deal_round"]))

        if all_rounds:
            min_r = min(all_rounds)
            max_r = max(all_rounds)
        else:
            min_r = 0
            max_r = 1

        if min_r == max_r:
            x_min = float(min_r) - 0.5
            x_max = float(max_r) + 0.5
        else:
            x_min = float(min_r) - 0.35
            x_max = float(max_r) + 0.35

        prices: list[int] = []
        if series["initial_price"] > 0:
            prices.append(int(series["initial_price"]))
        if target_price is not None and target_price > 0:
            prices.append(int(target_price))
        prices.extend(series["buyer_prices"])
        prices.extend(series["seller_prices"])
        if series["deal_price"] is not None:
            prices.append(int(series["deal_price"]))

        if not prices:
            return x_min, x_max, 0.0, 10000.0

        p_min = min(prices)
        p_max = max(prices)
        span = p_max - p_min
        pad = max(300.0, span * 0.16) if span > 0 else max(500.0, p_max * 0.12)
        y_min = max(0.0, float(p_min) - pad)
        y_max = float(p_max) + pad
        if y_max <= y_min:
            y_max = y_min + 1000.0
        return x_min, x_max, y_min, y_max

    def _render_matplotlib(
        self,
        series: dict[str, Any],
        target_price: Optional[int],
    ) -> None:
        self.figure.clear()
        self.figure.patch.set_facecolor(BG_CARD)
        ax = self.figure.add_subplot(111)
        ax.set_facecolor(BG_PLOT)

        for spine_name in ("top", "right"):
            ax.spines[spine_name].set_visible(False)
        for spine_name in ("bottom", "left"):
            ax.spines[spine_name].set_color(BORDER_COLOR)
            ax.spines[spine_name].set_linewidth(0.9)

        ax.grid(True, linestyle="--", linewidth=0.6, color=GRID_COLOR, alpha=0.85)
        ax.set_xlabel("Pazarlık Turu", color=TEXT_SECONDARY, fontsize=9, fontweight="bold")
        ax.set_ylabel("Fiyat (TL)", color=TEXT_SECONDARY, fontsize=9, fontweight="bold")
        ax.tick_params(colors=TEXT_MUTED, labelsize=8)

        if MaxNLocator is not None:
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        if FuncFormatter is not None:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda val, _pos: _format_tl(val)))

        initial_price = series["initial_price"]
        buyer_rounds = series["buyer_rounds"]
        buyer_prices = series["buyer_prices"]
        seller_rounds = series["seller_rounds"]
        seller_prices = series["seller_prices"]
        deal_round = series["deal_round"]
        deal_price = series["deal_price"]

        has_any_series = bool(
            initial_price > 0
            or buyer_rounds
            or seller_rounds
            or deal_price is not None
            or (target_price is not None and target_price > 0)
        )

        if not has_any_series:
            ax.text(
                0.5,
                0.5,
                "Pazarlık başladığında fiyat grafiği burada görünecek",
                transform=ax.transAxes,
                ha="center",
                va="center",
                color=TEXT_MUTED,
                fontsize=9,
            )
            self.figure.tight_layout(pad=1.0)
            self.canvas.draw_idle()
            return

        x_min, x_max, y_min, y_max = self._compute_bounds(series, target_price)
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(y_min, y_max)

        if initial_price > 0:
            ax.axhline(
                initial_price,
                color=COLOR_INITIAL,
                linestyle="--",
                linewidth=1.4,
                label=f"Başlangıç ({_format_tl(initial_price)} TL)",
                zorder=1,
            )

        if target_price is not None and target_price > 0:
            ax.axhline(
                target_price,
                color=COLOR_TARGET,
                linestyle=":",
                linewidth=1.3,
                label=f"Hedef ({_format_tl(target_price)} TL)",
                zorder=1,
            )

        if buyer_rounds:
            ax.plot(
                buyer_rounds,
                buyer_prices,
                color=COLOR_BUYER,
                marker="o",
                markersize=5.5,
                linewidth=2.2,
                label="Alıcı Teklifi",
                zorder=3,
            )

        if seller_rounds:
            ax.plot(
                seller_rounds,
                seller_prices,
                color=COLOR_SELLER,
                marker="s",
                markersize=5.2,
                linewidth=2.2,
                label="Satıcı Teklifi",
                zorder=3,
            )

        if deal_price is not None:
            d_round = (
                int(deal_round)
                if deal_round is not None
                else (max(series["rounds"]) if series["rounds"] else 0)
            )
            ax.scatter(
                [d_round],
                [deal_price],
                color=COLOR_DEAL,
                marker="*",
                s=200,
                edgecolors=COLOR_DEAL_EDGE,
                linewidths=0.9,
                label="Anlaşma",
                zorder=5,
            )
            x_mid = (x_min + x_max) / 2.0
            x_offset = -10 if d_round >= x_mid else 10
            h_align = "right" if d_round >= x_mid else "left"
            y_offset = -18 if deal_price >= (y_min + (y_max - y_min) * 0.82) else 12
            ax.annotate(
                f"Anlaşma: {_format_tl(deal_price)} TL",
                xy=(d_round, deal_price),
                xytext=(x_offset, y_offset),
                textcoords="offset points",
                ha=h_align,
                color=COLOR_DEAL,
                fontsize=8.5,
                fontweight="bold",
                bbox=dict(
                    boxstyle="round,pad=0.28",
                    facecolor=COLOR_DEAL_BG,
                    edgecolor=COLOR_DEAL,
                    alpha=0.92,
                ),
                zorder=6,
            )

        legend = ax.legend(
            loc="upper right",
            frameon=True,
            facecolor=BG_CARD,
            edgecolor=BORDER_COLOR,
            fontsize=7.5,
        )
        if legend is not None:
            for text in legend.get_texts():
                text.set_color(TEXT_PRIMARY)

        self.figure.tight_layout(pad=1.0)
        self.canvas.draw_idle()

    def _render_tk_canvas(
        self,
        series: dict[str, Any],
        target_price: Optional[int],
    ) -> None:
        canvas = self.tk_canvas
        if canvas is None:
            return

        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width <= 1:
            width = int(canvas.cget("width") or 560)
        if height <= 1:
            height = int(canvas.cget("height") or 260)

        canvas.create_rectangle(0, 0, width, height, fill=BG_CARD, outline="")

        margin_left = 74
        margin_right = 20
        margin_top = 34
        margin_bottom = 42
        plot_w = max(80, width - margin_left - margin_right)
        plot_h = max(60, height - margin_top - margin_bottom)
        x0 = margin_left
        y0 = margin_top
        x1 = x0 + plot_w
        y1 = y0 + plot_h

        canvas.create_rectangle(x0, y0, x1, y1, fill=BG_PLOT, outline=BORDER_COLOR, width=1)

        # Üst lejant şeridi
        legend_items: list[tuple[str, str, str]] = [
            (COLOR_INITIAL, "dash", "Başlangıç"),
            (COLOR_BUYER, "line", "Alıcı Teklifi"),
            (COLOR_SELLER, "line", "Satıcı Teklifi"),
        ]
        if target_price is not None and target_price > 0:
            legend_items.append((COLOR_TARGET, "dot", "Hedef"))
        if series["deal_price"] is not None:
            legend_items.append((COLOR_DEAL, "star", "Anlaşma"))

        lx = x0
        ly = 16
        for color, kind, label in legend_items:
            if lx + 85 > width - 8:
                break
            if kind == "dash":
                canvas.create_line(lx, ly, lx + 16, ly, fill=color, width=2, dash=(4, 3))
            elif kind == "dot":
                canvas.create_line(lx, ly, lx + 16, ly, fill=color, width=2, dash=(2, 3))
            elif kind == "star":
                self._draw_star(canvas, lx + 8, ly, 6, color, COLOR_DEAL_EDGE)
            else:
                canvas.create_line(lx, ly, lx + 16, ly, fill=color, width=2.5)
                canvas.create_oval(lx + 5, ly - 3, lx + 11, ly + 3, fill=color, outline=BG_CARD)
            canvas.create_text(
                lx + 21,
                ly,
                text=label,
                anchor="w",
                fill=TEXT_SECONDARY,
                font=("TkDefaultFont", 8),
            )
            lx += 28 + len(label) * 6

        initial_price = series["initial_price"]
        buyer_rounds = series["buyer_rounds"]
        buyer_prices = series["buyer_prices"]
        seller_rounds = series["seller_rounds"]
        seller_prices = series["seller_prices"]
        deal_round = series["deal_round"]
        deal_price = series["deal_price"]

        has_any_series = bool(
            initial_price > 0
            or buyer_rounds
            or seller_rounds
            or deal_price is not None
            or (target_price is not None and target_price > 0)
        )

        # Eksen isimleri
        canvas.create_text(
            x0 + plot_w / 2.0,
            height - 12,
            text="Pazarlık Turu",
            fill=TEXT_SECONDARY,
            font=("TkDefaultFont", 9, "bold"),
        )
        canvas.create_text(
            14,
            y0 + plot_h / 2.0,
            text="Fiyat (TL)",
            angle=90,
            fill=TEXT_SECONDARY,
            font=("TkDefaultFont", 9, "bold"),
        )

        if not has_any_series:
            canvas.create_text(
                x0 + plot_w / 2.0,
                y0 + plot_h / 2.0,
                text="Pazarlık başladığında fiyat grafiği burada görünecek",
                fill=TEXT_MUTED,
                font=("TkDefaultFont", 9),
            )
            return

        x_min, x_max, y_min, y_max = self._compute_bounds(series, target_price)

        def to_px_x(r_val: float) -> float:
            return x0 + ((r_val - x_min) / (x_max - x_min)) * plot_w

        def to_px_y(p_val: float) -> float:
            return y1 - ((p_val - y_min) / (y_max - y_min)) * plot_h

        # Yatay kılavuz çizgileri ve Y ekseni değerleri
        y_ticks = 4
        for idx in range(y_ticks + 1):
            frac = idx / y_ticks
            val = y_min + frac * (y_max - y_min)
            py = to_px_y(val)
            canvas.create_line(x0, py, x1, py, fill=GRID_COLOR, dash=(3, 3))
            canvas.create_text(
                x0 - 6,
                py,
                text=_format_tl(val),
                anchor="e",
                fill=TEXT_MUTED,
                font=("TkDefaultFont", 8),
            )

        # Dikey kılavuz çizgileri ve X ekseni tam sayı tur etiketleri
        int_min = math.ceil(x_min)
        int_max = math.floor(x_max)
        tick_rounds = list(range(int_min, int_max + 1)) if int_max >= int_min else [0]
        if len(tick_rounds) > 12:
            step = max(1, len(tick_rounds) // 10)
            tick_rounds = tick_rounds[::step]
        for r_tick in tick_rounds:
            px = to_px_x(float(r_tick))
            if x0 <= px <= x1:
                canvas.create_line(px, y0, px, y1, fill=GRID_COLOR, dash=(3, 3))
                canvas.create_text(
                    px,
                    y1 + 12,
                    text=str(r_tick),
                    fill=TEXT_MUTED,
                    font=("TkDefaultFont", 8),
                )

        # Başlangıç fiyatı kesikli çizgisi
        if initial_price > 0:
            py_init = to_px_y(float(initial_price))
            canvas.create_line(x0, py_init, x1, py_init, fill=COLOR_INITIAL, width=1.6, dash=(6, 4))

        # Hedef fiyat noktalı çizgisi
        if target_price is not None and target_price > 0:
            py_tgt = to_px_y(float(target_price))
            canvas.create_line(x0, py_tgt, x1, py_tgt, fill=COLOR_TARGET, width=1.5, dash=(2, 4))

        # Alıcı teklifleri
        if buyer_rounds:
            b_coords: list[float] = []
            for r_val, p_val in zip(buyer_rounds, buyer_prices):
                b_coords.extend([to_px_x(float(r_val)), to_px_y(float(p_val))])
            if len(b_coords) >= 4:
                canvas.create_line(*b_coords, fill=COLOR_BUYER, width=2.4)
            for idx in range(0, len(b_coords), 2):
                cx, cy = b_coords[idx], b_coords[idx + 1]
                canvas.create_oval(
                    cx - 4,
                    cy - 4,
                    cx + 4,
                    cy + 4,
                    fill=COLOR_BUYER,
                    outline=BG_PLOT,
                    width=1.2,
                )

        # Satıcı karşı teklifleri
        if seller_rounds:
            s_coords: list[float] = []
            for r_val, p_val in zip(seller_rounds, seller_prices):
                s_coords.extend([to_px_x(float(r_val)), to_px_y(float(p_val))])
            if len(s_coords) >= 4:
                canvas.create_line(*s_coords, fill=COLOR_SELLER, width=2.4)
            for idx in range(0, len(s_coords), 2):
                cx, cy = s_coords[idx], s_coords[idx + 1]
                canvas.create_rectangle(
                    cx - 4,
                    cy - 4,
                    cx + 4,
                    cy + 4,
                    fill=COLOR_SELLER,
                    outline=BG_PLOT,
                    width=1.2,
                )

        # Anlaşma yıldızı ve etiket kutusu
        if deal_price is not None:
            d_round = (
                int(deal_round)
                if deal_round is not None
                else (max(series["rounds"]) if series["rounds"] else 0)
            )
            dx = to_px_x(float(d_round))
            dy = to_px_y(float(deal_price))
            self._draw_star(canvas, dx, dy, 9, COLOR_DEAL, COLOR_DEAL_EDGE)

            label_text = f"Anlaşma: {_format_tl(deal_price)} TL"
            box_w = max(110, len(label_text) * 6 + 14)
            box_h = 22
            bx = dx - box_w - 10 if dx > x0 + plot_w * 0.55 else dx + 10
            bx = max(x0 + 4, min(x1 - box_w - 4, bx))
            by = dy + 12 if dy < y0 + 28 else dy - box_h - 10
            by = max(y0 + 4, min(y1 - box_h - 4, by))

            canvas.create_rectangle(
                bx,
                by,
                bx + box_w,
                by + box_h,
                fill=COLOR_DEAL_BG,
                outline=COLOR_DEAL,
                width=1.2,
            )
            canvas.create_text(
                bx + box_w / 2.0,
                by + box_h / 2.0,
                text=label_text,
                fill=COLOR_DEAL,
                font=("TkDefaultFont", 8, "bold"),
            )

    @staticmethod
    def _draw_star(
        canvas: tk.Canvas,
        cx: float,
        cy: float,
        radius: float,
        fill_color: str,
        outline_color: str,
    ) -> None:
        points: list[float] = []
        inner_r = radius * 0.45
        for i in range(10):
            angle = math.radians(-90 + i * 36)
            r = radius if i % 2 == 0 else inner_r
            points.append(cx + r * math.cos(angle))
            points.append(cy + r * math.sin(angle))
        canvas.create_polygon(*points, fill=fill_color, outline=outline_color, width=1.1)
