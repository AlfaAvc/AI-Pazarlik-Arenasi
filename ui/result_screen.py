"""Oyun sonu analiz, başarımlar, koçluk önerileri ve final fiyat grafiği ekranı."""

from __future__ import annotations

from typing import Any, Callable

from analysis_engine import AnalysisEngine
from endings import EndingManager
from models import (
    Achievement,
    EndingType,
    GameAnalysis,
    GameState,
    PlayerRole,
)
from price_graph import PriceGraphWidget
from ui.components import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_BLUE_HOVER,
    ACCENT_EMERALD,
    ACCENT_EMERALD_HOVER,
    ACCENT_PURPLE,
    ACCENT_RED,
    ACCENT_SLATE,
    ACCENT_SLATE_HOVER,
    ACCENT_TEAL,
    BG_APP,
    BG_CARD,
    BG_CARD_ALT,
    BG_GRAPH,
    BG_SURFACE,
    BORDER_ACCENT,
    BORDER_SUBTLE,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    ctk,
    format_tl,
    make_font,
)

_TIER_STYLE: dict[str, tuple[str, str]] = {
    "gold": (ACCENT_AMBER, "ALTIN"),
    "silver": ("#94A3B8", "GÜMÜŞ"),
    "bronze": ("#D97706", "BRONZ"),
}


class ResultScreenFrame(ctk.CTkFrame):
    """Pazarlık oturumu sonrası performans, başarım ve strateji analiz ekranı."""

    def __init__(
        self,
        master: Any,
        state: GameState,
        on_play_again: Callable[[], None],
        on_main_menu: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", BG_APP)
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, **kwargs)

        self.state = state
        self._on_play_again = on_play_again
        self._on_main_menu = on_main_menu
        self._images: list[Any] = []

        self.analysis: GameAnalysis = (
            state.analysis if state.analysis is not None else AnalysisEngine().analyze(state)
        )
        ending_type = state.ending_type or self.analysis.ending_type or EndingType.NO_AGREEMENT
        self._ending_meta = EndingManager().get_ending_metadata(ending_type)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._scroll_body = ctk.CTkScrollableFrame(
            self,
            fg_color=BG_APP,
            scrollbar_fg_color=BG_SURFACE,
            scrollbar_button_color=BORDER_ACCENT,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        self._scroll_body.grid(row=0, column=0, sticky="nsew", padx=16, pady=(14, 10))
        self._scroll_body.grid_columnconfigure(0, weight=1)

        self._build_ending_banner(self._scroll_body)
        self._build_hero_stats(self._scroll_body)
        self._build_achievements_strip(self._scroll_body)
        self._build_metrics_grid(self._scroll_body)
        self._build_coach_and_graph(self._scroll_body)
        self._build_footer()

    def _build_ending_banner(self, parent: Any) -> None:
        banner_color = self._ending_meta.get("color", ACCENT_BLUE)
        banner = ctk.CTkFrame(
            parent,
            fg_color=BG_SURFACE,
            border_color=banner_color,
            border_width=2,
            corner_radius=14,
        )
        banner.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 12))
        banner.grid_columnconfigure(0, weight=1)

        top_row = ctk.CTkFrame(banner, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 4))
        top_row.grid_columnconfigure(0, weight=1)

        badge_lbl = ctk.CTkLabel(
            top_row,
            text=f" {self._ending_meta.get('badge', 'SONUÇ')} ",
            font=make_font(11, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color=banner_color,
            corner_radius=6,
        )
        badge_lbl.grid(row=0, column=0, sticky="w")

        product_name = self.state.product.name if self.state.product else "Ürün"
        ctk.CTkLabel(
            top_row,
            text=(
                f"Rol: {self.state.player_role.display_name}  •  "
                f"{product_name}  •  {self.state.difficulty.display_name}  •  "
                f"Satıcı: {self.state.seller_personality.display_name}"
            ),
            font=make_font(11, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="e",
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            banner,
            text=self._ending_meta.get("title", self.analysis.ending_title),
            font=make_font(24, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=18, pady=(4, 2))

        ctk.CTkLabel(
            banner,
            text=self._ending_meta.get("subtitle", ""),
            font=make_font(13, "bold"),
            text_color=banner_color,
            fg_color="transparent",
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 6))

        desc = self.analysis.ending_description or self._ending_meta.get("description", "")
        ctk.CTkLabel(
            banner,
            text=desc,
            font=make_font(12),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=1020,
        ).grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 16))

    def _build_hero_stats(self, parent: Any) -> None:
        row_frame = ctk.CTkFrame(parent, fg_color="transparent")
        row_frame.grid(row=1, column=0, sticky="ew", padx=2, pady=(0, 12))
        for col in range(4):
            row_frame.grid_columnconfigure(col, weight=1)

        is_seller = self.state.player_role == PlayerRole.SELLER and self.state.product is not None

        final_price_str = (
            format_tl(self.analysis.final_price)
            if self.analysis.final_price is not None
            else "Anlaşma Yok"
        )
        if is_seller and self.state.product is not None:
            final_sub = (
                f"Taban: {format_tl(self.state.product.seller_min_price)}"
                if self.analysis.final_price is not None
                else "Satış gerçekleşmedi"
            )
            card0_title = "Satış Fiyatı"
        else:
            final_sub = (
                f"Açılış: {format_tl(self.analysis.initial_price)}"
                if self.analysis.final_price is not None
                else "Satın alma gerçekleşmedi"
            )
            card0_title = "Son Fiyat"

        self._make_hero_card(
            row_frame,
            col=0,
            title=card0_title,
            value=final_price_str,
            subtitle=final_sub,
            accent=ACCENT_BLUE,
        )

        score = self.analysis.performance_score
        score_color = (
            ACCENT_EMERALD
            if score >= 70
            else (ACCENT_AMBER if score >= 45 else ACCENT_RED)
        )
        self._make_hero_card(
            row_frame,
            col=1,
            title="Performans Puanı",
            value=f"{score} / 100",
            subtitle="Genel pazarlık verimliliği",
            accent=score_color,
            progress_ratio=score / 100.0,
        )

        self._make_hero_card(
            row_frame,
            col=2,
            title="Kazanılan Unvan",
            value=self.analysis.earned_title,
            subtitle="Oturum profil değerlendirmesi",
            accent=ACCENT_PURPLE,
        )

        if is_seller and self.state.product is not None:
            if self.state.purchased and self.analysis.final_price is not None:
                floor_price = self.state.product.seller_min_price
                margin = max(0, self.analysis.final_price - floor_price)
                margin_pct = (margin / floor_price) * 100.0 if floor_price > 0 else 0.0
                card3_val = format_tl(margin)
                card3_sub = f"Taban fiyata göre +%{margin_pct:.1f} marj"
                card3_accent = ACCENT_EMERALD if margin > 0 else TEXT_MUTED
            else:
                card3_val = format_tl(0)
                card3_sub = "Satış gerçekleşmedi"
                card3_accent = TEXT_MUTED
            self._make_hero_card(
                row_frame,
                col=3,
                title="Taban Üstü Kâr",
                value=card3_val,
                subtitle=card3_sub,
                accent=card3_accent,
            )
        else:
            savings_pct_str = f"%{self.analysis.savings_percentage:.1f}"
            self._make_hero_card(
                row_frame,
                col=3,
                title="Toplam Tasarruf",
                value=format_tl(self.analysis.total_savings),
                subtitle=f"Liste fiyatına göre {savings_pct_str} indirim",
                accent=ACCENT_EMERALD if self.analysis.total_savings > 0 else TEXT_MUTED,
            )

    @staticmethod
    def _make_hero_card(
        parent: Any,
        col: int,
        title: str,
        value: str,
        subtitle: str,
        accent: str,
        progress_ratio: float | None = None,
    ) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=BG_CARD,
            border_color=BORDER_ACCENT,
            border_width=1,
            corner_radius=12,
        )
        card.grid(row=0, column=col, sticky="nsew", padx=5)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text=title,
            font=make_font(12, "bold"),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            card,
            text=value,
            font=make_font(19, "bold"),
            text_color=accent,
            fg_color="transparent",
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 4))

        if progress_ratio is not None:
            bar = ctk.CTkProgressBar(
                card,
                height=8,
                corner_radius=4,
                fg_color=BG_CARD_ALT,
                progress_color=accent,
            )
            bar.grid(row=2, column=0, sticky="ew", padx=14, pady=(2, 6))
            bar.set(max(0.0, min(1.0, float(progress_ratio))))
            sub_row = 3
        else:
            sub_row = 2

        ctk.CTkLabel(
            card,
            text=subtitle,
            font=make_font(11),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=230,
        ).grid(row=sub_row, column=0, sticky="w", padx=14, pady=(0, 12))

    def _build_achievements_strip(self, parent: Any) -> None:
        strip = ctk.CTkFrame(
            parent,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=14,
        )
        strip.grid(row=2, column=0, sticky="ew", padx=6, pady=(0, 12))
        strip.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(strip, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 8))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Kazanılan Başarımlar",
            font=make_font(15, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            hdr,
            text=f" {len(self.analysis.achievements)} Rozet ",
            font=make_font(11, "bold"),
            text_color=ACCENT_AMBER,
            fg_color=BG_CARD_ALT,
            corner_radius=6,
        ).grid(row=0, column=1, sticky="e")

        if not self.analysis.achievements:
            empty_box = ctk.CTkFrame(
                strip,
                fg_color=BG_CARD,
                border_color=BORDER_SUBTLE,
                border_width=1,
                corner_radius=10,
            )
            empty_box.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
            ctk.CTkLabel(
                empty_box,
                text=(
                    "Bu oturumda henüz başarım rozeti kazanılmadı. Detaylı inceleme ve "
                    "hedefli karşı tekliflerle yeni başarımların kilidini açabilirsiniz."
                ),
                font=make_font(12),
                text_color=TEXT_MUTED,
                fg_color="transparent",
                anchor="w",
                justify="left",
                wraplength=980,
            ).pack(anchor="w", padx=14, pady=12)
            return

        grid_box = ctk.CTkFrame(strip, fg_color="transparent")
        grid_box.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 14))
        cols = min(3, max(1, len(self.analysis.achievements)))
        for col in range(cols):
            grid_box.grid_columnconfigure(col, weight=1)

        for idx, ach in enumerate(self.analysis.achievements):
            r = idx // cols
            c = idx % cols
            self._make_achievement_card(grid_box, ach, r, c)

    @staticmethod
    def _make_achievement_card(
        parent: Any, ach: Achievement, row: int, col: int
    ) -> None:
        tier_color, tier_label = _TIER_STYLE.get(ach.tier, (ACCENT_BLUE, "ROZET"))
        card = ctk.CTkFrame(
            parent,
            fg_color=BG_CARD,
            border_color=tier_color,
            border_width=1,
            corner_radius=10,
        )
        card.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
        card.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top,
            text=f"{ach.icon} {ach.title}",
            font=make_font(13, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            top,
            text=f" {tier_label} ",
            font=make_font(10, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color=tier_color,
            corner_radius=6,
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            card,
            text=ach.description,
            font=make_font(11),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=290,
        ).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))

    def _build_metrics_grid(self, parent: Any) -> None:
        section = ctk.CTkFrame(
            parent,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=14,
        )
        section.grid(row=3, column=0, sticky="ew", padx=6, pady=(0, 12))
        section.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            section,
            text="Detaylı Pazarlık Metrikleri",
            font=make_font(15, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))

        grid = ctk.CTkFrame(section, fg_color="transparent")
        grid.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 14))
        for col in range(3):
            grid.grid_columnconfigure(col, weight=1)

        defect = self.analysis.defect_revealed
        if defect is not None:
            detected_txt = (
                "Tespit Edildi" if self.analysis.defect_was_detected else "Tespit Edilemedi (Gizli)"
            )
            defect_value = (
                f"{defect.name} ({defect.severity.display_name}) — {detected_txt}"
            )
            defect_color = ACCENT_TEAL if self.analysis.defect_was_detected else ACCENT_RED
        else:
            defect_value = "Kusursuz (Gerçek ürün kusuru bulunmuyor)"
            defect_color = ACCENT_EMERALD

        is_seller = self.state.player_role == PlayerRole.SELLER and self.state.product is not None
        metrics: list[tuple[str, str, str, int]] = [
            ("Oyuncu Rolü", self.state.player_role.display_name, ACCENT_PURPLE, 1),
            ("Başlangıç Fiyatı", format_tl(self.analysis.initial_price), TEXT_PRIMARY, 1),
            (
                "Satış Fiyatı" if is_seller else "Son Fiyat",
                format_tl(self.analysis.final_price)
                if self.analysis.final_price is not None
                else "Anlaşma Yok (-)",
                ACCENT_BLUE,
                1,
            ),
        ]
        if is_seller and self.state.product is not None:
            floor_price = self.state.product.seller_min_price
            margin = (
                max(0, self.analysis.final_price - floor_price)
                if self.state.purchased and self.analysis.final_price is not None
                else 0
            )
            metrics.extend(
                [
                    ("Satıcı Taban Fiyatı", format_tl(floor_price), TEXT_PRIMARY, 1),
                    ("Taban Üstü Kâr", format_tl(margin), ACCENT_EMERALD, 1),
                    ("Alıcı Başlangıç Bütçesi", format_tl(self.analysis.initial_budget), TEXT_PRIMARY, 1),
                ]
            )
        else:
            metrics.extend(
                [
                    ("Toplam Tasarruf", format_tl(self.analysis.total_savings), ACCENT_EMERALD, 1),
                    ("Tasarruf Yüzdesi", f"%{self.analysis.savings_percentage:.2f}", ACCENT_EMERALD, 1),
                    ("Başlangıç Bütçesi", format_tl(self.analysis.initial_budget), TEXT_PRIMARY, 1),
                    ("Kalan Bütçe", format_tl(self.analysis.remaining_budget), ACCENT_PURPLE, 1),
                ]
            )
        metrics.extend(
            [
                ("Son Sabır Puanı", f"{self.analysis.final_patience} / 100", TEXT_PRIMARY, 1),
                ("Son Güven Puanı", f"{self.analysis.final_trust} / 100", TEXT_PRIMARY, 1),
                (
                    "Pazarlık Turu Sayısı",
                    f"{self.analysis.rounds_played} / {self.analysis.max_rounds}",
                    TEXT_PRIMARY,
                    1,
                ),
                (
                    "İnceleme Sonucu",
                    f"{self.analysis.inspection_status.display_name} — {self.analysis.inspection_summary}",
                    TEXT_SECONDARY,
                    3,
                ),
                ("Gerçek Ürün Kusuru Durumu", defect_value, defect_color, 3),
            ]
        )

        row_idx = 0
        col_idx = 0
        for label, value, color, span in metrics:
            if span == 3 and col_idx != 0:
                row_idx += 1
                col_idx = 0
            cell = ctk.CTkFrame(
                grid,
                fg_color=BG_CARD,
                border_color=BORDER_SUBTLE,
                border_width=1,
                corner_radius=10,
            )
            cell.grid(
                row=row_idx,
                column=col_idx,
                columnspan=span,
                sticky="nsew",
                padx=4,
                pady=4,
            )
            cell.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                cell,
                text=label,
                font=make_font(11),
                text_color=TEXT_MUTED,
                fg_color="transparent",
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 2))

            ctk.CTkLabel(
                cell,
                text=value,
                font=make_font(13, "bold"),
                text_color=color,
                fg_color="transparent",
                anchor="w",
                justify="left",
                wraplength=920 if span == 3 else 300,
            ).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

            if span == 3:
                row_idx += 1
                col_idx = 0
            else:
                col_idx += 1
                if col_idx >= 3:
                    row_idx += 1
                    col_idx = 0

    def _build_coach_and_graph(self, parent: Any) -> None:
        split = ctk.CTkFrame(parent, fg_color="transparent")
        split.grid(row=4, column=0, sticky="ew", padx=2, pady=(0, 8))
        split.grid_columnconfigure(0, weight=1)
        split.grid_columnconfigure(1, weight=1)

        # Sol: Kural Tabanlı Yapay Zekâ Koç Analizi
        coach = ctk.CTkFrame(
            split,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=14,
        )
        coach.grid(row=0, column=0, sticky="nsew", padx=(4, 6))
        coach.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            coach,
            text="Kural Tabanlı Koç Değerlendirmesi",
            font=make_font(15, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        coach_cards: list[tuple[str, str, str]] = [
            ("En İyi Karar", self.analysis.best_decision, ACCENT_EMERALD),
            ("En Büyük Hata", self.analysis.biggest_mistake, ACCENT_AMBER),
            ("Daha İyi Strateji Önerisi", self.analysis.strategy_recommendation, ACCENT_BLUE),
        ]
        for idx, (title, body_text, accent) in enumerate(coach_cards, start=1):
            box = ctk.CTkFrame(
                coach,
                fg_color=BG_CARD,
                border_color=accent,
                border_width=1,
                corner_radius=10,
            )
            box.grid(row=idx, column=0, sticky="ew", padx=14, pady=(0, 10))
            box.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                box,
                text=title,
                font=make_font(12, "bold"),
                text_color=accent,
                fg_color="transparent",
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 3))

            ctk.CTkLabel(
                box,
                text=body_text,
                font=make_font(12),
                text_color=TEXT_SECONDARY,
                fg_color="transparent",
                anchor="w",
                justify="left",
                wraplength=460,
            ).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))

        # Sağ: Final Fiyat Seyri Grafiği
        graph_card = ctk.CTkFrame(
            split,
            fg_color=BG_GRAPH,
            border_color=BORDER_ACCENT,
            border_width=1,
            corner_radius=14,
        )
        graph_card.grid(row=0, column=1, sticky="nsew", padx=(6, 4))
        graph_card.grid_rowconfigure(1, weight=1)
        graph_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            graph_card,
            text="Final Fiyat Seyri Grafiği",
            font=make_font(15, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))

        self.price_graph = PriceGraphWidget(graph_card)
        self.price_graph.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 12))

        target_price = (
            self.state.product.buyer_target_price
            if self.state.product is not None
            else None
        )
        self.price_graph.update_graph(
            price_history=self.state.price_history,
            initial_price=self.analysis.initial_price,
            final_price=self.analysis.final_price,
            target_price=target_price,
        )

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=0,
        )
        footer.grid(row=1, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            footer,
            text="Aynı ayarla yeni bir deneme başlatabilir veya ana menüden ürün/strateji değiştirebilirsiniz.",
            font=make_font(12),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=24, pady=14)

        btn_wrap = ctk.CTkFrame(footer, fg_color="transparent")
        btn_wrap.grid(row=0, column=1, sticky="e", padx=24, pady=12)

        self._menu_btn = ctk.CTkButton(
            btn_wrap,
            text="Ana Menü",
            font=make_font(13, "bold"),
            fg_color=ACCENT_SLATE,
            hover_color=ACCENT_SLATE_HOVER,
            text_color=TEXT_PRIMARY,
            corner_radius=10,
            height=42,
            width=160,
            command=self._on_main_menu,
        )
        self._menu_btn.pack(side="left", padx=(0, 10))

        self._replay_btn = ctk.CTkButton(
            btn_wrap,
            text="Yeniden Oyna",
            font=make_font(14, "bold"),
            fg_color=ACCENT_EMERALD_HOVER,
            hover_color=ACCENT_EMERALD,
            text_color=TEXT_PRIMARY,
            corner_radius=10,
            height=42,
            width=200,
            command=self._on_play_again,
        )
        self._replay_btn.pack(side="left")

    def cleanup(self) -> None:
        """Kaynak referanslarını temizler."""
        self._images.clear()
