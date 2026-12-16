"""Ana oyun döngüsü, durum yönetimi ve ajan orkestrasyon motoru."""

from __future__ import annotations

import random
from typing import Any, Optional

from analysis_engine import AnalysisEngine
from buyer_agent import BuyerAgent
from endings import EndingManager
from models import (
    AgentAction,
    AgentDecision,
    BuyerObservation,
    BuyerStrategy,
    ChatMessage,
    DefectSeverity,
    Difficulty,
    EndingType,
    GameAnalysis,
    GameState,
    InspectionType,
    PlayerIntervention,
    PlayerRole,
    PricePoint,
    ScoringEventType,
    SellerObservation,
    SellerPersonality,
    TurnRecord,
)
from negotiation import NegotiationSystem
from product_data import _UNSET, create_product_instance
from scoring import ScoringSystem
from seller_agent import SellerAgent

_INTERVENTION_TEXTS: dict[PlayerIntervention, str] = {
    PlayerIntervention.MORE_AGGRESSIVE: (
        "Oyuncu müdahalesi: Daha agresif bir pazarlık çizgisine geç ve fiyatı aşağı çekmeye zorla."
    ),
    PlayerIntervention.BE_PATIENT: (
        "Oyuncu müdahalesi: Sakin ve sabırlı kal, satıcıyla yapıcı zemini koru."
    ),
    PlayerIntervention.PERSUADE_SELLER: (
        "Oyuncu müdahalesi: Somut gerekçelerle ve nazikçe satıcıyı ikna etmeye çalış."
    ),
    PlayerIntervention.INSPECT_DETAILED: (
        "Oyuncu müdahalesi: Teklif vermeden önce ürüne detaylı teknik inceleme uygula."
    ),
    PlayerIntervention.ACCEPT_CURRENT: (
        "Oyuncu müdahalesi: Bütçe sınırları dahilindeyse mevcut satıcı teklifini kabul et."
    ),
    PlayerIntervention.WALK_AWAY: (
        "Oyuncu müdahalesi: Pazarlığı sonlandırıp masadan çekil."
    ),
    PlayerIntervention.SELLER_HOLD_FIRM: (
        "Oyuncu (Satıcı) müdahalesi: Mevcut satış fiyatını koru ve taviz verme."
    ),
    PlayerIntervention.SELLER_OFFER_CONCESSION: (
        "Oyuncu (Satıcı) müdahalesi: Orta yolu bulmak için alıcıya makul bir indirim sun."
    ),
    PlayerIntervention.SELLER_JUSTIFY_VALUE: (
        "Oyuncu (Satıcı) müdahalesi: Ürünün donanımını, kondisyonunu ve piyasa değerini savun."
    ),
    PlayerIntervention.SELLER_DISCLOSE_DEFECT: (
        "Oyuncu (Satıcı) müdahalesi: Üründeki olası kusur durumunu şeffaf biçimde alıcıyla paylaş."
    ),
    PlayerIntervention.SELLER_ACCEPT_OFFER: (
        "Oyuncu (Satıcı) müdahalesi: Alıcının mevcut teklifini kabul edip satışı onayla."
    ),
    PlayerIntervention.SELLER_WALK_AWAY: (
        "Oyuncu (Satıcı) müdahalesi: Satıştan vazgeçip pazarlık masasından çekil."
    ),
}


class GameEngine:
    """AI Pazarlık Arenası çekirdek orkestrasyon ve durum makinesi."""

    def __init__(
        self,
        product_id: str = "smartphone_pro14",
        difficulty: Difficulty = Difficulty.MEDIUM,
        inspection_type: InspectionType = InspectionType.NONE,
        seller_personality: Optional[SellerPersonality] = None,
        buyer_strategy: BuyerStrategy = BuyerStrategy.BALANCED,
        seed: Optional[int] = None,
        forced_defect: Any = _UNSET,
        defect_probability: float = 0.65,
        require_purchase_confirmation: bool = False,
        player_role: PlayerRole = PlayerRole.BUYER,
    ) -> None:
        self._default_product_id = product_id
        self._default_difficulty = difficulty
        self._default_inspection_type = inspection_type
        self._default_seller_personality = seller_personality
        self._default_buyer_strategy = buyer_strategy
        self._default_seed = seed
        self._default_forced_defect = forced_defect
        self._default_defect_probability = defect_probability
        self._default_require_purchase_confirmation = require_purchase_confirmation
        self._default_player_role = player_role
        self._require_purchase_confirmation = require_purchase_confirmation

        self.scoring_system = ScoringSystem()
        self.ending_manager = EndingManager()
        self.negotiation_system = NegotiationSystem()
        self.analysis_engine = AnalysisEngine()

        self.buyer_agent: BuyerAgent
        self.seller_agent: SellerAgent
        self.state: GameState

        self.reset()

    def reset(
        self,
        product_id: Optional[str] = None,
        difficulty: Optional[Difficulty] = None,
        inspection_type: Optional[InspectionType] = None,
        seller_personality: Optional[SellerPersonality] = None,
        buyer_strategy: Optional[BuyerStrategy] = None,
        seed: Optional[int] = None,
        forced_defect: Any = _UNSET,
        defect_probability: Optional[float] = None,
        require_purchase_confirmation: Optional[bool] = None,
        player_role: Optional[PlayerRole] = None,
    ) -> GameState:
        """Oyunu tüm geçmiş verilerden arındırarak sıfırdan başlatır."""
        resolved_product_id = (
            product_id if product_id is not None else self._default_product_id
        )
        resolved_difficulty = (
            difficulty if difficulty is not None else self._default_difficulty
        )
        resolved_inspection = (
            inspection_type
            if inspection_type is not None
            else self._default_inspection_type
        )
        resolved_personality = (
            seller_personality
            if seller_personality is not None
            else self._default_seller_personality
        )
        resolved_strategy = (
            buyer_strategy
            if buyer_strategy is not None
            else self._default_buyer_strategy
        )
        resolved_seed = seed if seed is not None else self._default_seed
        resolved_forced_defect = (
            forced_defect
            if forced_defect is not _UNSET
            else self._default_forced_defect
        )
        resolved_defect_prob = (
            defect_probability
            if defect_probability is not None
            else self._default_defect_probability
        )
        self._require_purchase_confirmation = (
            require_purchase_confirmation
            if require_purchase_confirmation is not None
            else self._default_require_purchase_confirmation
        )
        resolved_role = (
            player_role if player_role is not None else self._default_player_role
        )

        if resolved_personality is None:
            resolved_personality = random.Random(resolved_seed).choice(
                list(SellerPersonality)
            )

        product = create_product_instance(
            product_id=resolved_product_id,
            seed=resolved_seed,
            defect_probability=resolved_defect_prob,
            forced_defect=resolved_forced_defect,
        )

        self.buyer_agent = BuyerAgent(seed=resolved_seed)
        self.seller_agent = SellerAgent(seed=resolved_seed)

        if resolved_role == PlayerRole.SELLER:
            welcome_text = (
                f"AI Pazarlık Arenası'na hoş geldin! Rolünüz: Satıcı ({resolved_personality.display_name}) | "
                f"Ürün: {product.name} ({product.condition}) — Açılış fiyatı: {product.initial_price:,} TL | "
                f"Taban Fiyatınız: {product.seller_min_price:,} TL | "
                f"Rakip Alıcı Stratejisi: {resolved_strategy.display_name} | Zorluk: {resolved_difficulty.display_name}."
            ).replace(",", ".")
        else:
            welcome_text = (
                f"AI Pazarlık Arenası'na hoş geldin! İncelenen ürün: {product.name} "
                f"({product.condition}) — Açılış fiyatı: {product.initial_price:,} TL. "
                f"Karşındaki satıcı profili: {resolved_personality.display_name} "
                f"| Zorluk: {resolved_difficulty.display_name}."
            ).replace(",", ".")

        self.state = GameState(
            buyer_budget=product.buyer_max_budget,
            buyer_patience=100,
            seller_trust=50,
            current_price=product.initial_price,
            buyer_offer=None,
            seller_offer=product.initial_price,
            negotiation_round=0,
            max_rounds=10,
            product_condition=product.condition,
            detected_defects=[],
            selected_strategy=resolved_strategy,
            inspection_status=InspectionType.NONE,
            purchased=False,
            game_over=False,
            ending_type=None,
            product=product,
            difficulty=resolved_difficulty,
            seller_personality=resolved_personality,
            initial_price=product.initial_price,
            initial_budget=product.buyer_max_budget,
            final_price=None,
            seed=resolved_seed,
            walked_away=False,
            seller_walked_away=False,
            buyer_offers_count=0,
            consecutive_rejections=0,
            inspection_report="",
            inspection_hints=[],
            pending_intervention=None,
            applied_interventions=[],
            price_history=[
                PricePoint(
                    round_number=0,
                    buyer_offer=None,
                    seller_offer=product.initial_price,
                    deal_price=None,
                )
            ],
            turn_history=[],
            chat_log=[
                ChatMessage(
                    round_number=0,
                    sender="system",
                    sender_title="Arena Hakemi",
                    text=welcome_text,
                    reason="Oturum başlatıldı",
                    price=product.initial_price,
                    badge="BAŞLANGIÇ",
                )
            ],
            applied_scoring_events=set(),
            last_buyer_decision=None,
            last_seller_decision=None,
            analysis=None,
            player_role=resolved_role,
            last_seller_action=None,
            last_seller_concession=0,
        )

        if resolved_inspection != InspectionType.NONE:
            self.perform_inspection(resolved_inspection)
        else:
            self.state.inspection_report = "İnceleme yapılmadan pazarlığa başlandı."

        return self.state

    def _inspection_summary_dict(self) -> dict[str, Any]:
        return {
            "status": self.state.inspection_status,
            "detected": list(self.state.detected_defects),
            "report": self.state.inspection_report,
            "hints": list(self.state.inspection_hints),
        }

    def perform_inspection(self, inspection_type: InspectionType) -> dict[str, Any]:
        """Ürüne hızlı veya detaylı inceleme uygular (idempotent)."""
        if self.state.game_over:
            return self._inspection_summary_dict()

        if inspection_type == InspectionType.NONE:
            if self.state.inspection_status == InspectionType.NONE:
                self.state.inspection_report = "İnceleme yapılmadan pazarlığa başlandı."
            return self._inspection_summary_dict()

        product = self.state.product
        actual_defect = product.actual_defect if product is not None else None

        if inspection_type == InspectionType.QUICK:
            if self.state.inspection_status in (
                InspectionType.QUICK,
                InspectionType.DETAILED,
            ):
                return self._inspection_summary_dict()

            self.state.inspection_status = InspectionType.QUICK
            self.scoring_system.apply_event(
                self.state,
                ScoringEventType.INSPECTION_QUICK,
                ("inspection", "quick"),
            )

            if actual_defect is not None:
                rng = random.Random((self.state.seed or 0) + 7919)
                detection_chance = {
                    DefectSeverity.HIGH: 0.80,
                    DefectSeverity.MEDIUM: 0.50,
                    DefectSeverity.LOW: 0.25,
                }[actual_defect.severity]

                if rng.random() < detection_chance:
                    if not any(
                        d.code == actual_defect.code
                        for d in self.state.detected_defects
                    ):
                        self.state.detected_defects.append(actual_defect)
                    if (
                        actual_defect.quick_hint
                        and actual_defect.quick_hint not in self.state.inspection_hints
                    ):
                        self.state.inspection_hints.append(actual_defect.quick_hint)
                    discount_pct = int(round(actual_defect.fair_discount_ratio * 100))
                    self.state.inspection_report = (
                        f"Hızlı incelemede bir kusur tespit edildi: {actual_defect.name} "
                        f"({actual_defect.severity.display_name} seviye, yaklaşık %{discount_pct} "
                        f"indirim gerektirir). İpucu: {actual_defect.quick_hint}"
                    )
                else:
                    if (
                        actual_defect.severity
                        in (DefectSeverity.MEDIUM, DefectSeverity.HIGH)
                        and actual_defect.quick_hint
                        and actual_defect.quick_hint not in self.state.inspection_hints
                    ):
                        self.state.inspection_hints.append(actual_defect.quick_hint)
                    self.state.inspection_report = (
                        "Hızlı inceleme tamamlandı. İlk bakışta kesin bir arıza "
                        "doğrulanamadı; ancak yüzeysel kontrolde gizli bir sorun "
                        "olasılığı tamamen elenemedi."
                    )
            else:
                self.state.inspection_report = (
                    "Hızlı inceleme tamamlandı. İlk gözlemde belirgin bir kusur izine rastlanmadı."
                )

            self.state.chat_log.append(
                ChatMessage(
                    round_number=self.state.negotiation_round,
                    sender="system",
                    sender_title="İnceleme Raporu",
                    text=self.state.inspection_report,
                    reason="Hızlı inceleme uygulandı",
                    price=None,
                    badge="HIZLI İNCELEME",
                )
            )
            return self._inspection_summary_dict()

        if inspection_type == InspectionType.DETAILED:
            if self.state.inspection_status == InspectionType.DETAILED:
                return self._inspection_summary_dict()

            self.state.inspection_status = InspectionType.DETAILED
            self.scoring_system.apply_event(
                self.state,
                ScoringEventType.INSPECTION_DETAILED,
                ("inspection", "detailed"),
            )

            if actual_defect is not None:
                if not any(
                    d.code == actual_defect.code
                    for d in self.state.detected_defects
                ):
                    self.state.detected_defects.append(actual_defect)
                if (
                    actual_defect.quick_hint
                    and actual_defect.quick_hint not in self.state.inspection_hints
                ):
                    self.state.inspection_hints.append(actual_defect.quick_hint)
                discount_pct = int(round(actual_defect.fair_discount_ratio * 100))
                self.state.inspection_report = (
                    f"Detaylı inceleme tamamlandı — Kusur doğrulandı: {actual_defect.name} "
                    f"[{actual_defect.severity.display_name}]. {actual_defect.description} "
                    f"(Önerilen adil indirim: %{discount_pct})"
                )
            else:
                self.state.inspection_report = (
                    "Detaylı teknik inceleme tamamlandı. Cihaz tüm donanım ve kozmetik "
                    "testlerden kusursuz geçti; gizli arıza tespit edilmedi."
                )

            self.state.chat_log.append(
                ChatMessage(
                    round_number=self.state.negotiation_round,
                    sender="system",
                    sender_title="İnceleme Raporu",
                    text=self.state.inspection_report,
                    reason="Detaylı inceleme uygulandı",
                    price=None,
                    badge="DETAYLI İNCELEME",
                )
            )
            return self._inspection_summary_dict()

        raise ValueError(f"Geçersiz inceleme tipi: {inspection_type!r}")

    def set_strategy(self, strategy: BuyerStrategy) -> None:
        """Aktif alıcı stratejisini günceller."""
        if not self.state.game_over:
            self.state.selected_strategy = strategy

    def queue_intervention(self, intervention: Optional[PlayerIntervention]) -> None:
        """Bir sonraki turda uygulanacak oyuncu müdahalesini sıraya alır."""
        if not self.state.game_over:
            self.state.pending_intervention = intervention

    def apply_player_intervention(
        self,
        intervention: PlayerIntervention,
        execute_round: bool = True,
    ) -> Optional[TurnRecord]:
        """Oyuncu müdahalesini uygular; execute_round=True ise turu hemen çalıştırır."""
        if self.state.game_over:
            return None

        if execute_round:
            return self.step_round(intervention=intervention)

        if intervention == PlayerIntervention.INSPECT_DETAILED:
            if intervention not in self.state.applied_interventions:
                self.state.applied_interventions.append(intervention)
            self.perform_inspection(InspectionType.DETAILED)
        else:
            self.state.pending_intervention = intervention
        return None

    def get_buyer_observation(
        self,
        intervention: Optional[PlayerIntervention] = None,
    ) -> BuyerObservation:
        """Mevcut oyun durumundan değişmez BuyerObservation nesnesi üretir."""
        product = self.state.product
        if product is None:
            raise RuntimeError("Ürün bilgisi yüklenmeden BuyerObservation oluşturulamaz.")

        concession_ratio = (
            self.state.last_seller_concession / self.state.initial_price
            if self.state.initial_price > 0
            else 0.0
        )
        return BuyerObservation(
            product_name=product.name,
            product_category=product.category,
            product_condition=self.state.product_condition,
            initial_price=self.state.initial_price,
            current_price=self.state.current_price,
            buyer_budget=self.state.buyer_budget,
            target_price=product.buyer_target_price,
            buyer_patience=self.state.buyer_patience,
            seller_trust=self.state.seller_trust,
            negotiation_round=self.state.negotiation_round,
            max_rounds=self.state.max_rounds,
            buyer_offer=self.state.buyer_offer,
            seller_offer=self.state.seller_offer,
            detected_defects=tuple(self.state.detected_defects),
            selected_strategy=self.state.selected_strategy,
            player_intervention=intervention,
            difficulty=self.state.difficulty,
            seller_personality=self.state.seller_personality,
            buyer_offers_count=self.state.buyer_offers_count,
            consecutive_rejections=self.state.consecutive_rejections,
            inspection_status=self.state.inspection_status,
            seed=self.state.seed,
            last_seller_action=self.state.last_seller_action,
            last_seller_concession=self.state.last_seller_concession,
            last_seller_concession_ratio=concession_ratio,
        )

    def _finalize_ending(self, ending: EndingType, round_number: int) -> None:
        self.state.ending_type = ending
        self.state.game_over = True
        self.state.analysis = self.finalize_analysis()

        meta = self.ending_manager.get_ending_metadata(ending)
        deal_suffix = (
            f" Kapanış fiyatı: {self.state.final_price:,} TL.".replace(",", ".")
            if self.state.purchased and self.state.final_price is not None
            else ""
        )
        self.state.chat_log.append(
            ChatMessage(
                round_number=round_number,
                sender="system",
                sender_title="Oyun Sonu",
                text=f"{meta['title']}: {meta['description']}{deal_suffix}",
                reason=meta["subtitle"],
                price=self.state.final_price,
                badge=meta["badge"],
            )
        )

    def step_round(
        self,
        intervention: Optional[PlayerIntervention] = None,
    ) -> Optional[TurnRecord]:
        """Tek bir pazarlık turunu yürütür ve TurnRecord döndürür."""
        if self.state.game_over or self.state.awaiting_purchase_decision:
            return None

        if intervention is None and self.state.pending_intervention is not None:
            intervention = self.state.pending_intervention
            self.state.pending_intervention = None

        if self.state.negotiation_round >= self.state.max_rounds:
            ending = self.ending_manager.evaluate(self.state) or EndingType.NO_AGREEMENT
            self._finalize_ending(ending, self.state.negotiation_round)
            return None

        product = self.state.product
        if product is None:
            raise RuntimeError("Ürün örneği olmadan pazarlık turu ilerletilemez.")

        next_round = self.state.negotiation_round + 1
        self.state.negotiation_round = next_round

        is_seller_role = self.state.player_role == PlayerRole.SELLER
        buyer_iv = None if is_seller_role else intervention
        seller_iv = intervention if is_seller_role else None

        round_events: list[ScoringEventType] = []

        def _record_score(event_type: ScoringEventType, key: tuple[Any, ...]) -> None:
            if self.scoring_system.apply_event(self.state, event_type, key):
                round_events.append(event_type)

        if intervention is not None:
            self.state.applied_interventions.append(intervention)
            if buyer_iv == PlayerIntervention.INSPECT_DETAILED:
                self.perform_inspection(InspectionType.DETAILED)
            elif buyer_iv == PlayerIntervention.MORE_AGGRESSIVE:
                self.state.selected_strategy = BuyerStrategy.AGGRESSIVE
            elif buyer_iv == PlayerIntervention.BE_PATIENT:
                self.state.selected_strategy = BuyerStrategy.PATIENT
            elif buyer_iv == PlayerIntervention.PERSUADE_SELLER:
                self.state.selected_strategy = BuyerStrategy.PERSUASIVE
            elif seller_iv == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
                actual_defect = product.actual_defect
                if actual_defect is not None:
                    if not any(
                        d.code == actual_defect.code
                        for d in self.state.detected_defects
                    ):
                        self.state.detected_defects.append(actual_defect)
                    if (
                        actual_defect.quick_hint
                        and actual_defect.quick_hint not in self.state.inspection_hints
                    ):
                        self.state.inspection_hints.append(actual_defect.quick_hint)
                    discount_pct = int(round(actual_defect.fair_discount_ratio * 100))
                    self.state.inspection_report = (
                        f"Satıcı şeffaf biçimde kusuru paylaştı: {actual_defect.name} "
                        f"[{actual_defect.severity.display_name}]. {actual_defect.description} "
                        f"(Önerilen adil indirim: %{discount_pct})"
                    )
                else:
                    self.state.inspection_report = (
                        "Satıcı ürünün kusursuz olduğunu şeffaf biçimde doğruladı."
                    )
                self.state.inspection_status = InspectionType.DETAILED
                self.state.chat_log.append(
                    ChatMessage(
                        round_number=next_round,
                        sender="system",
                        sender_title="Satıcı Beyanı",
                        text=self.state.inspection_report,
                        reason="Satıcı ürün durumunu şeffaf biçimde paylaştı",
                        price=None,
                        badge="ŞEFFAF PAYLAŞIM",
                    )
                )
                _record_score(
                    ScoringEventType.RESPECTFUL_PERSUASION,
                    ("seller_disclose", "transparent"),
                )

            intervention_price: Optional[int] = None
            if intervention == PlayerIntervention.ACCEPT_CURRENT:
                intervention_price = self.state.seller_offer
            elif intervention == PlayerIntervention.SELLER_ACCEPT_OFFER:
                intervention_price = self.state.buyer_offer

            self.state.chat_log.append(
                ChatMessage(
                    round_number=next_round,
                    sender="player",
                    sender_title="Oyuncu",
                    text=_INTERVENTION_TEXTS.get(
                        intervention, intervention.display_name
                    ),
                    reason=intervention.display_name,
                    price=intervention_price,
                    badge="MÜDAHALE",
                )
            )

        buyer_obs = self.get_buyer_observation(intervention=buyer_iv)
        raw_buyer = self.buyer_agent.decide(buyer_obs)
        buyer_decision, _ = self.negotiation_system.validate_buyer_decision(
            raw_buyer, self.state
        )

        # Her tur geçişi yalnızca sabrı azaltır (güven artışı asla otomatik değildir)
        _record_score(
            ScoringEventType.ROUND_ELAPSED,
            (next_round, ScoringEventType.ROUND_ELAPSED, "round"),
        )

        if (
            buyer_decision.action
            in (AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER, AgentAction.PERSUADE)
            and buyer_decision.price is not None
        ):
            self.state.buyer_offers_count += 1
            self.state.buyer_offer = buyer_decision.price
            offer_evt = self.scoring_system.classify_buyer_offer(
                buyer_decision.price, self.state
            )
            if offer_evt is not None:
                _record_score(offer_evt, (next_round, offer_evt, "buyer_offer"))

        if buyer_decision.action == AgentAction.PERSUADE:
            _record_score(
                ScoringEventType.RESPECTFUL_PERSUASION,
                (next_round, ScoringEventType.RESPECTFUL_PERSUASION, "buyer_persuade"),
            )

        if (
            buyer_decision.strategy == BuyerStrategy.AGGRESSIVE.value
            or buyer_iv == PlayerIntervention.MORE_AGGRESSIVE
        ):
            _record_score(
                ScoringEventType.AGGRESSIVE_PRESSURE,
                (next_round, ScoringEventType.AGGRESSIVE_PRESSURE, "buyer_aggressive"),
            )

        if (
            buyer_decision.strategy == BuyerStrategy.PATIENT.value
            or buyer_iv == PlayerIntervention.BE_PATIENT
        ):
            _record_score(
                ScoringEventType.PATIENT_APPROACH,
                (next_round, ScoringEventType.PATIENT_APPROACH, "buyer_patient"),
            )

        if (
            self.state.detected_defects
            and buyer_decision.action
            in (AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER, AgentAction.PERSUADE)
        ):
            for defect in self.state.detected_defects:
                _record_score(
                    ScoringEventType.DEFECT_EVIDENCE,
                    ("defect_evidence", defect.code),
                )

        if buyer_decision.action == AgentAction.WALK_AWAY:
            self.state.walked_away = True

        self.state.chat_log.append(
            ChatMessage(
                round_number=next_round,
                sender="buyer",
                sender_title="Alıcı Ajan",
                text=buyer_decision.message or buyer_decision.reason,
                reason=buyer_decision.reason,
                price=buyer_decision.price,
                badge=buyer_decision.action.display_name,
            )
        )
        self.state.last_buyer_decision = buyer_decision

        persuasion_active = (
            buyer_decision.action == AgentAction.PERSUADE
            or buyer_iv == PlayerIntervention.PERSUADE_SELLER
        )
        if seller_iv == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            _record_score(
                ScoringEventType.RESPECTFUL_PERSUASION,
                (next_round, ScoringEventType.RESPECTFUL_PERSUASION, "seller_justify"),
            )

        buyer_offer_for_seller = (
            buyer_decision.price
            if (
                buyer_decision.action
                in (
                    AgentAction.MAKE_OFFER,
                    AgentAction.COUNTER_OFFER,
                    AgentAction.PERSUADE,
                    AgentAction.ACCEPT,
                )
                and buyer_decision.price is not None
            )
            else self.state.buyer_offer
        )

        try:
            seller_obs_strategy: Optional[BuyerStrategy] = BuyerStrategy(
                buyer_decision.strategy
            )
        except ValueError:
            seller_obs_strategy = self.state.selected_strategy

        prev_seller_ask = self.state.seller_offer
        seller_obs = SellerObservation(
            product_name=product.name,
            product_category=product.category,
            product_condition=self.state.product_condition,
            initial_price=self.state.initial_price,
            seller_min_price=product.seller_min_price,
            current_seller_offer=self.state.seller_offer,
            buyer_offer=buyer_offer_for_seller,
            buyer_action=buyer_decision.action,
            buyer_strategy=seller_obs_strategy,
            buyer_budget=self.state.buyer_budget,
            seller_trust=self.state.seller_trust,
            negotiation_round=next_round,
            max_rounds=self.state.max_rounds,
            detected_defects=tuple(self.state.detected_defects),
            personality=self.state.seller_personality,
            difficulty=self.state.difficulty,
            consecutive_rejections=self.state.consecutive_rejections,
            persuasion_active=persuasion_active,
            seed=self.state.seed,
            seller_intervention=seller_iv,
        )

        raw_seller = self.seller_agent.decide(seller_obs)
        seller_decision, _ = self.negotiation_system.validate_seller_decision(
            raw_seller, self.state, buyer_decision
        )
        self.state.last_seller_decision = seller_decision
        self.state.last_seller_action = seller_decision.action
        if (
            seller_decision.action == AgentAction.COUNTER_OFFER
            and seller_decision.price is not None
        ):
            self.state.last_seller_concession = max(
                0, prev_seller_ask - seller_decision.price
            )
        else:
            self.state.last_seller_concession = 0

        explicit_player_accept = (
            buyer_iv == PlayerIntervention.ACCEPT_CURRENT
            or seller_iv == PlayerIntervention.SELLER_ACCEPT_OFFER
        )

        if (
            seller_decision.action == AgentAction.ACCEPT
            and seller_decision.price is not None
            and not self.state.walked_away
        ):
            deal_price = (
                min(seller_decision.price, self.state.seller_offer)
                if self.state.seller_offer > 0
                else seller_decision.price
            )
            if product.seller_min_price <= deal_price <= self.state.buyer_budget:
                if (
                    self._require_purchase_confirmation
                    and not explicit_player_accept
                ):
                    self.state.awaiting_purchase_decision = True
                    self.state.pending_purchase_price = deal_price
                    self.state.current_price = deal_price
                    self.state.seller_offer = deal_price
                    self.state.consecutive_rejections = 0
                else:
                    self.state.purchased = True
                    self.state.final_price = deal_price
                    self.state.current_price = deal_price
                    self.state.seller_offer = deal_price
                    self.state.buyer_budget = max(0, self.state.buyer_budget - deal_price)
                    self.state.consecutive_rejections = 0
            else:
                self.state.consecutive_rejections += 1

        elif (
            seller_decision.action == AgentAction.COUNTER_OFFER
            and seller_decision.price is not None
        ):
            old_ask = self.state.seller_offer
            new_ask = seller_decision.price
            self.state.seller_offer = new_ask
            self.state.current_price = new_ask

            if old_ask - new_ask >= max(200, int(self.state.initial_price * 0.02)):
                _record_score(
                    ScoringEventType.SELLER_FAIR_CONCESSION,
                    (next_round, ScoringEventType.SELLER_FAIR_CONCESSION, "seller"),
                )
                self.state.consecutive_rejections = 0
            elif new_ask >= old_ask and not self.state.walked_away:
                self.state.consecutive_rejections += 1
                _record_score(
                    ScoringEventType.SELLER_STUBBORN_REFUSAL,
                    (next_round, ScoringEventType.SELLER_STUBBORN_REFUSAL, "seller"),
                )
            elif new_ask < old_ask:
                self.state.consecutive_rejections = 0

            if not self.state.walked_away:
                conv = self.negotiation_system.check_convergence(
                    self.state.buyer_offer,
                    self.state.seller_offer,
                    product.seller_min_price,
                    self.state.buyer_budget,
                )
                if conv is not None:
                    if (
                        self._require_purchase_confirmation
                        and not explicit_player_accept
                    ):
                        self.state.awaiting_purchase_decision = True
                        self.state.pending_purchase_price = conv
                        self.state.current_price = conv
                        self.state.seller_offer = conv
                    else:
                        self.state.purchased = True
                        self.state.final_price = conv
                        self.state.current_price = conv
                        self.state.seller_offer = conv
                        self.state.buyer_budget = max(0, self.state.buyer_budget - conv)

        elif seller_decision.action == AgentAction.REJECT:
            self.state.consecutive_rejections += 1
            if not self.state.walked_away:
                _record_score(
                    ScoringEventType.SELLER_STUBBORN_REFUSAL,
                    (next_round, ScoringEventType.SELLER_STUBBORN_REFUSAL, "seller"),
                )

        elif seller_decision.action == AgentAction.WALK_AWAY:
            self.state.seller_walked_away = True

        self.state.chat_log.append(
            ChatMessage(
                round_number=next_round,
                sender="seller",
                sender_title=f"Satıcı ({self.state.seller_personality.display_name})",
                text=seller_decision.message or seller_decision.reason,
                reason=seller_decision.reason,
                price=seller_decision.price,
                badge=seller_decision.action.display_name,
            )
        )

        self.state.price_history.append(
            PricePoint(
                round_number=next_round,
                buyer_offer=self.state.buyer_offer,
                seller_offer=self.state.seller_offer,
                deal_price=self.state.final_price,
            )
        )

        if (
            self._require_purchase_confirmation
            and not self.state.purchased
            and not self.state.awaiting_purchase_decision
            and next_round >= self.state.max_rounds
            and self.state.buyer_patience > 0
            and not self.state.walked_away
            and not self.state.seller_walked_away
        ):
            if is_seller_role:
                if (
                    self.state.buyer_offer is not None
                    and product.seller_min_price
                    <= self.state.buyer_offer
                    <= self.state.buyer_budget
                ):
                    self.state.awaiting_purchase_decision = True
                    self.state.pending_purchase_price = self.state.buyer_offer
            elif (
                product.seller_min_price
                <= self.state.seller_offer
                <= self.state.buyer_budget
            ):
                self.state.awaiting_purchase_decision = True
                self.state.pending_purchase_price = self.state.seller_offer

        if (
            self.state.awaiting_purchase_decision
            and self.state.pending_purchase_price is not None
        ):
            prompt_price_text = f"{self.state.pending_purchase_price:,} TL".replace(",", ".")
            if is_seller_role:
                prompt_text = (
                    f"Konuşma tamamlandı; masadaki son alıcı teklifi {prompt_price_text}. "
                    "Ürünü bu fiyattan satmak istiyor musunuz? (Ürünü Sat / Satıştan Vazgeç)"
                )
                prompt_reason = "Oyuncunun (Satıcı) son satış onayı bekleniyor"
            else:
                prompt_text = (
                    f"Konuşma tamamlandı; masadaki son fiyat {prompt_price_text}. "
                    "Ürünü bu fiyattan satın almak istiyor musunuz? (Ürünü Al / Ürünü Alma)"
                )
                prompt_reason = "Oyuncunun son satın alma onayı bekleniyor"

            self.state.chat_log.append(
                ChatMessage(
                    round_number=next_round,
                    sender="system",
                    sender_title="Son Karar",
                    text=prompt_text,
                    reason=prompt_reason,
                    price=self.state.pending_purchase_price,
                    badge="KARAR BEKLENİYOR",
                )
            )
        else:
            ending = self.ending_manager.evaluate(self.state)
            if ending is not None:
                self._finalize_ending(ending, next_round)

        turn_record = TurnRecord(
            round_number=next_round,
            player_intervention=intervention,
            buyer_decision=buyer_decision,
            seller_decision=seller_decision,
            buyer_offer=self.state.buyer_offer,
            seller_offer=self.state.seller_offer,
            buyer_patience_after=self.state.buyer_patience,
            seller_trust_after=self.state.seller_trust,
            scoring_events=round_events,
        )
        self.state.turn_history.append(turn_record)
        return turn_record

    def resolve_purchase_decision(self, buy: bool) -> GameState:
        """Konuşma sonundaki son satın alma/satış kararını işler."""
        if self.state.game_over or not self.state.awaiting_purchase_decision:
            return self.state

        price = self.state.pending_purchase_price
        self.state.awaiting_purchase_decision = False
        self.state.pending_purchase_price = None
        product = self.state.product
        is_seller_role = self.state.player_role == PlayerRole.SELLER

        if (
            buy
            and price is not None
            and product is not None
            and product.seller_min_price <= price <= self.state.buyer_budget
        ):
            self.state.purchased = True
            self.state.final_price = price
            self.state.current_price = price
            self.state.seller_offer = price
            self.state.buyer_budget = max(0, self.state.buyer_budget - price)
            if self.state.price_history:
                last_pt = self.state.price_history[-1]
                self.state.price_history[-1] = PricePoint(
                    round_number=last_pt.round_number,
                    buyer_offer=last_pt.buyer_offer,
                    seller_offer=price,
                    deal_price=price,
                )
            price_text = f"{price:,} TL".replace(",", ".")
            if is_seller_role:
                msg_text = f"Son karar: {price_text} üzerinden ürünü satmaya karar verdim."
                msg_reason = "Oyuncu konuşma sonunda ürünü satmayı onayladı"
                msg_badge = "SATIŞI ONAYLA"
            else:
                msg_text = f"Son karar: {price_text} üzerinden ürünü satın almaya karar verdim."
                msg_reason = "Oyuncu konuşma sonunda ürünü satın almayı onayladı"
                msg_badge = "SATIN AL"
            self.state.chat_log.append(
                ChatMessage(
                    round_number=self.state.negotiation_round,
                    sender="player",
                    sender_title="Oyuncu",
                    text=msg_text,
                    reason=msg_reason,
                    price=price,
                    badge=msg_badge,
                )
            )
        else:
            self.state.purchased = False
            if is_seller_role:
                self.state.seller_walked_away = True
                msg_text = "Son karar: Konuşma sonunda satışı gerçekleştirmemeye karar verdim."
                msg_reason = "Oyuncu konuşma sonunda satıştan vazgeçti"
                msg_badge = "SATIŞTAN VAZGEÇ"
            else:
                self.state.walked_away = True
                msg_text = "Son karar: Konuşma sonunda ürünü almamaya karar verdim."
                msg_reason = "Oyuncu konuşma sonunda satın almadan vazgeçti"
                msg_badge = "VAZGEÇ"
            self.state.chat_log.append(
                ChatMessage(
                    round_number=self.state.negotiation_round,
                    sender="player",
                    sender_title="Oyuncu",
                    text=msg_text,
                    reason=msg_reason,
                    price=None,
                    badge=msg_badge,
                )
            )

        ending = self.ending_manager.evaluate(self.state) or EndingType.NO_AGREEMENT
        self._finalize_ending(ending, self.state.negotiation_round)
        return self.state

    def run_auto_simulation(self, max_steps: Optional[int] = None) -> GameState:
        """Oyun sonlanana veya max_steps dolana kadar otomatik turları çalıştırır."""
        steps = 0
        while not self.state.game_over:
            if max_steps is not None and steps >= max_steps:
                break
            turn = self.step_round()
            steps += 1
            if turn is None:
                break
        return self.state

    def finalize_analysis(self) -> Optional[GameAnalysis]:
        """Oyun tamamlandıysa performans analizini üretir veya önbellekten döndürür."""
        if not self.state.game_over and self.state.ending_type is None:
            return None
        if self.state.analysis is None:
            self.state.analysis = self.analysis_engine.analyze(self.state)
        return self.state.analysis
