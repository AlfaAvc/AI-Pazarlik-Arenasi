"""Ana menü ekranı: ürün seçimi, zorluk, ön inceleme ve başlangıç stratejisi yapılandırması."""

from __future__ import annotations

from typing import Any, Callable, Optional

from models import (
    BuyerStrategy,
    Difficulty,
    InspectionType,
    PlayerRole,
    Product,
    SellerPersonality,
)
from product_data import get_product_catalog
from ui.components import (
    ACCENT_AMBER,
    ACCENT_AMBER_HOVER,
    ACCENT_BLUE,
    ACCENT_BLUE_HOVER,
    ACCENT_EMERALD,
    ACCENT_EMERALD_HOVER,
    ACCENT_PURPLE,
    ACCENT_PURPLE_HOVER,
    BG_APP,
    BG_CARD,
    BG_CARD_ALT,
    BG_SURFACE,
    BORDER_ACCENT,
    BORDER_SUBTLE,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    ProductCard,
    ctk,
    format_tl,
    load_image,
    make_font,
)

_ROLE_DESCRIPTIONS: dict[PlayerRole, str] = {
    PlayerRole.BUYER: (
        "Alıcı Rolü: Ürünü inceleyin, Alıcı Ajan'a stratejik talimatlar verin ve "
        "en uygun fiyata satın almaya çalışın."
    ),
    PlayerRole.SELLER: (
        "Satıcı Rolü: Satış fiyatınızı yönetin, rakip Alıcı Ajan'a karşı indirim veya "
        "direnç hamleleri seçip taban fiyat üstünde en kârlı satışı gerçekleştirin."
    ),
}

_PERSONALITY_DESCRIPTIONS: dict[Optional[SellerPersonality], str] = {
    None: (
        "Rastgele Kişilik: Oturum başında dört satıcı kişiliğinden biri tohum (seed) "
        "ile otomatik seçilir."
    ),
    SellerPersonality.STUBBORN: (
        "İnatçı: Alt sınırını sert biçimde korur; düşük tekliflere ve agresif baskıya direnç gösterir."
    ),
    SellerPersonality.HELPFUL: (
        "Yardımsever: Saygılı iletişim ve tespit edilen kusurlara yapıcı indirimlerle karşılık verir."
    ),
    SellerPersonality.CUNNING: (
        "Kurnaz: Alıcı bütçesini analiz eder; bütçe genişse fiyatı tutar, daraldığında anlaşmayı kapatır."
    ),
    SellerPersonality.PROFESSIONAL: (
        "Profesyonel: Piyasa dengesine ve teknik gerekçelere göre tutarlı indirim adımları uygular."
    ),
}

_DIFFICULTY_DESCRIPTIONS: dict[Difficulty, str] = {
    Difficulty.EASY: (
        "Kolay Mod: Satıcı indirim yapmaya daha yatkındır, alıcı sabrı yavaş azalır "
        "ve ikna hamleleri güveni güçlü biçimde destekler."
    ),
    Difficulty.MEDIUM: (
        "Orta Mod: Dengeli piyasa dinamikleri; satıcı gerçekçi karşı tekliflere yanıt verir, "
        "inceleme ve doğru zamanlama sonucu belirler."
    ),
    Difficulty.HARD: (
        "Zor Mod: Satıcı taban fiyatını sert korur, agresif teklifler güveni hızla düşürür "
        "ve sabır daha çabuk tükenir."
    ),
}

_INSPECTION_DESCRIPTIONS: dict[InspectionType, str] = {
    InspectionType.DETAILED: (
        "Detaylı İnceleme: Başlangıçta -5 sabır maliyetiyle üründeki olası gizli kusurları "
        "%100 kesinlikle ortaya çıkarır ve güçlü pazarlık kanıtı sağlar."
    ),
    InspectionType.QUICK: (
        "Hızlı İnceleme: Başlangıçta -2 sabır maliyetiyle yüzeysel kontrol yapar; büyük "
        "kusurlarda ipucu verebilir ancak küçük sorunlar gözden kaçabilir."
    ),
    InspectionType.NONE: (
        "İncelemesiz Başlangıç: Sabır kaybı olmadan hemen masaya oturur; ancak üründe gizli "
        "kusur varsa tespit edilmeden satın alma riski doğar."
    ),
}

_STRATEGY_DESCRIPTIONS: dict[BuyerStrategy, str] = {
    BuyerStrategy.BALANCED: (
        "Dengeli: Hedef fiyat ile satıcı güveni arasında sürdürülebilir bir denge kurar; "
        "turlar ilerledikçe kademeli esner."
    ),
    BuyerStrategy.AGGRESSIVE: (
        "Agresif: Açılıştan itibaren sert ve düşük teklifler sunar; yüksek indirim potansiyeli "
        "taşır ancak satıcı güvenini zorlayabilir."
    ),
    BuyerStrategy.PATIENT: (
        "Sabırlı: Küçük ve yapıcı adımlarla ilerler, alıcı sabrını ve satıcı güvenini koruyarak "
        "uzlaşma zemini arar."
    ),
    BuyerStrategy.PERSUASIVE: (
        "İkna Edici: Somut gerekçeler ve varsa kusur kanıtlarıyla satıcının güvenini artırıp "
        "ekstra indirim koparmaya odaklanır."
    ),
    BuyerStrategy.TIT_FOR_TAT: (
        "Kısasa Kısas (Tit-for-Tat): Açılışı yapıcı yapar; sonraki turlarda satıcının önceki "
        "hamlesini aynalar (indirimde yapıcı, dirençte sert karşılık verir)."
    ),
}


class MainMenuFrame(ctk.CTkFrame):
    """AI Pazarlık Arenası ana menü ve oyun yapılandırma ekranı."""

    def __init__(
        self,
        master: Any,
        on_start_game: Callable[..., None],
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", BG_APP)
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, **kwargs)

        self._on_start_game = on_start_game
        self._images: list[Any] = []
        self._catalog: list[Product] = get_product_catalog()
        self._product_by_id: dict[str, Product] = {p.id: p for p in self._catalog}
        self._product_cards: dict[str, ProductCard] = {}

        self._selected_product_id: str = (
            self._catalog[0].id if self._catalog else "smartphone_pro14"
        )
        self._selected_role: PlayerRole = PlayerRole.BUYER
        self._selected_personality: Optional[SellerPersonality] = None
        self._selected_difficulty: Difficulty = Difficulty.MEDIUM
        self._selected_inspection: InspectionType = InspectionType.DETAILED
        self._selected_strategy: BuyerStrategy = BuyerStrategy.BALANCED

        self._role_by_label: dict[str, PlayerRole] = {
            r.display_name: r for r in (PlayerRole.BUYER, PlayerRole.SELLER)
        }
        self._personality_by_label: dict[str, Optional[SellerPersonality]] = {
            "Rastgele": None,
            SellerPersonality.STUBBORN.display_name: SellerPersonality.STUBBORN,
            SellerPersonality.HELPFUL.display_name: SellerPersonality.HELPFUL,
            SellerPersonality.CUNNING.display_name: SellerPersonality.CUNNING,
            SellerPersonality.PROFESSIONAL.display_name: SellerPersonality.PROFESSIONAL,
        }
        self._difficulty_by_label: dict[str, Difficulty] = {
            d.display_name: d for d in (Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD)
        }
        self._inspection_by_label: dict[str, InspectionType] = {
            i.display_name: i
            for i in (
                InspectionType.DETAILED,
                InspectionType.QUICK,
                InspectionType.NONE,
            )
        }
        self._strategy_by_label: dict[str, BuyerStrategy] = {
            s.display_name: s
            for s in (
                BuyerStrategy.BALANCED,
                BuyerStrategy.AGGRESSIVE,
                BuyerStrategy.PATIENT,
                BuyerStrategy.PERSUASIVE,
                BuyerStrategy.TIT_FOR_TAT,
            )
        }

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_scrollable_body()
        self._build_footer()
        self._sync_selection_summary()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=0,
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        logo_img = load_image("logo.png", (62, 62))
        if logo_img is not None:
            self._images.append(logo_img)

        logo_lbl = ctk.CTkLabel(
            header,
            text="" if logo_img is not None else "AI",
            image=logo_img,
            font=make_font(20, "bold"),
            text_color=ACCENT_BLUE,
            fg_color="transparent",
        )
        logo_lbl.grid(row=0, column=0, rowspan=2, padx=(24, 14), pady=14, sticky="w")

        title_lbl = ctk.CTkLabel(
            header,
            text="AI PAZARLIK ARENASI",
            font=make_font(24, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        )
        title_lbl.grid(row=0, column=1, sticky="sw", pady=(14, 0))

        subtitle_lbl = ctk.CTkLabel(
            header,
            text="Multi-Agent Yapay Zekâ Pazarlık Simülasyonu",
            font=make_font(13),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        )
        subtitle_lbl.grid(row=1, column=1, sticky="nw", pady=(2, 14))

        mode_pill = ctk.CTkLabel(
            header,
            text=" ALICI vs SATICI ARENA ",
            font=make_font(11, "bold"),
            text_color=ACCENT_PURPLE,
            fg_color=BG_CARD_ALT,
            corner_radius=8,
        )
        mode_pill.grid(row=0, column=2, rowspan=2, padx=24, pady=14, sticky="e")

    def _build_scrollable_body(self) -> None:
        body = ctk.CTkScrollableFrame(
            self,
            fg_color=BG_APP,
            scrollbar_fg_color=BG_SURFACE,
            scrollbar_button_color=BORDER_ACCENT,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        body.grid(row=1, column=0, sticky="nsew", padx=16, pady=12)
        body.grid_columnconfigure(0, weight=1)

        # 1. Ürün Kataloğu Bölümü (2x2 Grid)
        prod_heading = ctk.CTkFrame(body, fg_color="transparent")
        prod_heading.grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 8))
        prod_heading.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            prod_heading,
            text="1. Pazarlık Yapılacak Ürünü Seçin",
            font=make_font(16, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            prod_heading,
            text="Her ürün farklı fiyat aralığı, teknik donanım ve olası gizli kusur profiline sahiptir.",
            font=make_font(12),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        cards_grid = ctk.CTkFrame(body, fg_color="transparent")
        cards_grid.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 14))
        cards_grid.grid_columnconfigure(0, weight=1)
        cards_grid.grid_columnconfigure(1, weight=1)

        for idx, product in enumerate(self._catalog):
            row = idx // 2
            col = idx % 2
            card = ProductCard(
                cards_grid,
                product=product,
                on_select=self._on_select_product,
                selected=(product.id == self._selected_product_id),
            )
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            self._product_cards[product.id] = card

        # 2. Simülasyon Ayarları Bölümü
        settings_card = ctk.CTkFrame(
            body,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=14,
        )
        settings_card.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 8))
        settings_card.grid_columnconfigure(0, weight=1)
        settings_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            settings_card,
            text="2. Rolünüz, Pazarlık Parametreleri ve Strateji",
            font=make_font(16, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 10))

        # Satır 1 Sol: Oyuncu Rolü (Alıcı / Satıcı)
        role_box = ctk.CTkFrame(
            settings_card,
            fg_color=BG_CARD,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
        )
        role_box.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=(0, 12))
        role_box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            role_box,
            text="Rolünüz (Alıcı / Satıcı)",
            font=make_font(13, "bold"),
            text_color=ACCENT_AMBER,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        self._role_seg = ctk.CTkSegmentedButton(
            role_box,
            values=list(self._role_by_label.keys()),
            command=self._on_role_changed,
            font=make_font(12, "bold"),
            fg_color=BG_SURFACE,
            selected_color=ACCENT_AMBER,
            selected_hover_color=ACCENT_AMBER_HOVER,
            unselected_color=BG_CARD_ALT,
            unselected_hover_color=BORDER_ACCENT,
            text_color=TEXT_PRIMARY,
            height=34,
        )
        self._role_seg.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._role_seg.set(self._selected_role.display_name)

        self._role_desc_lbl = ctk.CTkLabel(
            role_box,
            text=_ROLE_DESCRIPTIONS[self._selected_role],
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=460,
        )
        self._role_desc_lbl.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

        # Satır 1 Sağ: Zorluk Seçimi
        diff_box = ctk.CTkFrame(
            settings_card,
            fg_color=BG_CARD,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
        )
        diff_box.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=(0, 12))
        diff_box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            diff_box,
            text="Zorluk Seviyesi",
            font=make_font(13, "bold"),
            text_color=ACCENT_BLUE,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        self._difficulty_seg = ctk.CTkSegmentedButton(
            diff_box,
            values=list(self._difficulty_by_label.keys()),
            command=self._on_difficulty_changed,
            font=make_font(12, "bold"),
            fg_color=BG_SURFACE,
            selected_color=ACCENT_BLUE,
            selected_hover_color=ACCENT_BLUE_HOVER,
            unselected_color=BG_CARD_ALT,
            unselected_hover_color=BORDER_ACCENT,
            text_color=TEXT_PRIMARY,
            height=34,
        )
        self._difficulty_seg.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._difficulty_seg.set(self._selected_difficulty.display_name)

        self._difficulty_desc_lbl = ctk.CTkLabel(
            diff_box,
            text=_DIFFICULTY_DESCRIPTIONS[self._selected_difficulty],
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=460,
        )
        self._difficulty_desc_lbl.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

        # Satır 2 (Tam Genişlik): Alıcı Stratejisi (Kısasa Kısas dahil)
        strat_box = ctk.CTkFrame(
            settings_card,
            fg_color=BG_CARD,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
        )
        strat_box.grid(row=2, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 12))
        strat_box.grid_columnconfigure(0, weight=1)

        self._strategy_title_lbl = ctk.CTkLabel(
            strat_box,
            text="Başlangıç Alıcı Stratejisi",
            font=make_font(13, "bold"),
            text_color=ACCENT_PURPLE,
            fg_color="transparent",
            anchor="w",
        )
        self._strategy_title_lbl.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        self._strategy_seg = ctk.CTkSegmentedButton(
            strat_box,
            values=list(self._strategy_by_label.keys()),
            command=self._on_strategy_changed,
            font=make_font(12, "bold"),
            fg_color=BG_SURFACE,
            selected_color=ACCENT_PURPLE,
            selected_hover_color=ACCENT_PURPLE_HOVER,
            unselected_color=BG_CARD_ALT,
            unselected_hover_color=BORDER_ACCENT,
            text_color=TEXT_PRIMARY,
            height=34,
        )
        self._strategy_seg.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._strategy_seg.set(self._selected_strategy.display_name)

        self._strategy_desc_lbl = ctk.CTkLabel(
            strat_box,
            text=_STRATEGY_DESCRIPTIONS[self._selected_strategy],
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=920,
        )
        self._strategy_desc_lbl.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

        # Satır 3 (Tam Genişlik): Satıcı Kişiliği
        pers_box = ctk.CTkFrame(
            settings_card,
            fg_color=BG_CARD,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
        )
        pers_box.grid(row=3, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 12))
        pers_box.grid_columnconfigure(0, weight=1)

        self._personality_title_lbl = ctk.CTkLabel(
            pers_box,
            text="Satıcı Ajan Kişiliği",
            font=make_font(13, "bold"),
            text_color=ACCENT_BLUE,
            fg_color="transparent",
            anchor="w",
        )
        self._personality_title_lbl.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        self._personality_seg = ctk.CTkSegmentedButton(
            pers_box,
            values=list(self._personality_by_label.keys()),
            command=self._on_personality_changed,
            font=make_font(12, "bold"),
            fg_color=BG_SURFACE,
            selected_color=ACCENT_BLUE,
            selected_hover_color=ACCENT_BLUE_HOVER,
            unselected_color=BG_CARD_ALT,
            unselected_hover_color=BORDER_ACCENT,
            text_color=TEXT_PRIMARY,
            height=34,
        )
        self._personality_seg.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._personality_seg.set("Rastgele")

        self._personality_desc_lbl = ctk.CTkLabel(
            pers_box,
            text=_PERSONALITY_DESCRIPTIONS[self._selected_personality],
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=920,
        )
        self._personality_desc_lbl.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

        # Satır 4 (Tam Genişlik): Başlangıç Ürün İncelemesi
        insp_box = ctk.CTkFrame(
            settings_card,
            fg_color=BG_CARD,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=12,
        )
        insp_box.grid(row=4, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 16))
        insp_box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            insp_box,
            text="Başlangıç Ürün İncelemesi",
            font=make_font(13, "bold"),
            text_color=ACCENT_EMERALD,
            fg_color="transparent",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        self._inspection_seg = ctk.CTkSegmentedButton(
            insp_box,
            values=list(self._inspection_by_label.keys()),
            command=self._on_inspection_changed,
            font=make_font(12, "bold"),
            fg_color=BG_SURFACE,
            selected_color=ACCENT_EMERALD,
            selected_hover_color=ACCENT_EMERALD_HOVER,
            unselected_color=BG_CARD_ALT,
            unselected_hover_color=BORDER_ACCENT,
            text_color=TEXT_PRIMARY,
            height=34,
        )
        self._inspection_seg.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._inspection_seg.set(self._selected_inspection.display_name)

        self._inspection_desc_lbl = ctk.CTkLabel(
            insp_box,
            text=_INSPECTION_DESCRIPTIONS[self._selected_inspection],
            font=make_font(11),
            text_color=TEXT_MUTED,
            fg_color="transparent",
            anchor="w",
            justify="left",
            wraplength=920,
        )
        self._inspection_desc_lbl.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            border_width=1,
            corner_radius=0,
        )
        footer.grid(row=2, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        self._summary_label = ctk.CTkLabel(
            footer,
            text="",
            font=make_font(12),
            text_color=TEXT_SECONDARY,
            fg_color="transparent",
            anchor="w",
        )
        self._summary_label.grid(row=0, column=0, sticky="ew", padx=24, pady=14)

        self._start_btn = ctk.CTkButton(
            footer,
            text="Yeni Pazarlığı Başlat",
            font=make_font(15, "bold"),
            fg_color=ACCENT_BLUE,
            hover_color=ACCENT_BLUE_HOVER,
            text_color=TEXT_PRIMARY,
            corner_radius=10,
            height=44,
            width=240,
            command=self._handle_start_click,
        )
        self._start_btn.grid(row=0, column=1, sticky="e", padx=24, pady=12)

    def _on_select_product(self, product_id: str) -> None:
        if product_id not in self._product_cards or product_id == self._selected_product_id:
            return
        self._selected_product_id = product_id
        for pid, card in self._product_cards.items():
            card.set_selected(pid == product_id)
        self._sync_selection_summary()

    def _on_role_changed(self, label: str) -> None:
        selected = self._role_by_label.get(label)
        if selected is not None:
            self._selected_role = selected
            self._role_desc_lbl.configure(text=_ROLE_DESCRIPTIONS[selected])
            if selected == PlayerRole.SELLER:
                self._strategy_title_lbl.configure(text="Rakip Alıcı Ajan Stratejisi")
                self._personality_title_lbl.configure(text="Satıcı Kişiliğiniz (Sizin Profiliniz)")
            else:
                self._strategy_title_lbl.configure(text="Başlangıç Alıcı Stratejisi")
                self._personality_title_lbl.configure(text="Satıcı Ajan Kişiliği")
            self._sync_selection_summary()

    def _on_personality_changed(self, label: str) -> None:
        if label in self._personality_by_label:
            selected = self._personality_by_label[label]
            self._selected_personality = selected
            self._personality_desc_lbl.configure(text=_PERSONALITY_DESCRIPTIONS[selected])
            self._sync_selection_summary()

    def _on_difficulty_changed(self, label: str) -> None:
        selected = self._difficulty_by_label.get(label)
        if selected is not None:
            self._selected_difficulty = selected
            self._difficulty_desc_lbl.configure(text=_DIFFICULTY_DESCRIPTIONS[selected])
            self._sync_selection_summary()

    def _on_inspection_changed(self, label: str) -> None:
        selected = self._inspection_by_label.get(label)
        if selected is not None:
            self._selected_inspection = selected
            self._inspection_desc_lbl.configure(text=_INSPECTION_DESCRIPTIONS[selected])
            self._sync_selection_summary()

    def _on_strategy_changed(self, label: str) -> None:
        selected = self._strategy_by_label.get(label)
        if selected is not None:
            self._selected_strategy = selected
            self._strategy_desc_lbl.configure(text=_STRATEGY_DESCRIPTIONS[selected])
            self._sync_selection_summary()

    def _sync_selection_summary(self) -> None:
        product = self._product_by_id.get(self._selected_product_id)
        prod_name = product.name if product is not None else self._selected_product_id
        price_info = (
            f" ({format_tl(product.initial_price)})" if product is not None else ""
        )
        pers_label = (
            self._selected_personality.display_name
            if self._selected_personality is not None
            else "Rastgele"
        )
        self._summary_label.configure(
            text=(
                f"Rol: {self._selected_role.display_name}  •  "
                f"{prod_name}{price_info}  •  "
                f"Zorluk: {self._selected_difficulty.display_name}  •  "
                f"Alıcı: {self._selected_strategy.display_name}  •  "
                f"Satıcı: {pers_label}  •  "
                f"İnceleme: {self._selected_inspection.display_name}"
            )
        )

    def _handle_start_click(self) -> None:
        self._on_start_game(
            self._selected_product_id,
            self._selected_difficulty,
            self._selected_inspection,
            self._selected_strategy,
            player_role=self._selected_role,
            seller_personality=self._selected_personality,
        )

    def cleanup(self) -> None:
        """Kaynak referanslarını temizler."""
        self._images.clear()
