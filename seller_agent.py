"""Satıcı (Seller) yapay zeka karar ajanı."""

from __future__ import annotations

import random
from typing import Optional

from dialogue_templates import render_seller_dialogue
from models import (
    AgentAction,
    AgentDecision,
    BuyerStrategy,
    DIFFICULTY_PROFILES,
    SellerObservation,
    SellerPersonality,
)


class SellerAgent:
    """Satıcı kişiliklerini, zorluk profillerini, güven ve kusur duyarlılığını yöneten ajan."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)

    def _get_rng(self, obs: SellerObservation) -> random.Random:
        if obs.seed is not None:
            mixed = (
                (obs.seed * 1000003)
                + (obs.negotiation_round * 2017)
                + ((obs.buyer_offer or 0) * 13)
                + (obs.consecutive_rejections * 29)
            )
            return random.Random(mixed)
        return self._rng

    @staticmethod
    def _round_price(value: float, reference_price: int) -> int:
        rounded = int(round(value))
        if reference_price >= 10000:
            return int(round(rounded / 50.0) * 50)
        if reference_price >= 2000:
            return int(round(rounded / 10.0) * 10)
        return rounded

    @staticmethod
    def _condition_multiplier(product_condition: str) -> float:
        text = product_condition.lower()
        worn_keywords = (
            "orta",
            "çizik",
            "hasar",
            "yıpran",
            "kullanıl",
            "eski",
            "kusur",
            "darbe",
            "fair",
            "used",
        )
        mint_keywords = (
            "sıfır",
            "mükemmel",
            "kusursuz",
            "çok iyi",
            "mint",
            "new",
            "garantili",
        )
        if any(kw in text for kw in worn_keywords):
            return 1.08
        if any(kw in text for kw in mint_keywords):
            return 0.94
        return 1.0

    @staticmethod
    def _bounded_trust_multiplier(seller_trust: int, personality: SellerPersonality) -> float:
        clamped = max(0, min(100, seller_trust))
        delta = (clamped - 50) / 50.0
        mult = max(0.75, min(1.25, 1.0 + 0.25 * delta))
        if personality == SellerPersonality.STUBBORN:
            if clamped < 40:
                return min(mult, 0.70)
            if clamped < 60:
                return min(mult, 0.85)
            if clamped >= 75:
                return min(1.18, mult)
        return mult

    def decide(self, obs: SellerObservation) -> AgentDecision:
        rng = self._get_rng(obs)
        profile = DIFFICULTY_PROFILES[obs.difficulty]
        safe_current_offer = max(obs.seller_min_price, obs.current_seller_offer)
        is_persuading = obs.persuasion_active or obs.buyer_action == AgentAction.PERSUADE

        # 1) Alıcı pazarlıktan çekildiyse mevcut satıcı teklifiyle reddet (fiyat düşürme!)
        if obs.buyer_action == AgentAction.WALK_AWAY:
            reject_price = safe_current_offer if obs.current_seller_offer < obs.seller_min_price else obs.current_seller_offer
            message, reason = render_seller_dialogue(
                AgentAction.REJECT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=reject_price,
                min_price=obs.seller_min_price,
                buyer_offer=obs.buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                buyer_walked_away=True,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.REJECT,
                price=reject_price,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
            )

        # 2) Alıcı mevcut teklifi kabul ettiyse taban fiyat kontrolü yap
        if obs.buyer_action == AgentAction.ACCEPT:
            candidate_price = obs.buyer_offer if obs.buyer_offer is not None else obs.current_seller_offer
            if candidate_price >= obs.seller_min_price:
                message, reason = render_seller_dialogue(
                    AgentAction.ACCEPT,
                    obs.personality,
                    product_name=obs.product_name,
                    round_number=obs.negotiation_round,
                    max_rounds=obs.max_rounds,
                    price=candidate_price,
                    min_price=obs.seller_min_price,
                    buyer_offer=candidate_price,
                    current_seller_offer=obs.current_seller_offer,
                    buyer_budget=obs.buyer_budget,
                    detected_defects=obs.detected_defects,
                    seller_trust=obs.seller_trust,
                    persuasion_active=is_persuading,
                    product_condition=obs.product_condition,
                    rng=rng,
                )
                return AgentDecision(
                    agent="seller",
                    action=AgentAction.ACCEPT,
                    price=candidate_price,
                    strategy=obs.personality.value,
                    reason=reason,
                    message=message,
                )
            # Taban fiyatın altındaki hatalı kabul talebini reddet
            message, reason = render_seller_dialogue(
                AgentAction.REJECT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=safe_current_offer,
                min_price=obs.seller_min_price,
                buyer_offer=candidate_price,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                at_min_price=safe_current_offer <= obs.seller_min_price,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.REJECT,
                price=safe_current_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
            )

        # 3) Geçerli bir alıcı teklifi yoksa kendiliğinden fiyat düşürme!
        if obs.buyer_offer is None:
            message, reason = render_seller_dialogue(
                AgentAction.REJECT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=safe_current_offer,
                min_price=obs.seller_min_price,
                buyer_offer=None,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                extra_note="Geçerli alıcı teklifi bulunmadığı için fiyat sabit tutuldu",
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.REJECT,
                price=safe_current_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
            )

        buyer_offer = obs.buyer_offer

        # 4) Alıcı teklifi zaten mevcut satıcı teklifine eşit/üstünde ve taban fiyat sağlanıyorsa kabul et
        if buyer_offer >= safe_current_offer and buyer_offer >= obs.seller_min_price:
            message, reason = render_seller_dialogue(
                AgentAction.ACCEPT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=buyer_offer,
                min_price=obs.seller_min_price,
                buyer_offer=buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.ACCEPT,
                price=buyer_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
            )

        # 5) STUBBORN kişiliği aşırı düşük teklifleri (< 0.82 * seller_min_price) doğrudan reddeder
        if obs.personality == SellerPersonality.STUBBORN and buyer_offer < 0.82 * obs.seller_min_price:
            message, reason = render_seller_dialogue(
                AgentAction.REJECT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=safe_current_offer,
                min_price=obs.seller_min_price,
                buyer_offer=buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                lowball=True,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.REJECT,
                price=safe_current_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
                metadata={"lowball_rejected": True},
            )

        # 6) Satıcı zaten mutlak taban fiyattaysa (headroom == 0) daha aşağı inemez
        headroom = safe_current_offer - obs.seller_min_price
        if headroom <= 0:
            if buyer_offer >= obs.seller_min_price:
                message, reason = render_seller_dialogue(
                    AgentAction.ACCEPT,
                    obs.personality,
                    product_name=obs.product_name,
                    round_number=obs.negotiation_round,
                    max_rounds=obs.max_rounds,
                    price=buyer_offer,
                    min_price=obs.seller_min_price,
                    buyer_offer=buyer_offer,
                    current_seller_offer=obs.current_seller_offer,
                    buyer_budget=obs.buyer_budget,
                    detected_defects=obs.detected_defects,
                    seller_trust=obs.seller_trust,
                    persuasion_active=is_persuading,
                    product_condition=obs.product_condition,
                    rng=rng,
                )
                return AgentDecision(
                    agent="seller",
                    action=AgentAction.ACCEPT,
                    price=buyer_offer,
                    strategy=obs.personality.value,
                    reason=reason,
                    message=message,
                )

            message, reason = render_seller_dialogue(
                AgentAction.REJECT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=obs.seller_min_price,
                min_price=obs.seller_min_price,
                buyer_offer=buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                at_min_price=True,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.REJECT,
                price=obs.seller_min_price,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
                metadata={"at_min_price": True},
            )

        # Diğer kişilikler için aşırı düşük tekliflerde (< 0.62 * seller_min_price, kusur/ikna yoksa) fiyat koruma
        if (
            obs.personality in (SellerPersonality.CUNNING, SellerPersonality.PROFESSIONAL)
            and buyer_offer < 0.62 * obs.seller_min_price
            and not is_persuading
            and not obs.detected_defects
        ):
            message, reason = render_seller_dialogue(
                AgentAction.REJECT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=safe_current_offer,
                min_price=obs.seller_min_price,
                buyer_offer=buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                lowball=True,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.REJECT,
                price=safe_current_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
                metadata={"lowball_rejected": True},
            )

        # 7) Kişilik, zorluk, güven, ikna, kondisyon ve kusurlara göre indirim oranı hesaplama
        round_progress = min(1.0, max(0.0, obs.negotiation_round / max(1, obs.max_rounds)))
        cunning_mode = ""

        if obs.personality == SellerPersonality.STUBBORN:
            base_rate = 0.16 + 0.06 * round_progress
        elif obs.personality == SellerPersonality.HELPFUL:
            base_rate = 0.34 + 0.14 * round_progress
        elif obs.personality == SellerPersonality.CUNNING:
            base_rate = 0.26 + 0.10 * round_progress
            if obs.buyer_budget >= safe_current_offer * 0.96:
                cunning_mode = "firm"
                base_rate *= 0.42
            else:
                cunning_mode = "close_deal"
                if obs.buyer_budget >= obs.seller_min_price:
                    base_rate *= 1.45 if obs.buyer_budget < safe_current_offer * 0.88 else 1.25
                else:
                    base_rate *= 0.90
        else:
            # PROFESSIONAL
            base_rate = 0.26 + 0.12 * round_progress

        trust_mult = self._bounded_trust_multiplier(obs.seller_trust, obs.personality)
        condition_mult = self._condition_multiplier(obs.product_condition)
        rate = base_rate * profile.seller_concession_mult * trust_mult * condition_mult

        # İkna bonusu (persuasion_active / PERSUADE aksiyonu)
        if is_persuading:
            persuasion_scale = {
                SellerPersonality.STUBBORN: 0.50,
                SellerPersonality.HELPFUL: 1.65,
                SellerPersonality.CUNNING: 0.70,
                SellerPersonality.PROFESSIONAL: 1.10,
            }[obs.personality]
            rate += profile.persuasion_bonus * persuasion_scale

        # Tespit edilen kusurlar (özellikle PROFESSIONAL ve HELPFUL güçlü tepki verir)
        if obs.detected_defects:
            max_discount = max(d.fair_discount_ratio for d in obs.detected_defects)
            defect_anchor = max(obs.seller_min_price, int(round(obs.initial_price * (1.0 - max_discount))))
            if safe_current_offer > defect_anchor:
                defect_bonus = {
                    SellerPersonality.HELPFUL: 0.22,
                    SellerPersonality.PROFESSIONAL: 0.19,
                    SellerPersonality.CUNNING: 0.08,
                    SellerPersonality.STUBBORN: 0.05,
                }[obs.personality]
                rate += defect_bonus

        # Alıcı stratejisi ve ardışık reddetme dinamikleri
        if obs.buyer_strategy == BuyerStrategy.AGGRESSIVE and obs.personality == SellerPersonality.STUBBORN:
            rate *= 0.85
        elif obs.consecutive_rejections >= 2 and obs.seller_trust >= 45 and cunning_mode != "firm":
            rate *= 1.08

        # Sınırlı rastgelelik ve güvenli oran aralığı
        rate = max(0.03, min(0.68, rate * rng.uniform(0.95, 1.05)))

        concession = max(1, int(round(headroom * rate)))
        raw_counter = self._round_price(safe_current_offer - concession, obs.initial_price)
        counter_offer = max(obs.seller_min_price, min(safe_current_offer, raw_counter))

        # Yuvarlama nedeniyle yerinde saymayı önle (mümkünse en az 1 adım in)
        if counter_offer == safe_current_offer and safe_current_offer > obs.seller_min_price:
            min_step = 50 if obs.initial_price >= 10000 else (10 if obs.initial_price >= 2000 else 1)
            counter_offer = max(obs.seller_min_price, safe_current_offer - min(headroom, min_step))

        # 8) Karşı teklif alıcı teklifine ulaştıysa veya zorluk kabul marjı içindeyse KABUL ET
        margin_threshold = int(round(counter_offer * (1.0 - profile.seller_accept_margin_ratio)))
        allow_margin_accept = (
            profile.seller_accept_margin_ratio > 0
            and buyer_offer >= margin_threshold
            and not (obs.personality == SellerPersonality.STUBBORN and obs.seller_trust < 50 and obs.negotiation_round == 1)
            and not (cunning_mode == "firm" and obs.negotiation_round <= 2)
        )

        if buyer_offer >= obs.seller_min_price and (counter_offer <= buyer_offer or allow_margin_accept):
            message, reason = render_seller_dialogue(
                AgentAction.ACCEPT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=buyer_offer,
                min_price=obs.seller_min_price,
                buyer_offer=buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                cunning_mode=cunning_mode,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.ACCEPT,
                price=buyer_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
                metadata={"cunning_mode": cunning_mode} if cunning_mode else {},
            )

        # Sert değişmez koruması: taban fiyatın altı yasak, mevcut fiyatın üstü yasak
        counter_offer = max(obs.seller_min_price, min(safe_current_offer, counter_offer))
        if counter_offer <= buyer_offer and buyer_offer >= obs.seller_min_price:
            message, reason = render_seller_dialogue(
                AgentAction.ACCEPT,
                obs.personality,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=buyer_offer,
                min_price=obs.seller_min_price,
                buyer_offer=buyer_offer,
                current_seller_offer=obs.current_seller_offer,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                persuasion_active=is_persuading,
                product_condition=obs.product_condition,
                cunning_mode=cunning_mode,
                rng=rng,
            )
            return AgentDecision(
                agent="seller",
                action=AgentAction.ACCEPT,
                price=buyer_offer,
                strategy=obs.personality.value,
                reason=reason,
                message=message,
            )

        message, reason = render_seller_dialogue(
            AgentAction.COUNTER_OFFER,
            obs.personality,
            product_name=obs.product_name,
            round_number=obs.negotiation_round,
            max_rounds=obs.max_rounds,
            price=counter_offer,
            min_price=obs.seller_min_price,
            buyer_offer=buyer_offer,
            current_seller_offer=obs.current_seller_offer,
            buyer_budget=obs.buyer_budget,
            detected_defects=obs.detected_defects,
            seller_trust=obs.seller_trust,
            persuasion_active=is_persuading,
            product_condition=obs.product_condition,
            cunning_mode=cunning_mode,
            rng=rng,
        )
        return AgentDecision(
            agent="seller",
            action=AgentAction.COUNTER_OFFER,
            price=counter_offer,
            strategy=obs.personality.value,
            reason=reason,
            message=message,
            metadata={
                "concession_rate": round(rate, 4),
                "cunning_mode": cunning_mode,
            },
        )
