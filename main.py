"""AI Pazarlık Arenası — Ana giriş noktası (GUI ve CLI simülasyon modu)."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Optional

from game_engine import GameEngine
from models import (
    BuyerStrategy,
    Difficulty,
    GameAnalysis,
    GameState,
    InspectionType,
    PlayerIntervention,
    PlayerRole,
    SellerPersonality,
    TurnRecord,
)
from product_data import get_product_catalog

logger = logging.getLogger(__name__)


def _format_tl(amount: Optional[int]) -> str:
    if amount is None:
        return "-"
    return f"{amount:,} TL".replace(",", ".")


def _print_turn(turn: TurnRecord, state: GameState) -> None:
    print(f"\n--- TUR {turn.round_number}/{state.max_rounds} ---")
    if turn.player_intervention is not None:
        print(f"  [Oyuncu Müdahalesi] {turn.player_intervention.display_name}")

    buyer = turn.buyer_decision
    buyer_price = _format_tl(buyer.price) if buyer.price is not None else "-"
    print(
        f"  [Alıcı Ajan | {buyer.action.display_name} | Strateji: {buyer.strategy}] "
        f"Teklif: {buyer_price}"
    )
    print(f"    Mesaj  : {buyer.message}")
    print(f"    Gerekçe: {buyer.reason}")

    if turn.seller_decision is not None:
        seller = turn.seller_decision
        seller_price = _format_tl(seller.price) if seller.price is not None else "-"
        print(
            f"  [Satıcı Ajan | {seller.action.display_name} | Kişilik: {seller.strategy}] "
            f"Fiyat: {seller_price}"
        )
        print(f"    Mesaj  : {seller.message}")
        print(f"    Gerekçe: {seller.reason}")

    print(
        f"  [Durum] Alıcı Teklifi: {_format_tl(turn.buyer_offer)} | "
        f"Satıcı Teklifi: {_format_tl(turn.seller_offer)} | "
        f"Sabır: {turn.buyer_patience_after}/100 | "
        f"Güven: {turn.seller_trust_after}/100 | "
        f"Güncel Bütçe: {_format_tl(state.buyer_budget)}"
    )


def _print_analysis(analysis: GameAnalysis) -> None:
    print("\n" + "=" * 68)
    print(f"OYUN SONU: {analysis.ending_title} ({analysis.ending_type.display_name})")
    print(analysis.ending_description)
    print("-" * 68)
    print(f"Başlangıç Fiyatı  : {_format_tl(analysis.initial_price)}")
    print(f"Son Fiyat         : {_format_tl(analysis.final_price)}")
    print(
        f"Toplam Tasarruf   : {_format_tl(analysis.total_savings)} "
        f"(%{analysis.savings_percentage:.2f})"
    )
    print(f"Başlangıç Bütçesi : {_format_tl(analysis.initial_budget)}")
    print(f"Kalan Bütçe       : {_format_tl(analysis.remaining_budget)}")
    print(f"Son Sabır / Güven : {analysis.final_patience}/100 | {analysis.final_trust}/100")
    print(f"İnceleme Sonucu   : {analysis.inspection_summary}")
    print(f"Tur Sayısı        : {analysis.rounds_played}/{analysis.max_rounds}")
    print(f"Performans Puanı  : {analysis.performance_score}/100")
    print(f"Kazanılan Unvan   : {analysis.earned_title}")
    if analysis.achievements:
        badges = ", ".join(f"{ach.icon} {ach.title}" for ach in analysis.achievements)
        print(f"Başarımlar        : {badges}")
    print("-" * 68)
    print(f"En İyi Karar      : {analysis.best_decision}")
    print(f"En Büyük Hata     : {analysis.biggest_mistake}")
    print(f"Strateji Önerisi  : {analysis.strategy_recommendation}")
    print("=" * 68)


def run_cli(
    *,
    product_id: str,
    difficulty: Difficulty,
    inspection_type: InspectionType,
    buyer_strategy: BuyerStrategy,
    seller_personality: Optional[SellerPersonality],
    seed: Optional[int],
    auto: bool,
    player_role: PlayerRole = PlayerRole.BUYER,
) -> int:
    """Konsol tabanlı pazarlık simülasyonunu (otomatik veya etkileşimli) çalıştırır."""
    engine = GameEngine(
        product_id=product_id,
        difficulty=difficulty,
        inspection_type=inspection_type,
        seller_personality=seller_personality,
        buyer_strategy=buyer_strategy,
        seed=seed,
        require_purchase_confirmation=not auto,
        player_role=player_role,
    )
    state = engine.state
    assert state.product is not None

    print("=" * 68)
    print("AI PAZARLIK ARENASI — KONSOL SİMÜLASYONU")
    print("=" * 68)
    print(f"Rol        : {state.player_role.display_name}")
    print(f"Ürün       : {state.product.name} ({state.product.category.display_name})")
    print(f"Kondisyon  : {state.product_condition}")
    print(f"Açılış     : {_format_tl(state.initial_price)} | Bütçe: {_format_tl(state.initial_budget)}")
    if state.player_role == PlayerRole.SELLER:
        print(f"Taban Fiyat: {_format_tl(state.product.seller_min_price)}")
    else:
        print(f"Hedef Fiyat: {_format_tl(state.product.buyer_target_price)}")
    print(
        f"Zorluk     : {state.difficulty.display_name} | "
        f"Alıcı: {state.selected_strategy.display_name} | "
        f"Satıcı: {state.seller_personality.display_name}"
    )
    print(f"İnceleme   : {state.inspection_status.display_name} -> {state.inspection_report}")
    if state.detected_defects:
        for defect in state.detected_defects:
            print(f"  * Tespit Edilen Kusur: {defect.name} ({defect.severity.display_name})")

    if auto:
        while not state.game_over:
            turn = engine.step_round()
            if turn is None:
                break
            _print_turn(turn, state)
    else:
        if state.player_role == PlayerRole.SELLER:
            menu_items = [
                ("0", "Müdahale olmadan sonraki turu oynat", None),
                ("1", PlayerIntervention.SELLER_HOLD_FIRM.display_name, PlayerIntervention.SELLER_HOLD_FIRM),
                ("2", PlayerIntervention.SELLER_OFFER_CONCESSION.display_name, PlayerIntervention.SELLER_OFFER_CONCESSION),
                ("3", PlayerIntervention.SELLER_JUSTIFY_VALUE.display_name, PlayerIntervention.SELLER_JUSTIFY_VALUE),
                ("4", PlayerIntervention.SELLER_DISCLOSE_DEFECT.display_name, PlayerIntervention.SELLER_DISCLOSE_DEFECT),
                ("5", PlayerIntervention.SELLER_ACCEPT_OFFER.display_name, PlayerIntervention.SELLER_ACCEPT_OFFER),
                ("6", PlayerIntervention.SELLER_WALK_AWAY.display_name, PlayerIntervention.SELLER_WALK_AWAY),
            ]
        else:
            menu_items = [
                ("0", "Müdahale olmadan sonraki turu oynat", None),
                ("1", PlayerIntervention.MORE_AGGRESSIVE.display_name, PlayerIntervention.MORE_AGGRESSIVE),
                ("2", PlayerIntervention.BE_PATIENT.display_name, PlayerIntervention.BE_PATIENT),
                ("3", PlayerIntervention.PERSUADE_SELLER.display_name, PlayerIntervention.PERSUADE_SELLER),
                ("4", PlayerIntervention.INSPECT_DETAILED.display_name, PlayerIntervention.INSPECT_DETAILED),
                ("5", PlayerIntervention.ACCEPT_CURRENT.display_name, PlayerIntervention.ACCEPT_CURRENT),
                ("6", PlayerIntervention.WALK_AWAY.display_name, PlayerIntervention.WALK_AWAY),
            ]
        while not state.game_over:
            print("\nMüdahale Seçenekleri:")
            for key, label, _ in menu_items:
                print(f"  [{key}] {label}")
            try:
                choice = input("Seçiminiz (varsayılan 0): ").strip() or "0"
            except EOFError:
                choice = "0"

            selected_intervention: Optional[PlayerIntervention] = None
            valid_choice = False
            for key, _, iv in menu_items:
                if choice == key:
                    selected_intervention = iv
                    valid_choice = True
                    break
            if not valid_choice:
                print("Geçersiz seçim; müdahalesiz tur oynatılıyor.")

            turn = engine.step_round(intervention=selected_intervention)
            if turn is None:
                break
            _print_turn(turn, state)
            if state.awaiting_purchase_decision:
                price_lbl = _format_tl(state.pending_purchase_price)
                if state.player_role == PlayerRole.SELLER:
                    print(
                        f"\nKonuşma tamamlandı! Alıcının son teklifi: {price_lbl}\n"
                        f"  [1] Ürünü Sat ({price_lbl})\n"
                        "  [2] Satıştan Vazgeç"
                    )
                else:
                    print(
                        f"\nKonuşma tamamlandı! Masadaki son fiyat: {price_lbl}\n"
                        f"  [1] Ürünü Satın Al ({price_lbl})\n"
                        "  [2] Ürünü Alma (Vazgeç)"
                    )
                try:
                    final_choice = input("Son kararınız (1/2, varsayılan 1): ").strip() or "1"
                except EOFError:
                    final_choice = "2"
                engine.resolve_purchase_decision(buy=(final_choice == "1"))
                break

    analysis = engine.finalize_analysis()
    if analysis is not None:
        _print_analysis(analysis)
    return 0


def create_gui_app(seed: Optional[int] = None):
    """CustomTkinter tabanlı NegotiationArenaApp kök pencere örneğini oluşturur."""
    from ui.components import BG_APP, ctk
    from ui.game_screen import GameScreenFrame
    from ui.main_menu import MainMenuFrame
    from ui.result_screen import ResultScreenFrame

    class NegotiationArenaApp(ctk.CTk):
        """AI Pazarlık Arenası ana masaüstü pencere yöneticisi."""

        def __init__(self, initial_seed: Optional[int] = None) -> None:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("blue")
            super().__init__(fg_color=BG_APP)

            self._base_seed = initial_seed
            self._play_count = 0
            self._current_screen: Optional[object] = None
            self.engine: Optional[GameEngine] = None
            self._last_config: Optional[
                tuple[
                    str,
                    Difficulty,
                    InspectionType,
                    BuyerStrategy,
                    PlayerRole,
                    Optional[SellerPersonality],
                ]
            ] = None
            self._is_shut_down = False

            self.title("AI Pazarlık Arenası — Multi-Agent Negotiation Simulation")
            self.geometry("1360x840")
            self.minsize(1160, 720)
            self.protocol("WM_DELETE_WINDOW", self.shutdown)

            self.show_main_menu()

        def _clear_current_screen(self) -> None:
            screen = self._current_screen
            self._current_screen = None
            if screen is None:
                return
            cleanup_fn = getattr(screen, "cleanup", None)
            if callable(cleanup_fn):
                try:
                    cleanup_fn()
                except Exception:
                    logger.exception("Ekran temizleme (cleanup) sırasında hata oluştu.")
            try:
                screen.destroy()  # type: ignore[attr-defined]
            except Exception:
                logger.exception("Ekran yok edilirken (destroy) hata oluştu.")

        def _mount_screen(self, screen: object) -> None:
            self._clear_current_screen()
            self._current_screen = screen
            screen.pack(fill="both", expand=True)  # type: ignore[attr-defined]

        def show_main_menu(self) -> None:
            self.engine = None
            menu = MainMenuFrame(self, on_start_game=self.start_new_game)
            self._mount_screen(menu)

        def start_new_game(
            self,
            product_id: str,
            difficulty: Difficulty,
            inspection_type: InspectionType,
            buyer_strategy: BuyerStrategy,
            seed: Optional[int] = None,
            player_role: PlayerRole = PlayerRole.BUYER,
            seller_personality: Optional[SellerPersonality] = None,
        ) -> None:
            self._last_config = (
                product_id,
                difficulty,
                inspection_type,
                buyer_strategy,
                player_role,
                seller_personality,
            )
            if seed is not None:
                resolved_seed: Optional[int] = seed
            elif self._base_seed is not None:
                resolved_seed = self._base_seed + self._play_count
            else:
                resolved_seed = None
            self._play_count += 1

            self.engine = GameEngine(
                product_id=product_id,
                difficulty=difficulty,
                inspection_type=inspection_type,
                seller_personality=seller_personality,
                buyer_strategy=buyer_strategy,
                seed=resolved_seed,
                require_purchase_confirmation=True,
                player_role=player_role,
            )
            game_screen = GameScreenFrame(
                self,
                engine=self.engine,
                on_game_finished=self.show_result_screen,
                on_back_to_menu=self.show_main_menu,
            )
            self._mount_screen(game_screen)

        def show_result_screen(self, state: GameState) -> None:
            if state.analysis is None and self.engine is not None:
                self.engine.finalize_analysis()
            result_screen = ResultScreenFrame(
                self,
                state=state,
                on_play_again=self.play_again,
                on_main_menu=self.show_main_menu,
            )
            self._mount_screen(result_screen)

        def play_again(self) -> None:
            if self._last_config is None:
                self.show_main_menu()
                return
            (
                product_id,
                difficulty,
                inspection_type,
                buyer_strategy,
                player_role,
                seller_personality,
            ) = self._last_config
            self.start_new_game(
                product_id=product_id,
                difficulty=difficulty,
                inspection_type=inspection_type,
                buyer_strategy=buyer_strategy,
                player_role=player_role,
                seller_personality=seller_personality,
            )

        def shutdown(self) -> None:
            if self._is_shut_down:
                return
            self._is_shut_down = True
            self._clear_current_screen()
            try:
                self.quit()
            except Exception:
                logger.exception("Uygulama döngüsü sonlandırılırken (quit) hata oluştu.")
            try:
                self.destroy()
            except Exception:
                logger.exception("Ana pencere kapatılırken (destroy) hata oluştu.")

    return NegotiationArenaApp(initial_seed=seed)


def run_gui(seed: Optional[int] = None) -> int:
    """CustomTkinter masaüstü arayüzünü başlatır."""
    app = create_gui_app(seed=seed)
    app.mainloop()
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    catalog_ids = [p.id for p in get_product_catalog()]
    parser = argparse.ArgumentParser(
        description="AI Pazarlık Arenası — Multi-Agent Negotiation Simulation"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Konsol tabanlı pazarlık simülasyonunu başlatır.",
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="CLI modunda insan müdahalesi olmadan otomatik simülasyon çalıştırır.",
    )
    parser.add_argument(
        "--role",
        choices=[r.value for r in PlayerRole],
        default=PlayerRole.BUYER.value,
        help="İnsan oyuncunun rolü (buyer/seller).",
    )
    parser.add_argument(
        "--product",
        choices=catalog_ids,
        default="smartphone_pro14",
        help="Pazarlık yapılacak ürün kimliği.",
    )
    parser.add_argument(
        "--difficulty",
        choices=[d.value for d in Difficulty],
        default=Difficulty.MEDIUM.value,
        help="Oyun zorluk seviyesi.",
    )
    parser.add_argument(
        "--inspection",
        choices=[i.value for i in InspectionType],
        default=InspectionType.NONE.value,
        help="Başlangıç ürün inceleme seçeneği.",
    )
    parser.add_argument(
        "--strategy",
        choices=[s.value for s in BuyerStrategy if s != BuyerStrategy.WALK_AWAY],
        default=BuyerStrategy.BALANCED.value,
        help="Başlangıç alıcı stratejisi.",
    )
    parser.add_argument(
        "--personality",
        choices=[p.value for p in SellerPersonality],
        default=None,
        help="Satıcı kişiliği (belirtilmezse seed ile seçilir).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Tekrarlanabilir simülasyon için rastgelelik tohumu.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.cli:
        return run_cli(
            product_id=args.product,
            difficulty=Difficulty(args.difficulty),
            inspection_type=InspectionType(args.inspection),
            buyer_strategy=BuyerStrategy(args.strategy),
            seller_personality=(
                SellerPersonality(args.personality) if args.personality else None
            ),
            seed=args.seed,
            auto=args.auto,
            player_role=PlayerRole(args.role),
        )
    return run_gui(seed=args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
