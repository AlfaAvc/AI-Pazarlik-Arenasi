"""Pazarlık puanlama sistemi: satıcı güveni ve alıcı sabrı yönetimi."""

from __future__ import annotations

from typing import Any, Optional

from models import (
    DIFFICULTY_PROFILES,
    Difficulty,
    GameState,
    ScoringEventType,
)

BASE_EVENT_DELTAS: dict[ScoringEventType, tuple[int, int]] = {
    ScoringEventType.REASONABLE_OFFER: (6, 1),
    ScoringEventType.LOWBALL_OFFER: (-10, -4),
    ScoringEventType.RESPECTFUL_PERSUASION: (7, 2),
    ScoringEventType.AGGRESSIVE_PRESSURE: (-8, -6),
    ScoringEventType.DEFECT_EVIDENCE: (3, -3),
    ScoringEventType.PATIENT_APPROACH: (4, 6),
    ScoringEventType.INSPECTION_QUICK: (0, -2),
    ScoringEventType.INSPECTION_DETAILED: (0, -5),
    ScoringEventType.ROUND_ELAPSED: (0, -6),
    ScoringEventType.SELLER_FAIR_CONCESSION: (2, 3),
    ScoringEventType.SELLER_STUBBORN_REFUSAL: (-2, -9),
}


def clamp_score(value: int) -> int:
    """Puan değerini kesinlikle [0, 100] aralığına sınırlar."""
    return max(0, min(100, int(round(value))))


class ScoringSystem:
    """Zorluk çarpanlı ve idempotent olay tabanlı puanlama motoru."""

    BASE_EVENT_DELTAS: dict[ScoringEventType, tuple[int, int]] = BASE_EVENT_DELTAS

    def compute_deltas(
        self,
        event_type: ScoringEventType,
        difficulty: Difficulty,
    ) -> tuple[int, int]:
        """Olay tipi ve zorluk seviyesine göre (güven_değişimi, sabır_değişimi) hesaplar."""
        if event_type not in BASE_EVENT_DELTAS:
            raise ValueError(f"Desteklenmeyen puanlama olayı: {event_type!r}")

        base_trust_delta, base_patience_delta = BASE_EVENT_DELTAS[event_type]
        profile = DIFFICULTY_PROFILES[difficulty]

        if base_trust_delta > 0:
            trust_delta = int(round(base_trust_delta * profile.seller_trust_gain_mult))
        elif base_trust_delta < 0:
            trust_delta = int(round(base_trust_delta * profile.seller_trust_loss_mult))
        else:
            trust_delta = 0

        if base_patience_delta < 0:
            patience_delta = int(round(base_patience_delta * profile.buyer_patience_decay_mult))
        else:
            patience_delta = base_patience_delta

        return trust_delta, patience_delta

    def apply_event(
        self,
        state: GameState,
        event_type: ScoringEventType,
        event_key: tuple[Any, ...],
    ) -> bool:
        """Olayı yalnızca daha önce uygulanmadıysa duruma işler (idempotent)."""
        if event_key in state.applied_scoring_events:
            return False

        trust_delta, patience_delta = self.compute_deltas(event_type, state.difficulty)
        state.applied_scoring_events.add(event_key)
        state.seller_trust = clamp_score(state.seller_trust + trust_delta)
        state.buyer_patience = clamp_score(state.buyer_patience + patience_delta)
        return True

    def classify_buyer_offer(
        self,
        offer: int,
        state: GameState,
    ) -> Optional[ScoringEventType]:
        """Alıcı teklifini aşırı düşük, makul veya nötr olarak sınıflandırır."""
        if offer <= 0:
            return ScoringEventType.LOWBALL_OFFER

        product = state.product
        reference_ask = (
            state.seller_offer
            if state.seller_offer > 0
            else (
                state.initial_price
                if state.initial_price > 0
                else (product.initial_price if product is not None else 0)
            )
        )
        if reference_ask <= 0:
            return None

        if offer >= reference_ask:
            return ScoringEventType.REASONABLE_OFFER

        seller_min = (
            product.seller_min_price
            if product is not None
            else max(1, int(round(reference_ask * 0.75)))
        )
        initial_price = (
            state.initial_price
            if state.initial_price > 0
            else (product.initial_price if product is not None else reference_ask)
        )

        defect_discount = min(
            0.45,
            max((defect.fair_discount_ratio for defect in state.detected_defects), default=0.0),
        )

        if defect_discount > 0.0:
            defect_adjusted = int(round(initial_price * (1.0 - defect_discount)))
            fair_reference = max(seller_min, min(reference_ask, defect_adjusted))
            lowball_threshold = min(
                int(round(fair_reference * 0.78)),
                int(round(seller_min * 0.88)),
            )
            reasonable_threshold = max(seller_min, int(round(fair_reference * 0.90)))
        else:
            fair_reference = max(seller_min, reference_ask)
            lowball_threshold = min(
                int(round(fair_reference * 0.72)),
                int(round(seller_min * 0.94)),
            )
            reasonable_threshold = max(seller_min, int(round(fair_reference * 0.80)))

        if offer < lowball_threshold:
            return ScoringEventType.LOWBALL_OFFER
        if offer >= reasonable_threshold:
            return ScoringEventType.REASONABLE_OFFER
        return None
