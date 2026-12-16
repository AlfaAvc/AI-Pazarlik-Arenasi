"""Alıcı (Buyer) yapay zeka karar ajanı."""

from __future__ import annotations

import random
from typing import Optional

from dialogue_templates import render_buyer_dialogue
from models import (
    AgentAction,
    AgentDecision,
    BuyerObservation,
    BuyerStrategy,
    DIFFICULTY_PROFILES,
    DefectSeverity,
    PlayerIntervention,
    SellerPersonality,
)


class BuyerAgent:
    """Alıcı stratejilerini, kusur düzeltmelerini, sabır/güven dengesini ve oyuncu müdahalelerini yöneten ajan."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)

    def _get_rng(self, obs: BuyerObservation) -> random.Random:
        if obs.seed is not None:
            mixed = (
                (obs.seed * 1000003)
                + (obs.negotiation_round * 1009)
                + (obs.buyer_offers_count * 37)
                + (obs.consecutive_rejections * 17)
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
    def _resolve_strategy(obs: BuyerObservation) -> BuyerStrategy:
        if obs.player_intervention == PlayerIntervention.WALK_AWAY:
            return BuyerStrategy.WALK_AWAY
        if obs.player_intervention == PlayerIntervention.MORE_AGGRESSIVE:
            return BuyerStrategy.AGGRESSIVE
        if obs.player_intervention == PlayerIntervention.BE_PATIENT:
            return BuyerStrategy.PATIENT
        if obs.player_intervention == PlayerIntervention.PERSUADE_SELLER:
            return BuyerStrategy.PERSUASIVE
        return obs.selected_strategy

    @staticmethod
    def _compute_targets(obs: BuyerObservation) -> tuple[int, Optional[int]]:
        """Kusurlara göre etkin hedef fiyatı ve adil kusur tavanını hesaplar."""
        budget_cap = max(0, obs.buyer_budget)
        min_floor = min(budget_cap, max(0, int(obs.initial_price * 0.45)))

        if obs.detected_defects:
            max_discount = max(d.fair_discount_ratio for d in obs.detected_defects)
            fair_defect_ceiling = max(0, int(round(obs.initial_price * (1.0 - max_discount))))
            raw_effective = min(obs.target_price, int(round(fair_defect_ceiling * 0.96)))
            effective_target = min(budget_cap, max(min_floor, raw_effective))
            return effective_target, fair_defect_ceiling

        effective_target = min(budget_cap, max(1 if budget_cap >= 1 else 0, obs.target_price))
        return effective_target, None

    @staticmethod
    def _classify_tit_for_tat_mode(obs: BuyerObservation) -> str:
        if obs.buyer_offers_count == 0 or obs.buyer_offer is None:
            return "opening"
        if obs.last_seller_action is None:
            return "balanced"
        if (
            obs.last_seller_action in (AgentAction.REJECT, AgentAction.WALK_AWAY)
            or obs.consecutive_rejections >= 1
            or obs.last_seller_concession <= 0
            or obs.last_seller_concession_ratio < 0.015
        ):
            return "firm"
        if obs.last_seller_action == AgentAction.COUNTER_OFFER and (
            obs.last_seller_concession_ratio >= 0.03
            or (obs.last_seller_concession_ratio >= 0.025 and obs.seller_trust >= 55)
        ):
            return "cooperative"
        return "balanced"

    def decide(self, obs: BuyerObservation) -> AgentDecision:
        rng = self._get_rng(obs)
        profile = DIFFICULTY_PROFILES[obs.difficulty]
        active_seller_price = obs.seller_offer if obs.seller_offer is not None else obs.current_price
        effective_target, fair_defect_ceiling = self._compute_targets(obs)
        active_strategy = self._resolve_strategy(obs)
        tft_mode = (
            self._classify_tit_for_tat_mode(obs)
            if active_strategy == BuyerStrategy.TIT_FOR_TAT
            else ""
        )

        has_high_defect = any(d.severity == DefectSeverity.HIGH for d in obs.detected_defects)
        has_med_or_high_defect = any(
            d.severity in (DefectSeverity.MEDIUM, DefectSeverity.HIGH) for d in obs.detected_defects
        )

        # 1) Oyuncu müdahalesi: Pazarlıktan Çekil veya strateji doğrudan WALK_AWAY
        if obs.player_intervention == PlayerIntervention.WALK_AWAY or active_strategy == BuyerStrategy.WALK_AWAY:
            message, reason = render_buyer_dialogue(
                AgentAction.WALK_AWAY,
                BuyerStrategy.WALK_AWAY,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=None,
                target_price=obs.target_price,
                effective_target=effective_target,
                seller_price=active_seller_price,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                buyer_patience=obs.buyer_patience,
                seller_personality=obs.seller_personality,
                player_intervention=obs.player_intervention,
                fair_defect_ceiling=fair_defect_ceiling,
                rng=rng,
            )
            return AgentDecision(
                agent="buyer",
                action=AgentAction.WALK_AWAY,
                price=None,
                strategy=BuyerStrategy.WALK_AWAY.value,
                reason=reason,
                message=message,
                metadata={
                    "effective_target": effective_target,
                    "fair_defect_ceiling": fair_defect_ceiling,
                },
            )

        # 2) Oyuncu müdahalesi: Mevcut Teklifi Kabul Et (asla bütçe üstü kabul etme!)
        if obs.player_intervention == PlayerIntervention.ACCEPT_CURRENT:
            if active_seller_price <= obs.buyer_budget:
                message, reason = render_buyer_dialogue(
                    AgentAction.ACCEPT,
                    active_strategy,
                    product_name=obs.product_name,
                    round_number=obs.negotiation_round,
                    max_rounds=obs.max_rounds,
                    price=active_seller_price,
                    target_price=obs.target_price,
                    effective_target=effective_target,
                    seller_price=active_seller_price,
                    buyer_budget=obs.buyer_budget,
                    detected_defects=obs.detected_defects,
                    seller_trust=obs.seller_trust,
                    buyer_patience=obs.buyer_patience,
                    seller_personality=obs.seller_personality,
                    player_intervention=obs.player_intervention,
                    fair_defect_ceiling=fair_defect_ceiling,
                    tft_mode=tft_mode,
                    rng=rng,
                )
                meta = {
                    "effective_target": effective_target,
                    "fair_defect_ceiling": fair_defect_ceiling,
                }
                if tft_mode:
                    meta["tft_mode"] = tft_mode
                return AgentDecision(
                    agent="buyer",
                    action=AgentAction.ACCEPT,
                    price=active_seller_price,
                    strategy=active_strategy.value,
                    reason=reason,
                    message=message,
                    metadata=meta,
                )

            # Bütçe sınırı aşılıyorsa kabul yerine bütçe limitinde teklif sun
            fallback_action = AgentAction.COUNTER_OFFER if obs.buyer_offers_count > 0 else AgentAction.MAKE_OFFER
            capped_price = max(0, obs.buyer_budget)
            message, reason = render_buyer_dialogue(
                fallback_action,
                active_strategy,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=capped_price,
                target_price=obs.target_price,
                effective_target=effective_target,
                seller_price=active_seller_price,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                buyer_patience=obs.buyer_patience,
                seller_personality=obs.seller_personality,
                player_intervention=obs.player_intervention,
                fair_defect_ceiling=fair_defect_ceiling,
                at_budget_limit=True,
                tft_mode=tft_mode,
                rng=rng,
            )
            meta = {
                "effective_target": effective_target,
                "fair_defect_ceiling": fair_defect_ceiling,
                "budget_capped": True,
            }
            if tft_mode:
                meta["tft_mode"] = tft_mode
            return AgentDecision(
                agent="buyer",
                action=fallback_action,
                price=capped_price,
                strategy=active_strategy.value,
                reason=reason,
                message=message,
                metadata=meta,
            )

        # 3) Otomatik çekilme kontrolleri
        patience_walkaway = (
            obs.buyer_offers_count > 0
            and obs.buyer_patience <= profile.walkaway_patience_threshold
            and active_seller_price > effective_target
        )
        defect_walkaway_ceiling = (
            int(round(fair_defect_ceiling * (1.05 if has_high_defect else 1.08)))
            if fair_defect_ceiling is not None
            else None
        )
        defect_walkaway = (
            has_med_or_high_defect
            and defect_walkaway_ceiling is not None
            and obs.negotiation_round >= 4
            and obs.consecutive_rejections >= 2
            and active_seller_price > defect_walkaway_ceiling
        )

        if patience_walkaway or defect_walkaway:
            message, reason = render_buyer_dialogue(
                AgentAction.WALK_AWAY,
                active_strategy,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=None,
                target_price=obs.target_price,
                effective_target=effective_target,
                seller_price=active_seller_price,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                buyer_patience=obs.buyer_patience,
                seller_personality=obs.seller_personality,
                player_intervention=obs.player_intervention,
                fair_defect_ceiling=fair_defect_ceiling,
                defect_walkaway=defect_walkaway,
                patience_walkaway=patience_walkaway,
                tft_mode=tft_mode,
                rng=rng,
            )
            meta = {
                "effective_target": effective_target,
                "fair_defect_ceiling": fair_defect_ceiling,
                "patience_walkaway": patience_walkaway,
                "defect_walkaway": defect_walkaway,
            }
            if tft_mode:
                meta["tft_mode"] = tft_mode
            return AgentDecision(
                agent="buyer",
                action=AgentAction.WALK_AWAY,
                price=None,
                strategy=active_strategy.value,
                reason=reason,
                message=message,
                metadata=meta,
            )

        # 4) Otomatik kabul kontrolleri (ilk teklif verilmeden otomatik kabul etme!)
        if obs.buyer_offers_count >= 1 and active_seller_price <= obs.buyer_budget:
            is_final_rounds = obs.negotiation_round >= max(2, obs.max_rounds - 1)
            near_mult = 1.07 if obs.buyer_patience <= 40 else 1.04
            near_target_limit = min(obs.buyer_budget, int(round(effective_target * near_mult)))
            defect_safe_for_near = (
                fair_defect_ceiling is None
                or not has_med_or_high_defect
                or active_seller_price <= int(round(fair_defect_ceiling * 1.03))
            )
            allow_near_accept = (
                is_final_rounds
                and defect_safe_for_near
                and obs.player_intervention
                not in (PlayerIntervention.MORE_AGGRESSIVE, PlayerIntervention.PERSUADE_SELLER)
                and active_seller_price <= near_target_limit
            )

            meets_target = active_seller_price <= effective_target
            meets_defect_ceiling = (
                fair_defect_ceiling is not None and active_seller_price <= fair_defect_ceiling
            )

            if meets_target or meets_defect_ceiling or allow_near_accept:
                extra_note = (
                    "Son turlarda hedefe yakın kabul"
                    if (allow_near_accept and not meets_target and not meets_defect_ceiling)
                    else ""
                )
                message, reason = render_buyer_dialogue(
                    AgentAction.ACCEPT,
                    active_strategy,
                    product_name=obs.product_name,
                    round_number=obs.negotiation_round,
                    max_rounds=obs.max_rounds,
                    price=active_seller_price,
                    target_price=obs.target_price,
                    effective_target=effective_target,
                    seller_price=active_seller_price,
                    buyer_budget=obs.buyer_budget,
                    detected_defects=obs.detected_defects,
                    seller_trust=obs.seller_trust,
                    buyer_patience=obs.buyer_patience,
                    seller_personality=obs.seller_personality,
                    player_intervention=obs.player_intervention,
                    fair_defect_ceiling=fair_defect_ceiling,
                    tft_mode=tft_mode,
                    rng=rng,
                    extra_note=extra_note,
                )
                meta = {
                    "effective_target": effective_target,
                    "fair_defect_ceiling": fair_defect_ceiling,
                }
                if tft_mode:
                    meta["tft_mode"] = tft_mode
                return AgentDecision(
                    agent="buyer",
                    action=AgentAction.ACCEPT,
                    price=active_seller_price,
                    strategy=active_strategy.value,
                    reason=reason,
                    message=message,
                    metadata=meta,
                )

        # 5) Stratejiye göre teklif hesaplama
        offer_price, max_willingness = self._calculate_offer(
            obs=obs,
            strategy=active_strategy,
            effective_target=effective_target,
            fair_defect_ceiling=fair_defect_ceiling,
            active_seller_price=active_seller_price,
            rng=rng,
            tft_mode=tft_mode,
        )

        # Hesaplanan teklif satıcının mevcut teklifine ulaştıysa ve güvenli ise kabul et
        if (
            obs.buyer_offers_count >= 1
            and offer_price >= active_seller_price
            and active_seller_price <= obs.buyer_budget
            and active_seller_price <= max_willingness
            and (
                fair_defect_ceiling is None
                or not has_med_or_high_defect
                or active_seller_price <= int(round(fair_defect_ceiling * 1.03))
            )
        ):
            message, reason = render_buyer_dialogue(
                AgentAction.ACCEPT,
                active_strategy,
                product_name=obs.product_name,
                round_number=obs.negotiation_round,
                max_rounds=obs.max_rounds,
                price=active_seller_price,
                target_price=obs.target_price,
                effective_target=effective_target,
                seller_price=active_seller_price,
                buyer_budget=obs.buyer_budget,
                detected_defects=obs.detected_defects,
                seller_trust=obs.seller_trust,
                buyer_patience=obs.buyer_patience,
                seller_personality=obs.seller_personality,
                player_intervention=obs.player_intervention,
                fair_defect_ceiling=fair_defect_ceiling,
                tft_mode=tft_mode,
                rng=rng,
            )
            meta = {
                "effective_target": effective_target,
                "fair_defect_ceiling": fair_defect_ceiling,
            }
            if tft_mode:
                meta["tft_mode"] = tft_mode
            return AgentDecision(
                agent="buyer",
                action=AgentAction.ACCEPT,
                price=active_seller_price,
                strategy=active_strategy.value,
                reason=reason,
                message=message,
                metadata=meta,
            )

        # Bütçe ve aktif satıcı fiyatı sınırları
        if active_seller_price > 1 and offer_price >= active_seller_price:
            offer_price = min(obs.buyer_budget, active_seller_price - 1)
        offer_price = max(0, min(obs.buyer_budget, offer_price))

        if active_strategy == BuyerStrategy.PERSUASIVE or (
            active_strategy == BuyerStrategy.TIT_FOR_TAT and tft_mode == "cooperative"
        ):
            action = AgentAction.PERSUADE
        elif obs.buyer_offers_count == 0 or obs.buyer_offer is None:
            action = AgentAction.MAKE_OFFER
        else:
            action = AgentAction.COUNTER_OFFER

        at_budget_limit = obs.buyer_budget > 0 and offer_price >= obs.buyer_budget
        message, reason = render_buyer_dialogue(
            action,
            active_strategy,
            product_name=obs.product_name,
            round_number=obs.negotiation_round,
            max_rounds=obs.max_rounds,
            price=offer_price,
            target_price=obs.target_price,
            effective_target=effective_target,
            seller_price=active_seller_price,
            buyer_budget=obs.buyer_budget,
            detected_defects=obs.detected_defects,
            seller_trust=obs.seller_trust,
            buyer_patience=obs.buyer_patience,
            seller_personality=obs.seller_personality,
            player_intervention=obs.player_intervention,
            fair_defect_ceiling=fair_defect_ceiling,
            at_budget_limit=at_budget_limit,
            tft_mode=tft_mode,
            rng=rng,
        )

        # Sert değişmez (hard invariant) koruması
        if action == AgentAction.ACCEPT and offer_price > obs.buyer_budget:
            action = AgentAction.COUNTER_OFFER if obs.buyer_offers_count > 0 else AgentAction.MAKE_OFFER
            offer_price = max(0, obs.buyer_budget)
        else:
            offer_price = max(0, min(obs.buyer_budget, offer_price))

        meta = {
            "effective_target": effective_target,
            "fair_defect_ceiling": fair_defect_ceiling,
            "at_budget_limit": at_budget_limit,
        }
        if tft_mode:
            meta["tft_mode"] = tft_mode
        return AgentDecision(
            agent="buyer",
            action=action,
            price=offer_price,
            strategy=active_strategy.value,
            reason=reason,
            message=message,
            metadata=meta,
        )

    def _calculate_offer(
        self,
        *,
        obs: BuyerObservation,
        strategy: BuyerStrategy,
        effective_target: int,
        fair_defect_ceiling: Optional[int],
        active_seller_price: int,
        rng: random.Random,
        tft_mode: str = "",
    ) -> tuple[int, int]:
        budget_cap = max(0, obs.buyer_budget)
        min_anchor = min(budget_cap, max(1 if budget_cap >= 1 else 0, int(obs.initial_price * 0.45)))
        progress = min(1.0, max(0.0, obs.negotiation_round / max(1, obs.max_rounds)))

        # Stratejiye göre azami ödeme isteği (her zaman <= buyer_budget)
        if obs.detected_defects and fair_defect_ceiling is not None:
            max_willingness = min(budget_cap, max(effective_target, fair_defect_ceiling))
        elif strategy == BuyerStrategy.AGGRESSIVE:
            max_willingness = min(budget_cap, int(round(effective_target * 1.03)))
        elif strategy == BuyerStrategy.PATIENT:
            max_willingness = min(budget_cap, int(round(effective_target * (1.0 + 0.06 * progress))))
        elif strategy == BuyerStrategy.PERSUASIVE:
            max_willingness = min(budget_cap, int(round(effective_target * (1.0 + 0.05 * progress))))
        elif strategy == BuyerStrategy.TIT_FOR_TAT:
            if tft_mode == "firm":
                max_willingness = min(budget_cap, int(round(effective_target * 1.02)))
            elif tft_mode == "cooperative":
                max_willingness = min(budget_cap, int(round(effective_target * (1.02 + 0.07 * progress))))
            else:
                max_willingness = min(budget_cap, int(round(effective_target * (1.0 + 0.06 * progress))))
        else:
            # BALANCED
            max_willingness = min(budget_cap, int(round(effective_target * (1.0 + 0.08 * progress))))

        # İlk teklif
        if obs.buyer_offers_count == 0 or obs.buyer_offer is None:
            if strategy == BuyerStrategy.AGGRESSIVE:
                ratio = 0.81 + rng.uniform(-0.02, 0.015)
            elif strategy == BuyerStrategy.PATIENT:
                ratio = 0.88 + rng.uniform(-0.01, 0.01)
            elif strategy == BuyerStrategy.PERSUASIVE:
                ratio = 0.92 + rng.uniform(-0.01, 0.015)
            elif strategy == BuyerStrategy.TIT_FOR_TAT:
                ratio = 0.90 + rng.uniform(-0.01, 0.01)
            else:
                # BALANCED
                ratio = 0.90 + rng.uniform(-0.015, 0.015)

            # Güven ve satıcı kişiliğine göre ince ayar
            if obs.seller_trust >= 65:
                ratio += 0.01
            if obs.seller_personality == SellerPersonality.STUBBORN and strategy != BuyerStrategy.AGGRESSIVE:
                ratio += 0.015

            raw_offer = self._round_price(effective_target * ratio, obs.initial_price)

            # İlk turda pazarlığın gerçekten yaşanması için satıcı fiyatının altında kal
            if active_seller_price > min_anchor:
                undercut_cap = active_seller_price - max(1, int(round(active_seller_price * 0.03)))
                raw_offer = min(raw_offer, undercut_cap)
            elif active_seller_price > 1:
                raw_offer = min(raw_offer, active_seller_price - 1)

            offer = max(min_anchor, min(budget_cap, raw_offer))
            return offer, max_willingness

        # Karşı teklif turları
        prev_offer = obs.buyer_offer

        # Yeni kusur tespiti nedeniyle önceki teklif güncel etkin hedefin üstündeyse aşağı revize et
        if obs.detected_defects and prev_offer > effective_target:
            revised = self._round_price(effective_target * 0.97, obs.initial_price)
            offer = max(min_anchor, min(budget_cap, min(prev_offer, revised)))
            return offer, max_willingness

        ceiling = min(max_willingness, active_seller_price)
        if prev_offer >= ceiling:
            return min(budget_cap, prev_offer), max_willingness

        gap = ceiling - prev_offer

        if strategy == BuyerStrategy.AGGRESSIVE:
            step_ratio = 0.20 + (0.07 if obs.consecutive_rejections >= 2 else 0.0)
            if obs.seller_trust < 35:
                step_ratio -= 0.04
        elif strategy == BuyerStrategy.PATIENT:
            step_ratio = 0.26 + 0.08 * progress
        elif strategy == BuyerStrategy.PERSUASIVE:
            step_ratio = 0.31 + (0.04 if obs.seller_trust >= 60 else 0.0) + 0.06 * progress
        elif strategy == BuyerStrategy.TIT_FOR_TAT:
            if tft_mode == "firm":
                step_ratio = 0.14
            elif tft_mode == "cooperative":
                step_ratio = 0.42 + 0.08 * progress
            else:
                step_ratio = 0.28 + 0.08 * progress
        else:
            # BALANCED
            step_ratio = 0.36 + 0.10 * progress

        # Sabır ve satıcı kişiliği etkisi
        if obs.buyer_patience <= 40:
            step_ratio += 0.08
        elif obs.buyer_patience >= 80:
            step_ratio -= 0.03

        if obs.seller_personality == SellerPersonality.HELPFUL:
            step_ratio -= 0.03
        elif (
            obs.seller_personality == SellerPersonality.STUBBORN
            and obs.consecutive_rejections >= 1
            and not (strategy == BuyerStrategy.TIT_FOR_TAT and tft_mode == "firm")
        ):
            step_ratio += 0.03

        step_ratio = max(0.12, min(0.58, step_ratio * rng.uniform(0.95, 1.05)))
        min_step = max(1, int(round(obs.initial_price * 0.005)))
        step = max(min_step, int(round(gap * step_ratio)))

        raw_offer = self._round_price(prev_offer + step, obs.initial_price)
        if raw_offer <= prev_offer and prev_offer < ceiling:
            raw_offer = min(ceiling, prev_offer + min_step)

        offer = max(prev_offer, min(budget_cap, raw_offer))
        return offer, max_willingness
