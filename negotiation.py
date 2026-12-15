"""Pazarlık doğrulama, güvenlik sınırları ve fiyat yakınsama sistemi."""

from __future__ import annotations

import math
from typing import Any, Optional

from models import AgentAction, AgentDecision, GameState

_BUYER_ALLOWED_ACTIONS = frozenset(
    {
        AgentAction.MAKE_OFFER,
        AgentAction.COUNTER_OFFER,
        AgentAction.ACCEPT,
        AgentAction.PERSUADE,
        AgentAction.WALK_AWAY,
    }
)

_SELLER_ALLOWED_ACTIONS = frozenset(
    {
        AgentAction.COUNTER_OFFER,
        AgentAction.ACCEPT,
        AgentAction.REJECT,
        AgentAction.WALK_AWAY,
    }
)


def _coerce_action(action: Any) -> tuple[Optional[AgentAction], bool]:
    if isinstance(action, AgentAction):
        return action, False
    if isinstance(action, str):
        normalized = action.strip().lower()
        try:
            return AgentAction(normalized), True
        except ValueError:
            return None, True
    return None, True


def _coerce_price(price: Any) -> tuple[Optional[int], bool]:
    if price is None:
        return None, False
    if isinstance(price, bool):
        return None, True
    if isinstance(price, int):
        return price, False
    if isinstance(price, float):
        if math.isnan(price) or math.isinf(price):
            return None, True
        return int(round(price)), True
    if isinstance(price, str):
        stripped = price.strip()
        if not stripped:
            return None, True
        try:
            numeric = float(stripped)
        except ValueError:
            return None, True
        if math.isnan(numeric) or math.isinf(numeric):
            return None, True
        return int(round(numeric)), True
    return None, True


def _safe_buyer_fallback_price(state: GameState, budget: int) -> int:
    if budget <= 0:
        return 0
    if state.buyer_offer is not None and 1 <= state.buyer_offer <= budget:
        return int(state.buyer_offer)
    if state.product is not None:
        return max(1, min(budget, int(state.product.buyer_target_price)))
    reference = state.seller_offer if state.seller_offer > 0 else state.initial_price
    if reference > 0:
        return max(1, min(budget, int(round(reference * 0.80))))
    return budget


class NegotiationSystem:
    """Alıcı/satıcı kararlarını bütçe ve taban fiyat kurallarına göre doğrular."""

    def validate_buyer_decision(
        self,
        decision: AgentDecision,
        state: GameState,
    ) -> tuple[AgentDecision, bool]:
        """Alıcı kararını bütçe ve geçerli aksiyon kurallarına göre düzeltir."""
        was_corrected = decision.agent != "buyer"
        budget = max(0, int(state.buyer_budget))

        action, action_coerced = _coerce_action(decision.action)
        if action_coerced:
            was_corrected = True

        if action is None or action not in _BUYER_ALLOWED_ACTIONS:
            action = (
                AgentAction.MAKE_OFFER
                if state.buyer_offer is None
                else AgentAction.COUNTER_OFFER
            )
            was_corrected = True

        parsed_price, price_coerced = _coerce_price(decision.price)
        if price_coerced:
            was_corrected = True

        reason = decision.reason
        final_price: Optional[int]

        if action == AgentAction.WALK_AWAY:
            if parsed_price is not None:
                was_corrected = True
            final_price = None

        elif budget <= 0:
            action = AgentAction.WALK_AWAY
            final_price = None
            was_corrected = True
            reason = f"{reason} [Bütçe tükendiği için pazarlıktan çekilindi]".strip()

        elif action == AgentAction.PERSUADE:
            if parsed_price is None:
                final_price = None
            elif parsed_price <= 0:
                final_price = None
                was_corrected = True
            elif parsed_price > budget:
                final_price = budget
                was_corrected = True
            else:
                final_price = parsed_price

        elif action == AgentAction.ACCEPT:
            accept_target = (
                int(state.seller_offer)
                if state.seller_offer > 0
                else (parsed_price if parsed_price is not None and parsed_price > 0 else 0)
            )
            if accept_target <= 0:
                action = (
                    AgentAction.MAKE_OFFER
                    if state.buyer_offer is None
                    else AgentAction.COUNTER_OFFER
                )
                final_price = _safe_buyer_fallback_price(state, budget)
                was_corrected = True
                reason = f"{reason} [Geçerli satıcı fiyatı olmadığı için güvenli teklife dönüldü]".strip()
            elif accept_target > budget:
                action = AgentAction.COUNTER_OFFER
                final_price = budget
                was_corrected = True
                reason = (
                    f"{reason} [Satıcı teklifi bütçeyi ({budget} TL) aştığı için "
                    f"maksimum bütçe ile karşı teklife çevrildi]"
                ).strip()
            else:
                final_price = accept_target
                if parsed_price is not None and parsed_price != accept_target:
                    was_corrected = True

        else:
            # MAKE_OFFER veya COUNTER_OFFER
            if parsed_price is None or parsed_price <= 0:
                final_price = _safe_buyer_fallback_price(state, budget)
                was_corrected = True
            elif parsed_price > budget:
                final_price = budget
                was_corrected = True
            else:
                final_price = parsed_price

        safe_decision = AgentDecision(
            agent="buyer",
            action=action,
            price=final_price,
            strategy=decision.strategy,
            reason=reason,
            message=decision.message,
            metadata=dict(decision.metadata),
        )
        return safe_decision, was_corrected

    def validate_seller_decision(
        self,
        decision: AgentDecision,
        state: GameState,
        buyer_decision: AgentDecision,
    ) -> tuple[AgentDecision, bool]:
        """Satıcı kararını taban fiyat ve fiyat artırmama kurallarına göre düzeltir."""
        was_corrected = decision.agent != "seller"
        product = state.product

        if product is not None:
            seller_min = max(1, int(product.seller_min_price))
        else:
            reference = state.initial_price if state.initial_price > 0 else state.seller_offer
            seller_min = max(1, int(round(reference * 0.75))) if reference > 0 else 1

        has_existing_ask = state.seller_offer > 0
        if has_existing_ask:
            current_ask = max(seller_min, int(state.seller_offer))
        else:
            init_ref = (
                state.initial_price
                if state.initial_price > 0
                else (product.initial_price if product is not None else seller_min)
            )
            current_ask = max(seller_min, int(init_ref))

        action, action_coerced = _coerce_action(decision.action)
        if action_coerced:
            was_corrected = True

        if action == AgentAction.MAKE_OFFER:
            action = AgentAction.COUNTER_OFFER
            was_corrected = True
        elif action is None or action not in _SELLER_ALLOWED_ACTIONS:
            action = AgentAction.COUNTER_OFFER
            was_corrected = True

        parsed_price, price_coerced = _coerce_price(decision.price)
        if price_coerced:
            was_corrected = True

        reason = decision.reason
        final_price: Optional[int]

        if action == AgentAction.WALK_AWAY:
            if parsed_price is not None:
                was_corrected = True
            final_price = None

        elif action == AgentAction.REJECT:
            if parsed_price is None:
                final_price = current_ask
            elif parsed_price < seller_min or (has_existing_ask and parsed_price > current_ask):
                final_price = current_ask
                was_corrected = True
            else:
                final_price = parsed_price

        elif action == AgentAction.ACCEPT:
            budget = max(0, int(state.buyer_budget))
            buyer_price: Optional[int] = None
            if buyer_decision.action not in (AgentAction.WALK_AWAY, AgentAction.REJECT):
                if (
                    buyer_decision.action
                    in (
                        AgentAction.MAKE_OFFER,
                        AgentAction.COUNTER_OFFER,
                        AgentAction.PERSUADE,
                        AgentAction.ACCEPT,
                    )
                    and buyer_decision.price is not None
                ):
                    coerced_bp, _ = _coerce_price(buyer_decision.price)
                    buyer_price = coerced_bp
                if buyer_price is None and state.buyer_offer is not None:
                    buyer_price = int(state.buyer_offer)
                if buyer_price is None:
                    buyer_price = parsed_price

            if buyer_price is None or buyer_price <= 0:
                action = AgentAction.COUNTER_OFFER
                final_price = current_ask
                was_corrected = True
                reason = f"{reason} [Kabul edilecek geçerli alıcı teklifi bulunamadı]".strip()
            elif buyer_price < seller_min:
                action = AgentAction.COUNTER_OFFER
                final_price = seller_min
                was_corrected = True
                reason = (
                    f"{reason} [Alıcı teklifi taban fiyatın ({seller_min} TL) altında "
                    f"olduğu için güvenli karşı teklife çevrildi]"
                ).strip()
            else:
                agreed_price = min(buyer_price, current_ask)
                if agreed_price > budget:
                    action = AgentAction.COUNTER_OFFER
                    final_price = current_ask
                    was_corrected = True
                    reason = (
                        f"{reason} [Anlaşma fiyatı alıcı bütçesini ({budget} TL) aştığı "
                        f"için güvenli karşı teklife çevrildi]"
                    ).strip()
                else:
                    final_price = agreed_price
                    if buyer_price > current_ask:
                        reason = (
                            f"{reason} [Anlaşma fiyatı satıcının güncel teklifi "
                            f"({current_ask} TL) ile sınırlandı]"
                        ).strip()
                        if parsed_price is None or parsed_price != agreed_price:
                            was_corrected = True
                    elif parsed_price is not None and parsed_price != agreed_price:
                        was_corrected = True

        else:
            # COUNTER_OFFER
            if parsed_price is None or parsed_price <= 0:
                final_price = current_ask
                was_corrected = True
            else:
                clamped = parsed_price
                if clamped < seller_min:
                    clamped = seller_min
                    was_corrected = True
                if has_existing_ask and clamped > current_ask:
                    clamped = current_ask
                    was_corrected = True
                final_price = clamped

        safe_decision = AgentDecision(
            agent="seller",
            action=action,
            price=final_price,
            strategy=decision.strategy,
            reason=reason,
            message=decision.message,
            metadata=dict(decision.metadata),
        )
        return safe_decision, was_corrected

    def check_convergence(
        self,
        buyer_offer: Optional[int],
        seller_offer: int,
        min_price: int,
        max_budget: int,
    ) -> Optional[int]:
        """Alıcı ve satıcı teklifleri geçerli aralıkta kesişirse uzlaşı fiyatını döndürür."""
        if buyer_offer is None:
            return None
        if buyer_offer <= 0 or seller_offer <= 0:
            return None
        if buyer_offer < seller_offer:
            return None
        if min_price > max_budget:
            return None

        deal_price = min(buyer_offer, seller_offer)
        if deal_price < min_price or deal_price > max_budget:
            return None
        return deal_price
