"""Aktif pazarlık arena ekranı: canlı sohbet, ajan kartları, metrikler, grafik ve oyuncu müdahaleleri."""

from __future__ import annotations

from typing import Any, Callable, Optional

from game_engine import GameEngine
from models import (
    DefectSeverity,
    GameState,
    InspectionType,
    PlayerIntervention,
    PlayerRole,
)
from price_graph import PriceGraphWidget
from ui.components import (
    ACCENT_AMBER,
    ACCENT_AMBER_HOVER,
    ACCENT_BLUE,
    ACCENT_BLUE_HOVER,
    ACCENT_EMERALD,
    ACCENT_EMERALD_HOVER,
    ACCENT_PURPLE,
    ACCENT_PURPLE_HOVER,
    ACCENT_RED,
    ACCENT_RED_HOVER,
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
    AgentStatusCard,
    ChatBubble,
    MetricGaugeCard,
    ctk,
    format_tl,
    load_image,
    make_font,
    scroll_to_bottom,
)


class GameScreenFrame(ctk.CTkFrame):
    """Canlı çoklu ajan pazarlık ekranı ve oyuncu müdahale konsolu."""

    def __init__(
        self,
        master: Any,
        engine: GameEngine,
        on_game_finished: Callable[[GameState], None],
        on_back_to_menu: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", BG_APP)
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, **kwargs)

        self.engine = engine
        self._on_game_finished = on_game_finished
        self._on_back_to_menu = on_back_to_menu

        self._busy: bool = False
        self._after_ids: list[str] = []
        self._destroyed: bool = False
        self._rendered_chat_count: int = 0
        self._images: list[Any] = []
        self._action_buttons: dict[Optional[PlayerIntervention], Any] = {}

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_main_workspace()
        self._build_control_bar()

        self._refresh_all()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=0,
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_wrap = ctk.CTkFrame(header, fg_color="transparent")
        title_wrap.grid(row=0, column=0, sticky="w", padx=18, pady=10)

        ctk.CTkLabel(
            title_wrap,
            text="AI PAZARLIK ARENASI",
            font=make_font(18, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).pack(anchor="w")

        self._header_sub_lbl = ctk.CTkLabel(
            title_wrap,
            text="",
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
        )
        self._header_sub_lbl.pack(anchor="w")

        pills_wrap = ctk.CTkFrame(header, fg_color="transparent")
        pills_wrap.grid(row=0, column=1, sticky="e", padx=12, pady=10)

        self._round_pill = ctk.CTkLabel(
            pills_wrap,
            text=" Tur 0 / 10 ",
            font=make_font(12, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color=ACCENT_BLUE,
            corner_radius=8,
        )
        self._round_pill.pack(side="left", padx=(0, 8))

        self._meta_pill = ctk.CTkLabel(
            pills_wrap,
            text="",
            font=make_font(11, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color=BG_CARD_ALT,
            corner_radius=8,
        )
        self._meta_pill.pack(side="left", padx=(0, 12))

        self._menu_btn = ctk.CTkButton(
            pills_wrap,
            text="Ana Menü",
            font=make_font(12, "bold"),
            fg_color=ACCENT_SLATE,
            hover_color=ACCENT_SLATE_HOVER,
            text_color=TEXT_PRIMARY,
            corner_radius=8,
            height=34,
            width=110,
            command=self._handle_back_to_menu,
        )
        self._menu_btn.pack(side="left")

    def _build_main_workspace(self) -> None:
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.grid(row=1, column=0, sticky="nsew", padx=12, pady=(10, 8))
        workspace.grid_rowconfigure(0, weight=1)
        workspace.grid_columnconfigure(0, weight=0, minsize=356)
        workspace.grid_columnconfigure(1, weight=1)

        # Sol Sütun: Ürün, Ajanlar, İnceleme ve Canlı Metrikler
        left_col = ctk.CTkScrollableFrame(
            workspace,
            width=340,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
            scrollbar_fg_color=BG_SURFACE,
            scrollbar_button_color=BORDER_ACCENT,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_col.grid_columnconfigure(0, weight=1)

        # Kompakt Ürün + İnceleme Kartı
        self._product_card = ctk.CTkFrame(
            left_col,
            fg_color=BG_CARD,
            border_color=BORDER_ACCENT,
            border_width=1,
            corner_radius=12,
        )
        self._product_card.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 8))
        self._product_card.grid_columnconfigure(1, weight=1)

        state = self.engine.state
        product = state.product
        icon_file = (
            f"{product.icon_key or product.category.value}.png"
            if product is not None
            else "smartphone.png"
        )
        prod_img = load_image(icon_file, (48, 48))
        if prod_img is not None:
            self._images.append(prod_img)

        icon_box = ctk.CTkFrame(
            self._product_card,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=10,
            width=60,
            height=60,
        )
        icon_box.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(10, 10), pady=(10, 6))
        ctk.CTkLabel(
            icon_box,
            text="" if prod_img is not None else "ÜRÜN",
            image=prod_img,
            font=make_font(11, "bold"),
            text_color=ACCENT_BLUE,
            fg_color="transparent",
        ).pack(padx=6, pady=6)

        self._prod_name_lbl = ctk.CTkLabel(
            self._product_card,
            text=product.name if product is not None else "Ürün",
            font=make_font(14, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
            wraplength=220,
            justify="left",
        )
        self._prod_name_lbl.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=(10, 2))

        self._prod_cond_lbl = ctk.CTkLabel(
            self._product_card,
            text=state.product_condition,
            font=make_font(11),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        )
        self._prod_cond_lbl.grid(row=1, column=1, sticky="nw", padx=(0, 10), pady=(0, 6))

        prices_row = ctk.CTkFrame(
            self._product_card,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=8,
        )
        prices_row.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(2, 8))
        prices_row.grid_columnconfigure(0, weight=1)
        prices_row.grid_columnconfigure(1, weight=1)

        self._open_price_lbl = ctk.CTkLabel(
            prices_row,
            text="",
            font=make_font(11, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        )
        self._open_price_lbl.grid(row=0, column=0, sticky="w", padx=10, pady=6)

        self._target_price_lbl = ctk.CTkLabel(
            prices_row,
            text="",
            font=make_font(11, "bold"),
            text_color=ACCENT_EMERALD,
            fg_color="transparent",
            anchor="e",
        )
        self._target_price_lbl.grid(row=0, column=1, sticky="e", padx=10, pady=6)

        insp_hdr = ctk.CTkFrame(self._product_card, fg_color="transparent")
        insp_hdr.grid(row=3, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 4))
        insp_hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            insp_hdr,
            text="İnceleme & Kusur Durumu",
            font=make_font(11, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._inspection_badge = ctk.CTkLabel(
            insp_hdr,
            text="",
            font=make_font(10, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color=BG_CARD_ALT,
            corner_radius=6,
        )
        self._inspection_badge.grid(row=0, column=1, sticky="e")

        self._inspection_summary_lbl = ctk.CTkLabel(
            self._product_card,
            text="",
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=296,
        )
        self._inspection_summary_lbl.grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 6)
        )

        self._defect_status_lbl = ctk.CTkLabel(
            self._product_card,
            text="",
            font=make_font(11, "bold"),
            text_color=ACCENT_EMERALD,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=296,
        )
        self._defect_status_lbl.grid(
            row=5, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10)
        )

        # Ajan Durum Kartları
        is_seller = state.player_role == PlayerRole.SELLER
        self._buyer_card = AgentStatusCard(
            left_col,
            role_title="Alıcı Ajan (AI)" if is_seller else "Alıcı Ajan (Siz)",
            accent_color=ACCENT_BLUE,
        )
        self._buyer_card.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))

        self._seller_card = AgentStatusCard(
            left_col,
            role_title="Satıcı Ajan (Siz)" if is_seller else "Satıcı Ajan (AI)",
            accent_color=ACCENT_PURPLE,
        )
        self._seller_card.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))

        # 3 Canlı Metrik Kartı
        self._budget_gauge = MetricGaugeCard(
            left_col,
            title="Kalan Bütçe",
            initial_value=format_tl(state.buyer_budget),
            ratio=1.0,
            subtitle="",
            accent_color=ACCENT_BLUE,
        )
        self._budget_gauge.grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 8))

        self._patience_gauge = MetricGaugeCard(
            left_col,
            title="Alıcı Sabrı",
            initial_value="100 / 100",
            ratio=1.0,
            subtitle="",
            accent_color=ACCENT_EMERALD,
        )
        self._patience_gauge.grid(row=4, column=0, sticky="ew", padx=8, pady=(0, 8))

        self._trust_gauge = MetricGaugeCard(
            left_col,
            title="Satıcı Güveni",
            initial_value="50 / 100",
            ratio=0.5,
            subtitle="",
            accent_color=ACCENT_AMBER,
        )
        self._trust_gauge.grid(row=5, column=0, sticky="ew", padx=8, pady=(0, 8))

        # Sağ Alan: Üstte Canlı Sohbet, Altta Fiyat Grafiği
        right_col = ctk.CTkFrame(workspace, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew")
        right_col.grid_rowconfigure(0, weight=3)
        right_col.grid_rowconfigure(1, weight=2)
        right_col.grid_columnconfigure(0, weight=1)

        # Sohbet Paneli
        chat_panel = ctk.CTkFrame(
            right_col,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
        )
        chat_panel.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        chat_panel.grid_rowconfigure(1, weight=1)
        chat_panel.grid_columnconfigure(0, weight=1)

        chat_hdr = ctk.CTkFrame(chat_panel, fg_color="transparent")
        chat_hdr.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))
        chat_hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            chat_hdr,
            text="Canlı Pazarlık Sohbeti",
            font=make_font(14, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._chat_status_lbl = ctk.CTkLabel(
            chat_hdr,
            text="Hazır",
            font=make_font(11, "bold"),
            text_color=ACCENT_EMERALD,
            fg_color="transparent",
            anchor="e",
        )
        self._chat_status_lbl.grid(row=0, column=1, sticky="e")

        self._chat_scroll = ctk.CTkScrollableFrame(
            chat_panel,
            fg_color=BG_APP,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=10,
            scrollbar_fg_color=BG_SURFACE,
            scrollbar_button_color=BORDER_ACCENT,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        self._chat_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self._chat_scroll.grid_columnconfigure(0, weight=1)

        # Canlı Fiyat Grafiği Paneli
        graph_panel = ctk.CTkFrame(
            right_col,
            fg_color=BG_GRAPH,
            border_color=BORDER_ACCENT,
            border_width=1,
            corner_radius=12,
        )
        graph_panel.grid(row=1, column=0, sticky="nsew")
        graph_panel.grid_rowconfigure(1, weight=1)
        graph_panel.grid_columnconfigure(0, weight=1)

        graph_hdr = ctk.CTkFrame(graph_panel, fg_color="transparent")
        graph_hdr.grid(row=0, column=0, sticky="ew", padx=14, pady=(8, 2))
        graph_hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            graph_hdr,
            text="Canlı Fiyat Seyri",
            font=make_font(13, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._spread_lbl = ctk.CTkLabel(
            graph_hdr,
            text="",
            font=make_font(11, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="e",
        )
        self._spread_lbl.grid(row=0, column=1, sticky="e")

        self.price_graph = PriceGraphWidget(graph_panel)
        self.price_graph.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _build_control_bar(self) -> None:
        is_seller = self.engine.state.player_role == PlayerRole.SELLER

        bar = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=0,
        )
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(bar, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(8, 4))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text=(
                "Satıcı Müdahale Konsolu (Siz: Satıcı)"
                if is_seller
                else "Oyuncu Müdahale Konsolu (Siz: Alıcı)"
            ),
            font=make_font(12, "bold"),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._action_hint_lbl = ctk.CTkLabel(
            hdr,
            text="Sıradaki tur için bir müdahale seçin veya doğrudan ilerleyin.",
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="e",
        )
        self._action_hint_lbl.grid(row=0, column=1, sticky="e")

        # Üst düğme sırası
        row1 = ctk.CTkFrame(bar, fg_color="transparent")
        row1.grid(row=1, column=0, sticky="ew", padx=14, pady=(2, 4))
        self._row1 = row1
        for col in range(4):
            row1.grid_columnconfigure(col, weight=1)

        if is_seller:
            row1_specs: list[tuple[PlayerIntervention, str, str, str]] = [
                (
                    PlayerIntervention.SELLER_HOLD_FIRM,
                    "Fiyatı Sert Koru",
                    "#B45309",
                    ACCENT_AMBER_HOVER,
                ),
                (
                    PlayerIntervention.SELLER_OFFER_CONCESSION,
                    "Makul İndirim Yap",
                    "#0F766E",
                    ACCENT_TEAL,
                ),
                (
                    PlayerIntervention.SELLER_JUSTIFY_VALUE,
                    "Ürünün Değerini Savun",
                    ACCENT_PURPLE_HOVER,
                    ACCENT_PURPLE,
                ),
                (
                    PlayerIntervention.SELLER_DISCLOSE_DEFECT,
                    "Kusuru Şeffaf Paylaş",
                    "#1D4ED8",
                    ACCENT_BLUE_HOVER,
                ),
            ]
        else:
            row1_specs = [
                (
                    PlayerIntervention.MORE_AGGRESSIVE,
                    "Daha Agresif Pazarlık Yap",
                    "#B45309",
                    ACCENT_AMBER_HOVER,
                ),
                (
                    PlayerIntervention.BE_PATIENT,
                    "Sabırlı Ol",
                    "#0F766E",
                    ACCENT_TEAL,
                ),
                (
                    PlayerIntervention.PERSUADE_SELLER,
                    "Satıcıyı İkna Etmeye Çalış",
                    ACCENT_PURPLE_HOVER,
                    ACCENT_PURPLE,
                ),
                (
                    PlayerIntervention.INSPECT_DETAILED,
                    "Ürünü Detaylı İncele",
                    "#1D4ED8",
                    ACCENT_BLUE_HOVER,
                ),
            ]
        for col, (iv, text, fg, hover) in enumerate(row1_specs):
            btn = ctk.CTkButton(
                row1,
                text=text,
                font=make_font(12, "bold"),
                fg_color=fg,
                hover_color=hover,
                text_color=TEXT_PRIMARY,
                corner_radius=8,
                height=36,
                command=lambda target=iv: self._on_action_clicked(target),
            )
            btn.grid(row=0, column=col, sticky="ew", padx=4)
            self._action_buttons[iv] = btn

        # Alt düğme sırası: Kabul Et, Çekil ve Sonraki Turu Oynat
        row2 = ctk.CTkFrame(bar, fg_color="transparent")
        row2.grid(row=2, column=0, sticky="ew", padx=14, pady=(2, 10))
        self._row2 = row2
        for col in range(3):
            row2.grid_columnconfigure(col, weight=1)

        if is_seller:
            row2_specs: list[tuple[Optional[PlayerIntervention], str, str, str]] = [
                (
                    PlayerIntervention.SELLER_ACCEPT_OFFER,
                    "Alıcı Teklifini Kabul Et",
                    ACCENT_EMERALD_HOVER,
                    ACCENT_EMERALD,
                ),
                (
                    PlayerIntervention.SELLER_WALK_AWAY,
                    "Satıştan Vazgeç",
                    ACCENT_RED_HOVER,
                    ACCENT_RED,
                ),
                (
                    None,
                    "Sonraki Turu Oynat",
                    ACCENT_BLUE_HOVER,
                    ACCENT_BLUE,
                ),
            ]
        else:
            row2_specs = [
                (
                    PlayerIntervention.ACCEPT_CURRENT,
                    "Mevcut Teklifi Kabul Et",
                    ACCENT_EMERALD_HOVER,
                    ACCENT_EMERALD,
                ),
                (
                    PlayerIntervention.WALK_AWAY,
                    "Pazarlıktan Çekil",
                    ACCENT_RED_HOVER,
                    ACCENT_RED,
                ),
                (
                    None,
                    "Sonraki Turu Oynat",
                    ACCENT_BLUE_HOVER,
                    ACCENT_BLUE,
                ),
            ]
        for col, (iv, text, fg, hover) in enumerate(row2_specs):
            btn = ctk.CTkButton(
                row2,
                text=text,
                font=make_font(12, "bold"),
                fg_color=fg,
                hover_color=hover,
                text_color=TEXT_PRIMARY,
                corner_radius=8,
                height=38,
                command=lambda target=iv: self._on_action_clicked(target),
            )
            btn.grid(row=0, column=col, sticky="ew", padx=4)
            self._action_buttons[iv] = btn

        # Konuşma sonu karar paneli
        self._decision_frame = ctk.CTkFrame(
            bar,
            fg_color=BG_CARD_ALT,
            border_color=ACCENT_AMBER,
            border_width=1,
            corner_radius=8,
        )
        self._decision_frame.grid(row=3, column=0, sticky="ew", padx=14, pady=(4, 10))
        self._decision_frame.grid_columnconfigure(0, weight=1)

        self._decision_prompt_lbl = ctk.CTkLabel(
            self._decision_frame,
            text="",
            font=make_font(13, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        )
        self._decision_prompt_lbl.grid(
            row=0, column=0, sticky="ew", padx=12, pady=(10, 6)
        )

        dec_btns = ctk.CTkFrame(self._decision_frame, fg_color="transparent")
        dec_btns.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        dec_btns.grid_columnconfigure(0, weight=1)
        dec_btns.grid_columnconfigure(1, weight=1)

        self._buy_btn = ctk.CTkButton(
            dec_btns,
            text="Ürünü Sat" if is_seller else "Ürünü Satın Al",
            font=make_font(13, "bold"),
            fg_color=ACCENT_EMERALD_HOVER,
            hover_color=ACCENT_EMERALD,
            text_color=TEXT_PRIMARY,
            corner_radius=8,
            height=40,
            command=lambda: self._on_purchase_decision(True),
        )
        self._buy_btn.grid(row=0, column=0, sticky="ew", padx=4)

        self._decline_btn = ctk.CTkButton(
            dec_btns,
            text="Satıştan Vazgeç" if is_seller else "Ürünü Alma (Vazgeç)",
            font=make_font(13, "bold"),
            fg_color=ACCENT_RED_HOVER,
            hover_color=ACCENT_RED,
            text_color=TEXT_PRIMARY,
            corner_radius=8,
            height=40,
            command=lambda: self._on_purchase_decision(False),
        )
        self._decline_btn.grid(row=0, column=1, sticky="ew", padx=4)
        self._decision_frame.grid_remove()

    # ------------------------------------------------------------------
    # Durum Yenileme & Grafik / Sohbet Senkronizasyonu
    # ------------------------------------------------------------------
    def _refresh_all(self) -> None:
        if self._destroyed:
            return
        state = self.engine.state
        product = state.product
        is_seller = state.player_role == PlayerRole.SELLER

        self._header_sub_lbl.configure(
            text=(
                f"Rolünüz: {state.player_role.display_name}  •  "
                f"{product.name if product else 'Ürün'}  •  "
                f"Alıcı Stratejisi: {state.selected_strategy.display_name}"
            )
        )
        self._round_pill.configure(
            text=f" Tur {state.negotiation_round} / {state.max_rounds} "
        )
        self._meta_pill.configure(
            text=(
                f" Zorluk: {state.difficulty.display_name}  •  "
                f"Satıcı: {state.seller_personality.display_name} "
            )
        )

        # Ürün & İnceleme Kartı
        target_price = product.buyer_target_price if product is not None else None
        self._open_price_lbl.configure(text=f"Açılış: {format_tl(state.initial_price)}")
        if is_seller and product is not None:
            self._target_price_lbl.configure(text=f"Taban: {format_tl(product.seller_min_price)}")
        else:
            self._target_price_lbl.configure(text=f"Hedef: {format_tl(target_price)}")

        insp_badge_color = {
            InspectionType.NONE: BG_CARD_ALT,
            InspectionType.QUICK: ACCENT_AMBER_HOVER,
            InspectionType.DETAILED: ACCENT_EMERALD_HOVER,
        }[state.inspection_status]
        self._inspection_badge.configure(
            text=f" {state.inspection_status.display_name} ",
            fg_color=insp_badge_color,
        )
        self._inspection_summary_lbl.configure(
            text=state.inspection_report or "Henüz inceleme raporu oluşturulmadı."
        )

        if state.detected_defects:
            defect_lines = [
                f"• {d.name} ({d.severity.display_name}, ~%{int(round(d.fair_discount_ratio * 100))} indirim)"
                for d in state.detected_defects
            ]
            has_high = any(d.severity == DefectSeverity.HIGH for d in state.detected_defects)
            self._defect_status_lbl.configure(
                text="Tespit Edilen Kusurlar:\n" + "\n".join(defect_lines),
                text_color=ACCENT_RED if has_high else ACCENT_AMBER,
            )
        elif state.inspection_status == InspectionType.DETAILED:
            self._defect_status_lbl.configure(
                text="Kusur Durumu: Detaylı testte kusur saptanmadı.",
                text_color=ACCENT_EMERALD,
            )
        elif is_seller and product is not None and product.actual_defect is not None:
            self._defect_status_lbl.configure(
                text=(
                    f"Satıcı Bilgisi: {product.actual_defect.name} "
                    f"({product.actual_defect.severity.display_name}) — Alıcı henüz tespit etmedi."
                ),
                text_color=ACCENT_AMBER,
            )
        elif state.inspection_status == InspectionType.QUICK:
            self._defect_status_lbl.configure(
                text="Kusur Durumu: Hızlı kontrolde kesin kusur doğrulanmadı.",
                text_color=TEXT_SECONDARY,
            )
        else:
            self._defect_status_lbl.configure(
                text="Kusur Durumu: İnceleme yapılmadı (gizli kusur riski var).",
                text_color=ACCENT_AMBER,
            )

        # Ajan Kartları
        buyer_dec = state.last_buyer_decision
        self._buyer_card.update_status(
            badge_text=state.selected_strategy.display_name,
            action_text=buyer_dec.action.display_name if buyer_dec else "Hazır",
            offer_text=format_tl(state.buyer_offer) if state.buyer_offer is not None else "Teklif Yok",
            reason_text=(
                buyer_dec.reason
                if buyer_dec
                else "İlk tur hamlesini ve oyuncu müdahalesini bekliyor."
            ),
        )

        seller_dec = state.last_seller_decision
        self._seller_card.update_status(
            badge_text=state.seller_personality.display_name,
            action_text=seller_dec.action.display_name if seller_dec else "Açılış Fiyatı",
            offer_text=format_tl(state.seller_offer),
            reason_text=(
                seller_dec.reason
                if seller_dec
                else f"Açılış liste fiyatı {format_tl(state.seller_offer)} olarak belirlendi."
            ),
        )

        # 3 Canlı Metrik Kartı
        budget_ratio = (
            state.buyer_budget / state.initial_budget if state.initial_budget > 0 else 0.0
        )
        budget_color = (
            ACCENT_BLUE
            if budget_ratio >= 0.45
            else (ACCENT_AMBER if budget_ratio >= 0.15 else ACCENT_RED)
        )
        budget_sub = (
            f"Başlangıç: {format_tl(state.initial_budget)} (%{budget_ratio * 100:.0f} kalan)"
        )
        if state.purchased and state.final_price is not None:
            budget_sub = (
                f"Ödenen: {format_tl(state.final_price)}  •  "
                f"Başlangıç: {format_tl(state.initial_budget)}"
            )
        self._budget_gauge.update_metric(
            value_text=format_tl(state.buyer_budget),
            ratio=budget_ratio,
            subtitle=budget_sub,
            accent_color=budget_color,
        )

        patience_ratio = state.buyer_patience / 100.0
        patience_color = (
            ACCENT_EMERALD
            if state.buyer_patience >= 60
            else (ACCENT_AMBER if state.buyer_patience >= 30 else ACCENT_RED)
        )
        patience_sub = (
            "Sabır Yüksek — Pazarlık rahat ilerliyor"
            if state.buyer_patience >= 60
            else (
                "Dikkat — Sabır orta seviyeye geriledi"
                if state.buyer_patience >= 30
                else "Kritik — Sabır tükenmek üzere!"
            )
        )
        self._patience_gauge.update_metric(
            value_text=f"{state.buyer_patience} / 100",
            ratio=patience_ratio,
            subtitle=patience_sub,
            accent_color=patience_color,
        )

        trust_ratio = state.seller_trust / 100.0
        trust_color = (
            ACCENT_EMERALD
            if state.seller_trust >= 60
            else (ACCENT_AMBER if state.seller_trust >= 35 else ACCENT_RED)
        )
        trust_sub = (
            "Güven Güçlü — Satıcı esnekliğe açık"
            if state.seller_trust >= 60
            else (
                "Nötr Güven — Dengeli iletişim gerekli"
                if state.seller_trust >= 35
                else "Düşük Güven — Satıcı direnç gösteriyor!"
            )
        )
        self._trust_gauge.update_metric(
            value_text=f"{state.seller_trust} / 100",
            ratio=trust_ratio,
            subtitle=trust_sub,
            accent_color=trust_color,
        )

        # Sohbeti yalnızca yeni gelen mesajlarla güncelle (titremesiz)
        self._sync_chat_log()

        # Fiyat Seyri Grafiğini Güncelle
        buyer_txt = format_tl(state.buyer_offer) if state.buyer_offer is not None else "-"
        seller_txt = format_tl(state.seller_offer)
        self._spread_lbl.configure(text=f"Alıcı: {buyer_txt}   |   Satıcı: {seller_txt}")
        self.price_graph.update_graph(
            price_history=state.price_history,
            initial_price=state.initial_price,
            final_price=state.final_price,
            target_price=target_price,
        )

        self._refresh_button_states()

    def _sync_chat_log(self) -> None:
        chat_log = self.engine.state.chat_log
        if self._rendered_chat_count >= len(chat_log):
            return
        new_messages = chat_log[self._rendered_chat_count :]
        for idx, msg in enumerate(new_messages, start=self._rendered_chat_count):
            bubble = ChatBubble(
                self._chat_scroll,
                sender=msg.sender,
                sender_title=msg.sender_title,
                round_number=msg.round_number,
                text=msg.text,
                reason=msg.reason,
                price=msg.price,
                badge=msg.badge,
            )
            bubble.grid(row=idx, column=0, sticky="ew", padx=8, pady=5)
        self._rendered_chat_count = len(chat_log)
        scroll_to_bottom(self._chat_scroll)

    def _refresh_button_states(self) -> None:
        state = self.engine.state
        is_seller = state.player_role == PlayerRole.SELLER
        awaiting = state.awaiting_purchase_decision and not state.game_over
        locked = self._busy or self._destroyed or state.game_over or awaiting
        for iv, btn in self._action_buttons.items():
            if locked:
                btn.configure(state="disabled")
            elif (
                iv in (PlayerIntervention.INSPECT_DETAILED, PlayerIntervention.SELLER_DISCLOSE_DEFECT)
                and state.inspection_status == InspectionType.DETAILED
            ):
                btn.configure(state="disabled")
            elif (
                iv == PlayerIntervention.SELLER_ACCEPT_OFFER
                and (
                    state.buyer_offer is None
                    or (state.product is not None and state.buyer_offer < state.product.seller_min_price)
                )
            ):
                btn.configure(state="disabled")
            else:
                btn.configure(state="normal")

        if awaiting:
            self._row1.grid_remove()
            self._row2.grid_remove()
            self._decision_frame.grid(row=3, column=0, sticky="ew", padx=14, pady=(4, 10))
            price_text = format_tl(state.pending_purchase_price)
            dec_state = "disabled" if (self._busy or self._destroyed) else "normal"
            if is_seller:
                self._decision_prompt_lbl.configure(
                    text=(
                        f"Konuşma tamamlandı! Alıcının son teklifi: {price_text} — "
                        "Ürünü satmak istiyor musunuz?"
                    )
                )
                self._buy_btn.configure(
                    text=f"Ürünü Sat ({price_text})",
                    state=dec_state,
                )
                self._decline_btn.configure(
                    text="Satıştan Vazgeç",
                    state=dec_state,
                )
            else:
                self._decision_prompt_lbl.configure(
                    text=(
                        f"Konuşma tamamlandı! Masadaki son fiyat: {price_text} — "
                        "Ürünü satın almak istiyor musunuz?"
                    )
                )
                self._buy_btn.configure(
                    text=f"Ürünü Satın Al ({price_text})",
                    state=dec_state,
                )
                self._decline_btn.configure(
                    text="Ürünü Alma (Vazgeç)",
                    state=dec_state,
                )
        else:
            self._decision_frame.grid_remove()
            self._row1.grid(row=1, column=0, sticky="ew", padx=14, pady=(2, 4))
            self._row2.grid(row=2, column=0, sticky="ew", padx=14, pady=(2, 10))

        if state.game_over:
            self._chat_status_lbl.configure(text="Oyun Tamamlandı", text_color=ACCENT_AMBER)
        elif awaiting:
            self._chat_status_lbl.configure(text="Karar Bekleniyor", text_color=ACCENT_AMBER)
        elif self._busy:
            self._chat_status_lbl.configure(text="Ajanlar Düşünüyor...", text_color=ACCENT_BLUE)
        else:
            self._chat_status_lbl.configure(text="Hazır", text_color=ACCENT_EMERALD)

    # ------------------------------------------------------------------
    # Bloklamayan Tur Akışı ve Yaşam Döngüsü Güvenliği
    # ------------------------------------------------------------------
    def _schedule_after(
        self, delay_ms: int, callback: Callable[[], None]
    ) -> Optional[str]:
        if self._destroyed:
            return None

        holder: list[Optional[str]] = [None]

        def _guarded() -> None:
            job = holder[0]
            if job is not None and job in self._after_ids:
                self._after_ids.remove(job)
            if self._destroyed:
                return
            try:
                if not self.winfo_exists():
                    return
            except Exception:
                return
            callback()

        job_id = self.after(delay_ms, _guarded)
        holder[0] = job_id
        self._after_ids.append(job_id)
        return job_id

    def _on_action_clicked(self, intervention: Optional[PlayerIntervention]) -> None:
        if (
            self._busy
            or self._destroyed
            or self.engine.state.game_over
            or self.engine.state.awaiting_purchase_decision
        ):
            return
        self._busy = True
        self._refresh_button_states()
        self._action_hint_lbl.configure(text="Ajanlar mevcut turu değerlendiriyor...")
        self._schedule_after(80, lambda iv=intervention: self._execute_round(iv))

    def _execute_round(self, intervention: Optional[PlayerIntervention]) -> None:
        if self._destroyed:
            return
        if not self.engine.state.game_over:
            self.engine.step_round(intervention=intervention)
        self._refresh_all()

        if self.engine.state.game_over:
            self._busy = True
            self._refresh_button_states()
            self._action_hint_lbl.configure(
                text="Pazarlık tamamlandı; analiz ve sonuç ekranı hazırlanıyor..."
            )
            self._schedule_after(350, self._finish_to_results)
        elif self.engine.state.awaiting_purchase_decision:
            self._busy = False
            self._refresh_button_states()
            if self.engine.state.player_role == PlayerRole.SELLER:
                self._action_hint_lbl.configure(
                    text="Konuşma sonunda ürünü satıp satmama kararınızı verin."
                )
            else:
                self._action_hint_lbl.configure(
                    text="Konuşma sonunda ürünü alıp almama kararınızı verin."
                )
        else:
            self._busy = False
            self._refresh_button_states()
            self._action_hint_lbl.configure(
                text="Sıradaki tur için bir müdahale seçin veya doğrudan ilerleyin."
            )

    def _on_purchase_decision(self, buy: bool) -> None:
        if (
            self._busy
            or self._destroyed
            or not self.engine.state.awaiting_purchase_decision
        ):
            return
        self._busy = True
        self.engine.resolve_purchase_decision(buy=buy)
        self._refresh_all()
        self._action_hint_lbl.configure(
            text="Kararınız kaydedildi; analiz ve sonuç ekranı hazırlanıyor..."
        )
        self._schedule_after(350, self._finish_to_results)

    def _finish_to_results(self) -> None:
        if self._destroyed:
            return
        self._on_game_finished(self.engine.state)

    def _handle_back_to_menu(self) -> None:
        self.cleanup()
        self._on_back_to_menu()

    def cleanup(self) -> None:
        """Bekleyen tüm zamanlanmış after görevlerini ve referansları güvenli biçimde iptal eder."""
        self._destroyed = True
        for job_id in list(self._after_ids):
            try:
                self.after_cancel(job_id)
            except Exception:
                pass
        self._after_ids.clear()
        self._images.clear()

    def destroy(self) -> None:
        self.cleanup()
        super().destroy()
