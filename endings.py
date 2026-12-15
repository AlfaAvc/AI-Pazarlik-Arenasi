"""Oyun sonu değerlendirme kuralları ve sonlanma meta verileri."""

from __future__ import annotations

from typing import Optional

from models import DefectSeverity, EndingType, GameState

_ENDING_METADATA: dict[EndingType, dict[str, str]] = {
    EndingType.PERFECT_BARGAIN: {
        "title": "Mükemmel Pazarlık",
        "subtitle": "Kusursuz ürün, hedef fiyatın altında kapanış",
        "description": (
            "Ürünün kusursuz olduğunu doğrulayıp satıcıyla dengeli bir pazarlık "
            "yürüterek hedef fiyatında veya daha altında harika bir anlaşmaya ulaştın."
        ),
        "color": "#10B981",
        "badge": "USTA PAZARLIKÇI",
    },
    EndingType.WIN_WIN: {
        "title": "Kazan-Kazan Anlaşması",
        "subtitle": "İki taraf için de makul ve sürdürülebilir uzlaşı",
        "description": (
            "Karşılıklı güveni koruyarak hem satıcının taban sınırına saygı duyan "
            "hem de bütçeni koruyan dengeli bir fiyat üzerinde el sıkıştınız."
        ),
        "color": "#3B82F6",
        "badge": "KAZAN-KAZAN",
    },
    EndingType.IMPATIENT_PURCHASE: {
        "title": "Sabırsız Satın Alma",
        "subtitle": "Hiç karşı teklif vermeden hızlı kapanış",
        "description": (
            "Pazarlık masasında tek bir fiyat teklifi bile sunmadan satıcının "
            "ilk veya mevcut fiyatını hemen kabul ederek önemli indirim fırsatını kaçırdın."
        ),
        "color": "#F59E0B",
        "badge": "ACELE KARAR",
    },
    EndingType.HIDDEN_DEFECT: {
        "title": "Gizli Kusur Tuzağı",
        "subtitle": "Tespit edilmemiş arızalı ürün satın alındı",
        "description": (
            "Ürünü yeterli derinlikte incelemeden satın aldın ve teslimat sonrası "
            "önceden fark edilmemiş gerçek bir donanım/kozmetik kusur ortaya çıktı."
        ),
        "color": "#EF4444",
        "badge": "GİZLİ KUSUR",
    },
    EndingType.NEGOTIATION_CRISIS: {
        "title": "Pazarlık Krizi",
        "subtitle": "Alıcı sabrı tükendi ve görüşme çöktü",
        "description": (
            "Uzayan gerilim, sert çıkışlar veya sonuçsuz turlar alıcının sabrını "
            "sıfıra indirdi; pazarlık masası anlaşma sağlanamadan dağıldı."
        ),
        "color": "#DC2626",
        "badge": "PAZARLIK KRİZİ",
    },
    EndingType.NO_AGREEMENT: {
        "title": "Anlaşma Sağlanamadı",
        "subtitle": "Taraflar ortak fiyatta buluşamadan masa kapandı",
        "description": (
            "Tur limiti doldu ya da taraflardan biri masadan kalkmayı seçti; "
            "bütçe korunsa da bu turda satın alma gerçekleşmedi."
        ),
        "color": "#64748B",
        "badge": "ANLAŞMA YOK",
    },
    EndingType.SMART_SHOPPING: {
        "title": "Akıllı Alışveriş",
        "subtitle": "Kusur kanıtına dayalı bilinçli hamle",
        "description": (
            "Üründeki gerçek kusuru başarıyla tespit ettin; ya kusura uygun adil "
            "indirimli fiyattan aldın ya da aşırı yüksek fiyat karşısında masadan akıllıca kalktın."
        ),
        "color": "#14B8A6",
        "badge": "AKILLI SEÇİM",
    },
}


class EndingManager:
    """Tek geçişli katı öncelik sırasıyla 7 oyun sonunu değerlendirir."""

    def evaluate(self, state: GameState) -> Optional[EndingType]:
        """Mevcut oyun durumuna göre sonlanma türünü döndürür; oyun sürüyorsa None."""
        product = state.product
        initial_price = (
            state.initial_price
            if state.initial_price > 0
            else (product.initial_price if product is not None else 0)
        )

        if state.purchased:
            final_price = (
                state.final_price
                if state.final_price is not None
                else (state.current_price if state.current_price > 0 else state.seller_offer)
            )

            actual_defect = product.actual_defect if product is not None else None
            defect_detected = (
                actual_defect is not None
                and any(d.code == actual_defect.code for d in state.detected_defects)
            )

            # 1. HIDDEN_DEFECT: gerçek kusur var VE tespit edilmemiş
            if actual_defect is not None and not defect_detected:
                return EndingType.HIDDEN_DEFECT

            # 2. IMPATIENT_PURCHASE: alıcı hiç teklif vermeden aldıysa
            if state.buyer_offers_count == 0:
                return EndingType.IMPATIENT_PURCHASE

            # 3. PERFECT_BARGAIN: kusursuz ürün ve hedef fiyatta/altında kapanış
            if (
                product is not None
                and actual_defect is None
                and final_price <= product.buyer_target_price
            ):
                return EndingType.PERFECT_BARGAIN

            # 4. SMART_SHOPPING: tespit edilen kusura göre adil indirimli fiyattan alış
            if product is not None and actual_defect is not None and defect_detected:
                fair_ceiling = int(
                    round(initial_price * (1.0 - actual_defect.fair_discount_ratio))
                )
                if final_price <= fair_ceiling:
                    return EndingType.SMART_SHOPPING

            # 5. WIN_WIN: diğer tüm başarılı satın almalar
            return EndingType.WIN_WIN

        # Satın alma gerçekleşmemişse:
        # 1. NEGOTIATION_CRISIS
        if state.buyer_patience <= 0:
            return EndingType.NEGOTIATION_CRISIS

        # 2. SMART_SHOPPING (kusurlu/aşırı pahalı üründen bilinçli çekilme)
        if state.walked_away and state.detected_defects:
            max_discount = max(d.fair_discount_ratio for d in state.detected_defects)
            fair_ceiling = int(round(initial_price * (1.0 - max_discount)))
            has_serious_defect = any(
                d.severity in (DefectSeverity.MEDIUM, DefectSeverity.HIGH)
                for d in state.detected_defects
            )
            if has_serious_defect or state.seller_offer > fair_ceiling:
                return EndingType.SMART_SHOPPING

        # 3. NO_AGREEMENT
        if (
            state.negotiation_round >= state.max_rounds
            or state.walked_away
            or state.seller_walked_away
        ):
            return EndingType.NO_AGREEMENT

        # 4. Oyun devam ediyor
        return None

    def get_ending_metadata(self, ending: EndingType) -> dict[str, str]:
        """Verilen sonlanma türü için Türkçe başlık, açıklama, renk ve rozet döndürür."""
        if ending not in _ENDING_METADATA:
            raise ValueError(f"Bilinmeyen sonlanma türü: {ending!r}")
        return dict(_ENDING_METADATA[ending])
