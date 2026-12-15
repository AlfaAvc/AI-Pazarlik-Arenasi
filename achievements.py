"""Oyuncu ünvanı belirleme ve gerçek oyun verilerine dayalı başarım rozetleri."""

from __future__ import annotations

from models import (
    Achievement,
    AgentAction,
    Difficulty,
    EndingType,
    GameState,
    InspectionType,
    PlayerIntervention,
)


def determine_title(state: GameState, savings_pct: float) -> str:
    """Gerçek GameState istatistiklerinden 6 ünvandan en uygun olanını seçer."""
    ending_type = state.ending_type
    remaining_ratio = (
        state.buyer_budget / state.initial_budget
        if state.initial_budget > 0
        else 0.0
    )

    if ending_type in (EndingType.HIDDEN_DEFECT, EndingType.IMPATIENT_PURCHASE) or (
        state.purchased
        and state.inspection_status == InspectionType.NONE
        and savings_pct < 12.0
    ):
        return "Risky Shopper"

    if ending_type in (EndingType.NEGOTIATION_CRISIS, EndingType.NO_AGREEMENT) or (
        state.purchased and savings_pct < 5.0
    ):
        return "Poor Negotiator"

    if (
        state.purchased
        and ending_type
        in (EndingType.PERFECT_BARGAIN, EndingType.SMART_SHOPPING, EndingType.WIN_WIN)
        and savings_pct >= 15.0
        and state.buyer_patience >= 45
    ):
        return "Negotiation Master"

    if ending_type == EndingType.SMART_SHOPPING or (
        bool(state.detected_defects) and state.purchased and savings_pct >= 10.0
    ):
        return "Smart Buyer"

    if state.purchased and (remaining_ratio >= 0.14 or savings_pct >= 12.0):
        return "Budget Protector"

    if (
        state.negotiation_round >= 4
        and state.buyer_patience >= 55
        and state.seller_trust >= 50
    ):
        return "Patient Trader"

    # Satın alma gerçekleşmiş ve kötü bir sonla (gizli kusur, sabırsız alım, kriz
    # veya anlaşmasızlık) bitmemişse oyuncu >= %5 tasarrufla bütçe sınırında
    # makul bir uzlaşma sağlamıştır; olumsuz "Poor Negotiator" yerine
    # "Budget Protector" varsayılan ünvanı atanır.
    if state.purchased and ending_type not in (
        EndingType.HIDDEN_DEFECT,
        EndingType.IMPATIENT_PURCHASE,
        EndingType.NEGOTIATION_CRISIS,
        EndingType.NO_AGREEMENT,
    ):
        return "Budget Protector"

    return "Poor Negotiator"


def evaluate_achievements(state: GameState, savings_pct: float) -> list[Achievement]:
    """Yalnızca gerçekleşmiş istatistik ve oyun olaylarına göre başarım rozetleri üretir."""
    badges: list[Achievement] = []
    remaining_ratio = (
        state.buyer_budget / state.initial_budget
        if state.initial_budget > 0
        else 0.0
    )

    if state.purchased and state.final_price is not None:
        badges.append(
            Achievement(
                id="first_deal",
                title="Anlaşma Sağlandı",
                description="Satıcıyla ortak bir fiyatta uzlaşarak satın almayı tamamladınız.",
                icon="🤝",
                tier="bronze",
            )
        )

    if state.purchased and savings_pct >= 12.0:
        badges.append(
            Achievement(
                id="bargain_hunter",
                title="İndirim Avcısı",
                description=f"Liste fiyatından %{savings_pct:.1f} oranında tasarruf elde ettiniz.",
                icon="💸",
                tier="silver",
            )
        )

    if state.purchased and (
        savings_pct >= 20.0 or state.ending_type == EndingType.PERFECT_BARGAIN
    ):
        badges.append(
            Achievement(
                id="master_bargain",
                title="Altın Pazarlık",
                description="Yüksek indirim oranıyla pazarlığı zirvede tamamladınız.",
                icon="🏆",
                tier="gold",
            )
        )

    if state.inspection_status == InspectionType.DETAILED:
        badges.append(
            Achievement(
                id="thorough_inspector",
                title="Titiz Denetçi",
                description="Satın alma öncesi detaylı inceleme yaparak riskleri görünür kıldınız.",
                icon="🔎",
                tier="bronze",
            )
        )

    if state.detected_defects:
        defect_names = ", ".join(defect.name for defect in state.detected_defects)
        badges.append(
            Achievement(
                id="defect_detective",
                title="Kusur Dedektifi",
                description=f"Üründeki kusuru ({defect_names}) tespit ederek pazarlık gücünüzü artırdınız.",
                icon="🕵️",
                tier="gold",
            )
        )

    if state.purchased and state.initial_budget > 0 and remaining_ratio >= 0.15:
        badges.append(
            Achievement(
                id="budget_guardian",
                title="Bütçe Koruyucu",
                description=f"Satın alma sonrasında başlangıç bütçenizin %{remaining_ratio * 100:.0f} kadarını korudunuz.",
                icon="🛡️",
                tier="silver",
            )
        )

    if state.seller_trust >= 70 and state.negotiation_round >= 2:
        badges.append(
            Achievement(
                id="trust_builder",
                title="Güven Köprüsü",
                description=f"Pazarlık sonunda satıcı güvenini {state.seller_trust}/100 seviyesinde tuttunuz.",
                icon="✨",
                tier="silver",
            )
        )

    if state.negotiation_round >= 4 and state.buyer_patience >= 60:
        badges.append(
            Achievement(
                id="patience_keeper",
                title="Sabır Ustası",
                description=f"{state.negotiation_round} tur boyunca sabrınızı ({state.buyer_patience}/100) korudunuz.",
                icon="⏳",
                tier="silver",
            )
        )

    used_persuade = (
        PlayerIntervention.PERSUADE_SELLER in state.applied_interventions
        or any(
            turn.player_intervention == PlayerIntervention.PERSUADE_SELLER
            or turn.buyer_decision.action == AgentAction.PERSUADE
            for turn in state.turn_history
        )
    )
    if used_persuade and (state.purchased or state.seller_trust >= 55):
        badges.append(
            Achievement(
                id="persuasion_pro",
                title="İkna Uzmanı",
                description="İkna hamlelerini etkili kullanarak satıcıyla yapıcı zemin oluşturdunuz.",
                icon="💬",
                tier="silver",
            )
        )

    if (
        not state.purchased
        and state.detected_defects
        and (state.ending_type == EndingType.SMART_SHOPPING or state.walked_away)
    ):
        badges.append(
            Achievement(
                id="smart_walkaway",
                title="Akıllı Çekilme",
                description="Kusurlu veya pahalı üründe masadan kalkmayı bilerek kendinizi korudunuz.",
                icon="🧠",
                tier="gold",
            )
        )

    if (
        state.difficulty == Difficulty.HARD
        and state.purchased
        and state.ending_type
        in (EndingType.PERFECT_BARGAIN, EndingType.SMART_SHOPPING, EndingType.WIN_WIN)
    ):
        badges.append(
            Achievement(
                id="hard_mode_victor",
                title="Zor Mod Galibi",
                description="Zor seviye pazarlık koşullarında başarılı bir anlaşmaya imza attınız.",
                icon="👑",
                tier="gold",
            )
        )

    if (
        state.ending_type == EndingType.WIN_WIN
        and state.seller_trust >= 65
        and state.buyer_patience >= 50
    ):
        badges.append(
            Achievement(
                id="clean_win_win",
                title="Kazan-Kazan Dengesi",
                description="Hem fiyatı düşürdünüz hem de yüksek güven ortamında el sıkıştınız.",
                icon="⚖️",
                tier="gold",
            )
        )

    return badges
