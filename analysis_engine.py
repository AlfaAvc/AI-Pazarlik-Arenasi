"""Oyun sonu performans analizi, skorlama ve kural tabanlı Türkçe geri bildirim motoru."""

from __future__ import annotations

from typing import Optional

from achievements import determine_title, evaluate_achievements
from models import (
    AgentAction,
    Defect,
    EndingType,
    GameAnalysis,
    GameState,
    InspectionType,
    PlayerIntervention,
    ScoringEventType,
    SellerPersonality,
    TurnRecord,
)


def _format_tl(amount: Optional[int]) -> str:
    """TL tutarını Türkçe binlik ayraçlı okunabilir metne çevirir."""
    if amount is None:
        return "-"
    return f"{amount:,} TL".replace(",", ".")


class AnalysisEngine:
    """Tamamlanmış pazarlık oturumunu inceleyerek GameAnalysis üretir."""

    def analyze(self, state: GameState) -> GameAnalysis:
        initial_price = state.initial_price
        final_price = state.final_price

        total_savings = (
            max(0, state.initial_price - final_price)
            if state.purchased and final_price is not None
            else 0
        )
        savings_percentage = (
            round((total_savings / state.initial_price) * 100.0, 2)
            if state.purchased and state.initial_price > 0 and final_price is not None
            else 0.0
        )

        initial_budget = state.initial_budget
        remaining_budget = state.buyer_budget
        final_patience = state.buyer_patience
        final_trust = state.seller_trust
        inspection_status = state.inspection_status
        rounds_played = state.negotiation_round
        max_rounds = state.max_rounds

        ending_type = state.ending_type if state.ending_type is not None else EndingType.NO_AGREEMENT
        defect_revealed: Optional[Defect] = state.product.actual_defect if state.product else None
        defect_was_detected = bool(
            defect_revealed is not None
            and any(d.code == defect_revealed.code for d in state.detected_defects)
        )

        inspection_summary = self._build_inspection_summary(
            state=state,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )
        ending_title, ending_description = self._build_ending_texts(
            state=state,
            ending_type=ending_type,
            total_savings=total_savings,
            savings_percentage=savings_percentage,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )
        performance_score = self._compute_performance_score(
            state=state,
            ending_type=ending_type,
            savings_percentage=savings_percentage,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )
        earned_title = determine_title(state, savings_percentage)
        achievements = evaluate_achievements(state, savings_percentage)

        best_decision = self._build_best_decision(
            state=state,
            ending_type=ending_type,
            total_savings=total_savings,
            savings_percentage=savings_percentage,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )
        biggest_mistake = self._build_biggest_mistake(
            state=state,
            ending_type=ending_type,
            savings_percentage=savings_percentage,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )
        strategy_recommendation = self._build_strategy_recommendation(
            state=state,
            ending_type=ending_type,
            savings_percentage=savings_percentage,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )

        return GameAnalysis(
            initial_price=initial_price,
            final_price=final_price,
            total_savings=total_savings,
            savings_percentage=savings_percentage,
            initial_budget=initial_budget,
            remaining_budget=remaining_budget,
            final_patience=final_patience,
            final_trust=final_trust,
            inspection_status=inspection_status,
            inspection_summary=inspection_summary,
            rounds_played=rounds_played,
            max_rounds=max_rounds,
            ending_type=ending_type,
            ending_title=ending_title,
            ending_description=ending_description,
            performance_score=performance_score,
            earned_title=earned_title,
            achievements=achievements,
            best_decision=best_decision,
            biggest_mistake=biggest_mistake,
            strategy_recommendation=strategy_recommendation,
            defect_revealed=defect_revealed,
            defect_was_detected=defect_was_detected,
        )

    @staticmethod
    def _build_inspection_summary(
        state: GameState,
        defect_revealed: Optional[Defect],
        defect_was_detected: bool,
    ) -> str:
        if state.inspection_status == InspectionType.NONE:
            if defect_revealed is not None:
                return (
                    f"Ürün incelemesi yapılmadı; oyun sonunda ortaya çıkan gizli kusur "
                    f"({defect_revealed.name}) pazarlık sırasında fark edilemedi."
                )
            return "Ürün incelemesi yapılmadı; ancak üründe gizli bir kusur bulunmuyordu."

        if state.inspection_status == InspectionType.QUICK:
            if defect_was_detected and defect_revealed is not None:
                return (
                    f"Hızlı inceleme yapıldı ve kusur belirtisi üzerinden "
                    f"'{defect_revealed.name}' sorunu yakalandı."
                )
            if state.detected_defects:
                names = ", ".join(d.name for d in state.detected_defects)
                return f"Hızlı inceleme ile şu kusur bulgularına ulaşıldı: {names}."
            if defect_revealed is not None:
                return (
                    f"Hızlı inceleme yapıldı fakat '{defect_revealed.name}' kusuru "
                    "yüzeysel kontrolde tam olarak doğrulanamadı."
                )
            return "Hızlı inceleme yapıldı; belirgin bir kusur izine rastlanmadı."

        # InspectionType.DETAILED
        if defect_was_detected and defect_revealed is not None:
            return (
                f"Detaylı inceleme sayesinde '{defect_revealed.name}' kusuru "
                f"({defect_revealed.severity.display_name} seviye) kanıtlarıyla tespit edildi."
            )
        if state.detected_defects:
            names = ", ".join(d.name for d in state.detected_defects)
            return f"Detaylı inceleme tamamlandı; şu kusur(lar) kayıt altına alındı: {names}."
        if defect_revealed is not None:
            return (
                f"Detaylı inceleme yapıldı ancak '{defect_revealed.name}' kusuru "
                "rapora yansımadı."
            )
        return "Detaylı inceleme tamamlandı ve ürünün temiz/sorunsuz olduğu doğrulandı."

    @staticmethod
    def _build_ending_texts(
        state: GameState,
        ending_type: EndingType,
        total_savings: int,
        savings_percentage: float,
        defect_revealed: Optional[Defect],
        defect_was_detected: bool,
    ) -> tuple[str, str]:
        product_name = state.product.name if state.product else "ürün"
        final_price_text = _format_tl(state.final_price)
        initial_price_text = _format_tl(state.initial_price)
        savings_text = _format_tl(total_savings)

        if ending_type == EndingType.PERFECT_BARGAIN:
            return (
                "Mükemmel Pazarlık",
                f"{product_name} için {initial_price_text} liste fiyatını {final_price_text} "
                f"seviyesine indirerek {savings_text} (%{savings_percentage:.1f}) tasarruf "
                f"sağladınız ve harika bir anlaşma çıkardınız.",
            )

        if ending_type == EndingType.SMART_SHOPPING:
            if state.purchased:
                defect_note = (
                    f"Tespit edilen '{defect_revealed.name}' kusurunu doğru fiyatlandırıp "
                    if defect_was_detected and defect_revealed is not None
                    else "Bilinçli inceleme ve dengeli tekliflerle "
                )
                return (
                    "Akıllı Alışveriş",
                    f"{defect_note}{product_name} için {final_price_text} fiyatta "
                    f"({savings_text} / %{savings_percentage:.1f} indirim) el sıkıştınız.",
                )
            defect_note = (
                f"'{defect_revealed.name}' kusurunu tespit ettikten sonra "
                if defect_was_detected and defect_revealed is not None
                else "Risk ve fiyat dengesini gördükten sonra "
            )
            return (
                "Akıllı Alışveriş",
                f"{defect_note}gereksiz harcamadan kaçınarak masadan zamanında kalktınız.",
            )

        if ending_type == EndingType.WIN_WIN:
            return (
                "Kazan-Kazan Anlaşması",
                f"Satıcı güvenini ({state.seller_trust}/100) koruyarak {product_name} için "
                f"{final_price_text} fiyatta uzlaştınız ve %{savings_percentage:.1f} tasarruf elde ettiniz.",
            )

        if ending_type == EndingType.IMPATIENT_PURCHASE:
            if state.buyer_offers_count == 0:
                return (
                    "Sabırsız Satın Alma",
                    f"Hiç karşı teklif vermeden {product_name} için satıcının sunduğu "
                    f"{final_price_text} fiyatı doğrudan kabul ettiniz (%{savings_percentage:.1f} indirim).",
                )
            return (
                "Sabırsız Satın Alma",
                f"Alıcı sabrının {state.buyer_patience}/100 seviyesine düşmesiyle "
                f"{product_name} {final_price_text} fiyattan erken kabul edildi (%{savings_percentage:.1f} indirim).",
            )

        if ending_type == EndingType.HIDDEN_DEFECT:
            defect_name = defect_revealed.name if defect_revealed else "gizli kusur"
            return (
                "Gizli Kusur Sürprizi",
                f"{product_name} {final_price_text} fiyattan satın alındı; ancak inceleme "
                f"eksikliği nedeniyle '{defect_name}' kusuru sonradan ortaya çıktı.",
            )

        if ending_type == EndingType.NEGOTIATION_CRISIS:
            if state.buyer_patience <= 0:
                return (
                    "Pazarlık Krizi",
                    f"Alıcı sabrının tükenmesiyle ({state.buyer_patience}/100) pazarlık "
                    f"masası dağıldı ve {product_name} görüşmesi anlaşmasız sonlandı.",
                )
            return (
                "Pazarlık Krizi",
                f"Satıcı güveninin {state.seller_trust}/100 seviyesine gerilemesi sonucu "
                f"iletişim koptu ve {product_name} pazarlığı anlaşmasız sonlandı.",
            )

        return (
            "Anlaşma Sağlanamadı",
            f"{state.negotiation_round} tur sonunda {product_name} için ortak bir fiyat "
            "noktasında buluşulamadı ve satın alma gerçekleşmedi.",
        )

    @staticmethod
    def _compute_performance_score(
        state: GameState,
        ending_type: EndingType,
        savings_percentage: float,
        defect_revealed: Optional[Defect],
        defect_was_detected: bool,
    ) -> int:
        base_map = {
            EndingType.PERFECT_BARGAIN: 45.0,
            EndingType.SMART_SHOPPING: 42.0,
            EndingType.WIN_WIN: 38.0,
            EndingType.IMPATIENT_PURCHASE: 20.0,
            EndingType.HIDDEN_DEFECT: 14.0,
            EndingType.NO_AGREEMENT: 12.0,
            EndingType.NEGOTIATION_CRISIS: 5.0,
        }
        score = base_map.get(ending_type, 12.0)

        if state.purchased and state.final_price is not None:
            score += min(25.0, max(0.0, savings_percentage) * 1.1)
            if state.product is not None and state.final_price <= state.product.buyer_target_price:
                score += 4.0
        elif ending_type == EndingType.SMART_SHOPPING:
            score += 16.0

        patience_clamped = max(0, min(100, state.buyer_patience))
        trust_clamped = max(0, min(100, state.seller_trust))
        score += (patience_clamped / 100.0) * 9.0
        score += (trust_clamped / 100.0) * 9.0

        if state.inspection_status == InspectionType.DETAILED:
            score += 8.0
        elif state.inspection_status == InspectionType.QUICK:
            score += 4.0

        if defect_was_detected:
            score += 6.0
        elif defect_revealed is not None and state.purchased:
            score -= 10.0

        if state.purchased and state.initial_budget > 0:
            rem_ratio = max(0.0, state.buyer_budget / state.initial_budget)
            score += min(5.0, rem_ratio * 20.0)

        if ending_type == EndingType.NEGOTIATION_CRISIS or state.seller_walked_away:
            score -= 3.0

        return max(0, min(100, int(round(score))))

    @staticmethod
    def _collect_event_rounds(
        turn_history: list[TurnRecord],
        target_event: ScoringEventType,
    ) -> list[int]:
        return [
            turn.round_number
            for turn in turn_history
            if target_event in turn.scoring_events
        ]

    def _build_best_decision(
        self,
        state: GameState,
        ending_type: EndingType,
        total_savings: int,
        savings_percentage: float,
        defect_revealed: Optional[Defect],
        defect_was_detected: bool,
    ) -> str:
        defect_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.DEFECT_EVIDENCE
        )
        persuade_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.RESPECTFUL_PERSUASION
        )
        concession_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.SELLER_FAIR_CONCESSION
        )
        reasonable_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.REASONABLE_OFFER
        )
        patient_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.PATIENT_APPROACH
        )

        if defect_was_detected and defect_revealed is not None:
            if not state.purchased:
                return (
                    f"Ürünü inceleyip '{defect_revealed.name}' kusurunu tespit ettikten "
                    "sonra riskli satın alımdan vazgeçmeniz en doğru hamleniz oldu."
                )
            round_hint = (
                f"{defect_rounds[0]}. turda "
                if defect_rounds
                else ""
            )
            return (
                f"{round_hint}'{defect_revealed.name}' kusurunu tespit edip pazarlıkta "
                f"indirim gerekçesi olarak kullanmanız (%{savings_percentage:.1f} tasarruf) "
                "en etkili kararınızdı."
            )

        if state.inspection_status == InspectionType.DETAILED and state.purchased:
            return (
                "Satın alma öncesinde veya sürecinde detaylı inceleme yaparak olası "
                "gizli kusur riskini sıfırlamanız en bilinçli adım oldu."
            )

        persuade_concession = [r for r in persuade_rounds if r in concession_rounds]
        if persuade_concession:
            return (
                f"{persuade_concession[0]}. turda saygılı ikna hamlesi ile satıcıdan "
                "anlamlı bir fiyat indirimi almanız pazarlığın kırılma noktası oldu."
            )

        if state.purchased and savings_percentage >= 12.0 and state.final_price is not None:
            return (
                f"Fiyatı {_format_tl(state.initial_price)} seviyesinden "
                f"{_format_tl(state.final_price)} düzeyine çekerek "
                f"{_format_tl(total_savings)} (%{savings_percentage:.1f}) tasarruf "
                "sağlamanız çok başarılı bir bütçe yönetimiydi."
            )

        if persuade_rounds or PlayerIntervention.PERSUADE_SELLER in state.applied_interventions:
            r_text = f"{persuade_rounds[0]}. turda " if persuade_rounds else ""
            return (
                f"{r_text}satıcıyı ikna etmeye odaklanmanız güven seviyesini "
                f"({state.seller_trust}/100) destekleyen yapıcı bir hamle oldu."
            )

        if patient_rounds or PlayerIntervention.BE_PATIENT in state.applied_interventions:
            return (
                f"Sabırlı yaklaşımı koruyarak satıcı güvenini ({state.seller_trust}/100) "
                "ve pazarlık dengesini ayakta tutmanız en isabetli tercihti."
            )

        if reasonable_rounds:
            return (
                f"{reasonable_rounds[0]}. turda piyasa gerçekliğine yakın makul bir "
                "teklif sunarak görüşmenin devam etmesini sağlamanız olumlu bir adımdı."
            )

        if state.inspection_status == InspectionType.QUICK:
            return (
                "En azından hızlı inceleme yaparak ürünü tamamen körlemesine "
                "değerlendirmekten kaçınmanız faydalı bir önlem oldu."
            )

        if state.walked_away and not state.purchased:
            return (
                "Koşullar beklentinizle örtüşmediğinde masadan çekilerek "
                f"bütçenizi ({_format_tl(state.initial_budget)}) korumanız yerindeydi."
            )

        return (
            f"{state.negotiation_round} tur boyunca başlangıç bütçenizi "
            f"({_format_tl(state.initial_budget)}) aşmadan süreci yönetmeniz temel bir disiplin sağladı."
        )

    def _build_biggest_mistake(
        self,
        state: GameState,
        ending_type: EndingType,
        savings_percentage: float,
        defect_revealed: Optional[Defect],
        defect_was_detected: bool,
    ) -> str:
        lowball_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.LOWBALL_OFFER
        )
        pressure_rounds = self._collect_event_rounds(
            state.turn_history, ScoringEventType.AGGRESSIVE_PRESSURE
        )
        friction_rounds = sorted(set(lowball_rounds + pressure_rounds))

        if ending_type == EndingType.HIDDEN_DEFECT or (
            state.purchased and defect_revealed is not None and not defect_was_detected
        ):
            defect_name = defect_revealed.name if defect_revealed else "gizli kusur"
            return (
                f"Ürünü detaylı incelemeden satın almanız nedeniyle '{defect_name}' "
                "kusuru gözden kaçtı ve beklenmedik bir risk üstlenildi."
            )

        if (
            ending_type == EndingType.NEGOTIATION_CRISIS
            or state.seller_walked_away
            or (friction_rounds and state.seller_trust < 40)
        ):
            if state.buyer_patience <= 0 and state.seller_trust >= 40:
                return (
                    f"Uzayan gerilim ve reddedilen turlar alıcı sabrını sıfırladı "
                    f"({state.buyer_patience}/100); sabrı koruyacak hamleler zamanında yapılmadı."
                )
            if friction_rounds:
                rounds_label = ", ".join(str(r) for r in friction_rounds[:3])
                return (
                    f"{rounds_label}. turda aşırı düşük teklif veya agresif baskı uygulanması "
                    f"satıcı güvenini {state.seller_trust}/100 seviyesine düşürdü."
                )
            return (
                f"Satıcıyla güven ilişkisi yönetilemedi (güven: {state.seller_trust}/100) "
                "ve pazarlık masası dağıldı."
            )

        if ending_type == EndingType.IMPATIENT_PURCHASE or (
            state.purchased and state.buyer_patience <= 30
        ):
            if state.buyer_offers_count == 0:
                return (
                    "Hiç karşı teklif vermeden satıcının mevcut fiyatını hemen kabul "
                    "etmeniz önemli bir indirim fırsatını kaçırmanıza yol açtı."
                )
            return (
                f"Alıcı sabrının {state.buyer_patience}/100 seviyesine gerilemesiyle "
                "yeterli fiyat avantajı sağlanmadan erken satın alma kararı verildi."
            )

        if state.inspection_status == InspectionType.NONE:
            return (
                "Pazarlık boyunca hiç ürün incelemesi yapılmaması, gizli kusurlara "
                "karşı elinizi zayıf ve korumasız bıraktı."
            )

        if not state.purchased and state.negotiation_round >= state.max_rounds:
            return (
                f"Maksimum {state.max_rounds} tur içinde ortak bir fiyat aralığına "
                "yaklaşılamadığı için süre doldu ve anlaşma kaçırıldı."
            )

        if not state.purchased and state.walked_away and not state.detected_defects:
            return (
                f"Üründe tespit edilen bir kusur yokken {state.negotiation_round}. turda "
                "pazarlıktan çekilmeniz olası bir anlaşma fırsatını kapattı."
            )

        if friction_rounds:
            rounds_label = ", ".join(str(r) for r in friction_rounds[:3])
            return (
                f"{rounds_label}. turdaki sert veya aşırı düşük teklif satıcı direncini "
                "artırarak daha iyi bir indirim almanızı zorlaştırdı."
            )

        if state.purchased and savings_percentage < 8.0:
            return (
                f"Liste fiyatından yalnızca %{savings_percentage:.1f} indirim alınabildi; "
                "kademeli karşı teklif ve ikna hamleleriyle daha yüksek tasarruf mümkündü."
            )

        if state.consecutive_rejections >= 2:
            return (
                f"Art arda {state.consecutive_rejections} turun reddedilmesi pazarlık "
                "temposunu düşürdü ve alıcı sabrını gereksiz yere yıprattı."
            )

        return (
            "Kritik bir hata yapılmadı; ancak birkaç tur daha kademeli teklif denenerek "
            "ekstra birkaç puanlık fiyat avantajı aranabilirdi."
        )

    @staticmethod
    def _build_strategy_recommendation(
        state: GameState,
        ending_type: EndingType,
        savings_percentage: float,
        defect_revealed: Optional[Defect],
        defect_was_detected: bool,
    ) -> str:
        personality_tips = {
            SellerPersonality.STUBBORN: (
                "İnatçı satıcılara karşı açılışta aşırı düşük fiyat vermek yerine "
                "makul ve sabırlı adımlarla ilerleyin; güveni kırmadan kademeli indirim isteyin."
            ),
            SellerPersonality.HELPFUL: (
                "Yardımsever satıcılar saygılı iletişim ve ikna hamlelerine güçlü yanıt verir; "
                "güveni yüksek tutup hedef fiyatınıza sabırla yaklaşın."
            ),
            SellerPersonality.CUNNING: (
                "Kurnaz satıcılara karşı her zaman detaylı inceleme yapın; yakaladığınız "
                "kusuru pazarlık kozuna çevirerek şişirilmiş açılış fiyatını kırın."
            ),
            SellerPersonality.PROFESSIONAL: (
                "Profesyonel satıcılar mantıklı gerekçelere ve dengeli tekliflere önem verir; "
                "agresif baskı yerine ikna ve düzenli karşı teklif dengesini kullanın."
            ),
        }
        base_tip = personality_tips.get(
            state.seller_personality,
            "Dengeli ve gerekçeli tekliflerle güven-sabır dengesini koruyun.",
        )

        if ending_type == EndingType.IMPATIENT_PURCHASE and state.buyer_offers_count == 0:
            return (
                "İlk fiyatı hemen kabul etmek yerine mutlaka en az birkaç tur karşı teklif "
                f"vererek pazarlık alanını test edin. {base_tip}"
            )

        if state.inspection_status == InspectionType.NONE or (
            defect_revealed is not None and not defect_was_detected
        ):
            return (
                "Bir sonraki oyunda teklif vermeye başlamadan önce mutlaka 'Detaylı İnceleme' "
                f"yapın. {base_tip}"
            )

        if ending_type == EndingType.NEGOTIATION_CRISIS or state.seller_trust < 40:
            return (
                "Satıcı güvenini 40'ın altına düşürecek çok düşük tekliflerden kaçının; "
                f"önce ikna veya sabırlı yaklaşım ile ortamı yumuşatın. {base_tip}"
            )

        if ending_type == EndingType.IMPATIENT_PURCHASE or state.buyer_patience < 40:
            return (
                "Son turlara kalmadan önce 'Sabırlı Ol' müdahalesini ve ikna hamlelerini "
                f"kullanarak sabrınızı koruyun. {base_tip}"
            )

        if not state.purchased:
            return (
                "Orta turlarda satıcı teklifi ile kendi teklifiniz arasındaki farkı "
                f"kademeli daraltarak zamanında uzlaşma zemini kurun. {base_tip}"
            )

        if savings_percentage < 10.0:
            return (
                "İlk teklifinizi biraz daha iddialı ama makul sınırda tutup satıcıdan "
                f"ek indirim koparmak için ikna hamlesini değerlendirin. {base_tip}"
            )

        return (
            f"Mevcut stratejiniz güçlü çalıştı ({state.seller_personality.display_name} "
            f"satıcıya karşı %{savings_percentage:.1f} verim). {base_tip}"
        )
