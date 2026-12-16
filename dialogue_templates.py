"""Doğal Türkçe pazarlık diyalogları ve analitik gerekçe şablonları."""

from __future__ import annotations

import random
from typing import Optional, Sequence

from models import (
    AgentAction,
    BuyerStrategy,
    Defect,
    DefectSeverity,
    PlayerIntervention,
    SellerPersonality,
)


def format_tl(amount: Optional[int]) -> str:
    """Fiyatı Türkçe binlik ayraçlı TL biçiminde formatlar."""
    if amount is None:
        return "-"
    return f"{amount:,}".replace(",", ".") + " TL"


def _coerce_strategy(strategy: BuyerStrategy | str) -> BuyerStrategy:
    if isinstance(strategy, BuyerStrategy):
        return strategy
    try:
        return BuyerStrategy(strategy)
    except ValueError:
        return BuyerStrategy.BALANCED


def _coerce_personality(personality: SellerPersonality | str) -> SellerPersonality:
    if isinstance(personality, SellerPersonality):
        return personality
    try:
        return SellerPersonality(personality)
    except ValueError:
        return SellerPersonality.PROFESSIONAL


def _pick(rng: random.Random, options: Sequence[str]) -> str:
    if len(options) == 1:
        return options[0]
    return options[rng.randrange(len(options))]


def _format_defects_text(defects: Sequence[Defect]) -> str:
    if not defects:
        return ""
    parts = [f"{d.name} ({d.severity.display_name.lower()} seviye)" for d in defects]
    return ", ".join(parts)


def _defect_severity_label(defects: Sequence[Defect]) -> str:
    if not defects:
        return "yok"
    severities = {d.severity for d in defects}
    if DefectSeverity.HIGH in severities:
        return "yüksek"
    if DefectSeverity.MEDIUM in severities:
        return "orta"
    return "düşük"


def render_buyer_dialogue(
    action: AgentAction,
    strategy: BuyerStrategy | str,
    *,
    product_name: str = "ürün",
    round_number: int = 1,
    max_rounds: int = 10,
    price: Optional[int] = None,
    target_price: Optional[int] = None,
    effective_target: Optional[int] = None,
    seller_price: Optional[int] = None,
    buyer_budget: Optional[int] = None,
    detected_defects: Sequence[Defect] = (),
    seller_trust: int = 50,
    buyer_patience: int = 100,
    seller_personality: Optional[SellerPersonality] = None,
    player_intervention: Optional[PlayerIntervention] = None,
    fair_defect_ceiling: Optional[int] = None,
    at_budget_limit: bool = False,
    defect_walkaway: bool = False,
    patience_walkaway: bool = False,
    tft_mode: str = "",
    rng: Optional[random.Random] = None,
    seed: Optional[int] = None,
    extra_note: str = "",
) -> tuple[str, str]:
    """Alıcı için doğal Türkçe sohbet mesajı ve analitik karar gerekçesi üretir."""
    active_rng = rng if rng is not None else random.Random(seed if seed is not None else round_number)
    strat = _coerce_strategy(strategy)
    price_str = format_tl(price)
    seller_str = format_tl(seller_price)
    eff_target = effective_target if effective_target is not None else target_price
    eff_target_str = format_tl(eff_target)
    budget_str = format_tl(buyer_budget)
    defect_names = _format_defects_text(detected_defects)

    # 1) Doğal Türkçe diyalog üretimi
    if action == AgentAction.WALK_AWAY:
        if defect_walkaway and defect_names:
            message = _pick(
                active_rng,
                (
                    f"{product_name} üzerinde {defect_names} tespit edildi ancak istediğiniz {seller_str} fiyatı bu durumu hiç yansıtmıyor. Risk almak istemiyorum, pazarlıktan çekiliyorum.",
                    f"Tespit edilen {defect_names} kusuruna rağmen fiyatınız makul seviyeye inmedi. Bu şartlarda anlaşmamız mümkün değil, teşekkürler.",
                    f"Üründeki {defect_names} dikkate alınmadığı için {seller_str} benim için adil değil. Görüşmeyi burada sonlandırıyorum.",
                ),
            )
        elif patience_walkaway or buyer_patience <= 25:
            message = _pick(
                active_rng,
                (
                    f"Bu kadar turdur ortak bir noktaya gelemedik ve artık sabrım tükendi. {seller_str} seviyesinden devam edemem, ayrılıyorum.",
                    f"Görüşme çok uzadı ancak beklediğim esnekliği göremedim. Pazarlığı sonlandırıyorum, iyi günler.",
                    f"Teklifler arasında kapanmayacak bir fark kaldı, daha fazla vakit kaybetmek istemiyorum. Pazarlıktan çekiliyorum.",
                ),
            )
        else:
            message = _pick(
                active_rng,
                (
                    f"{product_name} için bu koşullar bütçem ve hedefimle örtüşmüyor. Şimdilik pazarlıktan çekiliyorum, iyi satışlar.",
                    f"Fiyat beklentimin üzerinde kaldı, anlaşamayacağımız görülüyor. Teşekkür eder, iyi günler dilerim.",
                    f"Bu şartlarda alım yapmam mantıklı değil. Görüşmeyi sonlandırıyorum.",
                ),
            )

    elif action == AgentAction.ACCEPT:
        if player_intervention == PlayerIntervention.ACCEPT_CURRENT:
            message = _pick(
                active_rng,
                (
                    f"Tamamdır, {price_str} üzerinden mevcut teklifinizi kabul ediyorum. Hayırlı olsun!",
                    f"Uzlaşalım, {price_str} benim için uygundur. Satın almayı onaylıyorum.",
                ),
            )
        elif detected_defects:
            message = _pick(
                active_rng,
                (
                    f"Tespit edilen {defect_names} durumunu da dengeleyen {price_str} seviyesi adil görünüyor. Teklifinizi kabul ediyorum!",
                    f"Kusur payı düşüldükten sonra {price_str} makul bir nokta oldu. Anlaştık, hayırlı olsun.",
                ),
            )
        elif strat == BuyerStrategy.AGGRESSIVE:
            message = _pick(
                active_rng,
                (
                    f"Sonunda mantıklı bir fiyata geldik. {price_str} üzerinden el sıkışalım!",
                    f"İstediğim bölgeye indiğiniz için kabul ediyorum: {price_str} ile alıyorum.",
                ),
            )
        elif strat == BuyerStrategy.PATIENT:
            message = _pick(
                active_rng,
                (
                    f"Sabırlı görüşmemizin sonunda güzel bir noktada buluştuk. {price_str} teklifinizi kabul ediyorum.",
                    f"Acele etmeden doğru fiyatı bulduk. {price_str} benim için tamam, hayırlı olsun.",
                ),
            )
        elif strat == BuyerStrategy.PERSUASIVE:
            message = _pick(
                active_rng,
                (
                    f"Anlayışınız ve yapıcı yaklaşımınız için teşekkürler. {price_str} üzerinden anlaştık!",
                    f"İki tarafı da memnun eden {price_str} fiyatını kabul ediyorum, hayırlı olsun.",
                ),
            )
        elif strat == BuyerStrategy.TIT_FOR_TAT:
            message = _pick(
                active_rng,
                (
                    f"Yapıcı tutumunuza aynı şekilde karşılık veriyorum; {price_str} üzerinden anlaştık!",
                    f"Karşılıklı adımlarımız sonucu {price_str} makul bir denge oldu. Teklifinizi kabul ediyorum!",
                ),
            )
        else:
            message = _pick(
                active_rng,
                (
                    f"Ortak noktada buluştuk! {price_str} teklifinizi kabul ediyorum.",
                    f"{product_name} için {price_str} adil bir anlaşma oldu. Kabul ediyorum!",
                ),
            )

    elif action == AgentAction.PERSUADE:
        if strat == BuyerStrategy.TIT_FOR_TAT:
            base_msg = _pick(
                active_rng,
                (
                    f"Yaptığınız makul indirimi takdir ediyorum; aynı yapıcı tavırla teklifimi {price_str} seviyesine çıkardım.",
                    f"İndirim adımınıza olumlu karşılık veriyorum; ortak noktaya yaklaşmak için {price_str} teklif ediyorum.",
                    f"Samimi esnekliğinize karşılık olarak ben de önemli bir adım atıp {price_str} öneriyorum.",
                ),
            )
        elif round_number == 1:
            base_msg = _pick(
                active_rng,
                (
                    f"Merhaba, {product_name} ile gerçekten ilgileniyorum. Nakit ve hızlı bir teslimat için {price_str} teklifimi değerlendirmenizi rica ederim.",
                    f"İyi günler, ürünü sorunsuz ve hızlı şekilde devralmaya hazırım. İlk adım olarak karşılıklı makul {price_str} fiyatını önerebilir miyim?",
                    f"Ürünü beğendim, pazarlığı yormadan iki taraf için de adil bir zeminde {price_str} ile başlamak isterim.",
                ),
            )
        elif seller_trust >= 65:
            base_msg = _pick(
                active_rng,
                (
                    f"Aramızdaki yapıcı iletişime güvenerek teklifimi {price_str} seviyesine çıkardım. Bugün hızlıca el sıkışabiliriz.",
                    f"Samimi yaklaşımınız için teşekkürler. Sizi de zorlamayacak şekilde {price_str} öneriyorum, gelin burada anlaşalım.",
                    f"Niyetim uzun süre oyalamak değil; nakit ödemeyle hemen teslim almak üzere {price_str} teklif ediyorum.",
                ),
            )
        else:
            base_msg = _pick(
                active_rng,
                (
                    f"Piyasa koşullarını ve ürünün güncel değerini düşündüğümüzde {price_str} gerçekten dengeli bir rakam. Gelin bu seviyede uzlaşalım.",
                    f"Hem sizin emeğinizi hem kendi bütçemi koruyarak {price_str} seviyesine çıktım. Olumlu bakacağınızı umuyorum.",
                    f"İkimiz için de temiz ve hızlı bir kapanış olması adına {price_str} teklifimi samimiyetle paylaşıyorum.",
                ),
            )

        modifiers: list[str] = []
        if defect_names:
            modifiers.append(
                f"Özellikle tespit edilen {defect_names} masrafını da hesaba katınca bu rakam daha gerçekçi kalıyor."
            )
        if at_budget_limit:
            modifiers.append(
                f"Ayrıca bütçemin son sınırı olan {price_str} noktasına kadar esnedim, daha yukarı çıkmam imkânsız."
            )
        message = " ".join([base_msg, *modifiers]).strip()

    else:
        # MAKE_OFFER veya COUNTER_OFFER
        is_opening = action == AgentAction.MAKE_OFFER
        if strat == BuyerStrategy.AGGRESSIVE:
            if is_opening:
                base_msg = _pick(
                    active_rng,
                    (
                        f"{product_name} için piyasa alternatifleri oldukça fazla. Açılış teklifim net {price_str}.",
                        f"İstenen {seller_str} fiyatı piyasanın epey üzerinde. Benim başlangıç teklifim {price_str}.",
                        f"Gerçekçi konuşalım, bu ürüne verebileceğim başlangıç rakamı {price_str}.",
                    ),
                )
            else:
                base_msg = _pick(
                    active_rng,
                    (
                        f"Başka ilanları da takip ediyorum, {seller_str} hâlâ yüksek. En fazla {price_str} verebilirim.",
                        f"Daha ciddi bir indirim bekliyorum. Teklifimi {price_str} olarak güncelledim ama fazla vaktim yok.",
                        f"Piyasa bu seviyedeyken {seller_str} mantıklı değil; yeni teklifim {price_str}.",
                    ),
                )
        elif strat == BuyerStrategy.PATIENT:
            if is_opening:
                base_msg = _pick(
                    active_rng,
                    (
                        f"Merhaba, acelem yok ama {product_name} ilgimi çekti. Açılış olarak {price_str} teklif edebilirim.",
                        f"İyi günler, ürünü inceledikten sonra başlangıç için {price_str} düşündüm. Siz ne dersiniz?",
                        f"Sakin bir pazarlık yapalım isterim; ilk teklifim {price_str}.",
                    ),
                )
            else:
                base_msg = _pick(
                    active_rng,
                    (
                        f"Acelemiz yok, adım adım ilerleyelim. Ben teklifimi {price_str} seviyesine çekiyorum.",
                        f"Karşılıklı düşünmek için vaktimiz var. Şu an için {price_str} teklif edebilirim.",
                        f"Adil bir denge bulana kadar sabırla devam edebilirim; güncel teklifim {price_str}.",
                    ),
                )
        elif strat == BuyerStrategy.TIT_FOR_TAT:
            if is_opening or tft_mode == "opening":
                base_msg = _pick(
                    active_rng,
                    (
                        f"Merhaba, {product_name} için yapıcı bir başlangıç yapıyorum: {price_str}. Pazarlıkta sizin yaklaşımınıza göre karşılık vereceğim.",
                        f"İyi günler, iyi niyetli bir açılış olarak {price_str} öneriyorum; karşılıklı esneklikle hızlıca ilerleyebiliriz.",
                    ),
                )
            elif tft_mode == "firm":
                base_msg = _pick(
                    active_rng,
                    (
                        f"Önceki turda fiyatta esneklik göstermediğiniz için ben de sert çizgiye geçiyorum; en fazla {price_str} verebilirim.",
                        f"{seller_str} seviyesinde direnç gösterdiğiniz sürece küçük adım atacağım; güncel teklifim {price_str}.",
                    ),
                )
            elif tft_mode == "cooperative":
                base_msg = _pick(
                    active_rng,
                    (
                        f"İndirim adımınıza olumlu karşılık veriyorum; ortak noktaya yaklaşmak için {price_str} teklif ediyorum.",
                        f"Esnek yaklaşımınıza karşılık ben de elimi taşın altına koyup {price_str} sunuyorum.",
                    ),
                )
            else:
                base_msg = _pick(
                    active_rng,
                    (
                        f"Önceki hamlenize orantılı bir adımla karşılık veriyorum; güncel teklifim {price_str}.",
                        f"Karşılıklı dengeyi koruyarak teklifimi {price_str} seviyesine güncelledim.",
                    ),
                )
        else:
            # BALANCED veya genel durum
            if is_opening:
                base_msg = _pick(
                    active_rng,
                    (
                        f"Merhaba, {product_name} için makul bir başlangıç yapmak istiyorum. İlk teklifim {price_str}.",
                        f"İyi günler, ürünün durumunu göz önüne alarak {price_str} ile açılış yapıyorum.",
                        f"{seller_str} üzerinden pazarlığa başlamak adına {price_str} önerebilirim.",
                    ),
                )
            else:
                base_msg = _pick(
                    active_rng,
                    (
                        f"Orta yolu bulmak adına teklifimi {price_str} seviyesine yükselttim. Sizden de benzer bir adım bekliyorum.",
                        f"Farkı kapatmak için {price_str} öneriyorum, makul bir noktaya yaklaşıyoruz.",
                        f"Güncel durumu değerlendirdim ve {price_str} teklifiyle geldim; anlaşmaya yakınız.",
                    ),
                )

        modifiers = []
        if defect_names:
            modifiers.append(
                f"Ancak tespit edilen {defect_names} kusuru nedeniyle fiyatı buna göre düşmek durumundayım."
            )
        if at_budget_limit:
            modifiers.append(
                f"Bütçe sınırım tam olarak {price_str}; bunun bir kuruş üzerine çıkamam."
            )
        elif buyer_patience <= 30 and round_number >= 2:
            modifiers.append("Süre uzuyor, lütfen son kararı netleştirelim.")
        message = " ".join([base_msg, *modifiers]).strip()

    # 2) Analitik gerekçe üretimi
    reason_parts = [
        f"Tur {round_number}/{max_rounds}",
        f"Strateji: {strat.display_name}",
        f"Sabır: {buyer_patience}/100",
        f"Güven: {seller_trust}/100",
    ]
    if strat == BuyerStrategy.TIT_FOR_TAT and tft_mode:
        tft_labels = {
            "opening": "Yapıcı Açılış",
            "cooperative": "Yapıcı Karşılık",
            "firm": "Sert Karşılık",
            "balanced": "Orantılı Karşılık",
        }
        reason_parts.append(f"Kısasa Kısas Modu: {tft_labels.get(tft_mode, tft_mode)}")
    if seller_personality is not None:
        reason_parts.append(f"Satıcı Kişiliği: {seller_personality.display_name}")

    if player_intervention is not None:
        reason_parts.append(f"Müdahale: {player_intervention.display_name}")

    if detected_defects:
        ceiling_info = f", kusur tavanı {format_tl(fair_defect_ceiling)}" if fair_defect_ceiling is not None else ""
        reason_parts.append(
            f"Kusur Etkisi ({_defect_severity_label(detected_defects)}): etkin hedef {eff_target_str}{ceiling_info}"
        )
    elif eff_target is not None:
        reason_parts.append(f"Etkin Hedef: {eff_target_str}")

    if buyer_budget is not None:
        reason_parts.append(f"Bütçe Limiti: {budget_str}")

    if action == AgentAction.WALK_AWAY:
        if defect_walkaway:
            action_summary = (
                f"Orta/yüksek seviye kusura rağmen satıcı fiyatı ({seller_str}) kusur tavanının belirgin üzerinde kaldığı için pazarlıktan çekilindi."
            )
        elif patience_walkaway:
            action_summary = (
                f"Alıcı sabrı kritik eşiğin altına düştüğü ve satıcı fiyatı ({seller_str}) etkin hedef ({eff_target_str}) üzerinde kaldığı için çekilindi."
            )
        else:
            action_summary = "Aktif strateji/müdahale doğrultusunda pazarlıktan çekilme kararı verildi."
    elif action == AgentAction.ACCEPT:
        action_summary = (
            f"Satıcı teklifi ({price_str}) bütçe limiti ({budget_str}) içinde ve kabul kriterini karşıladığı için kabul edildi."
        )
    elif at_budget_limit:
        action_summary = (
            f"Satıcı fiyatı ({seller_str}) bütçe limitini ({budget_str}) aştığı için kabul edilmedi; azami bütçe olan {price_str} teklif edildi."
        )
    elif action == AgentAction.PERSUADE:
        action_summary = (
            f"İkna odaklı yaklaşımla bütçe sınırı ({budget_str}) içinde {price_str} teklifi ve güven artırıcı mesaj sunuldu."
        )
    else:
        action_summary = (
            f"{strat.display_name} stratejisiyle {seller_str} satıcı fiyatına karşı {price_str} teklif hesaplandı."
        )

    if extra_note:
        reason_parts.append(extra_note)

    reason = f"{' | '.join(reason_parts)} — {action_summary}"
    return message, reason


def render_seller_dialogue(
    action: AgentAction,
    personality: SellerPersonality | str,
    *,
    product_name: str = "ürün",
    round_number: int = 1,
    max_rounds: int = 10,
    price: Optional[int] = None,
    min_price: Optional[int] = None,
    buyer_offer: Optional[int] = None,
    current_seller_offer: Optional[int] = None,
    buyer_budget: Optional[int] = None,
    detected_defects: Sequence[Defect] = (),
    seller_trust: int = 50,
    persuasion_active: bool = False,
    product_condition: str = "",
    lowball: bool = False,
    buyer_walked_away: bool = False,
    at_min_price: bool = False,
    cunning_mode: str = "",
    seller_intervention: Optional[PlayerIntervention] = None,
    rng: Optional[random.Random] = None,
    seed: Optional[int] = None,
    extra_note: str = "",
) -> tuple[str, str]:
    """Satıcı için doğal Türkçe sohbet mesajı ve analitik karar gerekçesi üretir."""
    active_rng = rng if rng is not None else random.Random(seed if seed is not None else round_number)
    pers = _coerce_personality(personality)
    price_str = format_tl(price)
    buyer_str = format_tl(buyer_offer)
    current_str = format_tl(current_seller_offer)
    defect_names = _format_defects_text(detected_defects)

    # 1) Doğal Türkçe diyalog üretimi
    if action == AgentAction.WALK_AWAY:
        message = _pick(
            active_rng,
            (
                "Bu şartlarda satış yapmam mümkün değil, masadan çekiliyorum. İyi günler.",
                "Beklentilerimiz çok uzak kaldı; satışı durdurup pazarlıktan çekiliyorum.",
            ),
        )

    elif action == AgentAction.ACCEPT:
        if seller_intervention == PlayerIntervention.SELLER_ACCEPT_OFFER:
            message = _pick(
                active_rng,
                (
                    f"Teklifiniz benim için uygun; {price_str} üzerinden satışı onaylıyorum, hayırlı olsun!",
                    f"Ortak noktada buluştuk, {price_str} teklifinizi kabul ediyorum. Güle güle kullanın!",
                ),
            )
        elif pers == SellerPersonality.STUBBORN:
            message = _pick(
                active_rng,
                (
                    f"Kolay kolay bu kadar inmezdim ama sözünüzde durduğunuz için {price_str} teklifinizi kabul ediyorum. Hayırlı olsun.",
                    f"Pazarlıkta oldukça direndiniz; {price_str} benim için sınır nokta ama anlaşalım. Güle güle kullanın.",
                ),
            )
        elif pers == SellerPersonality.HELPFUL:
            message = _pick(
                active_rng,
                (
                    f"Sizi geri çevirmek istemem, {price_str} teklifinizle seve seve anlaşalım. Şimdiden hayırlı olsun!",
                    f"İyi niyetli yaklaşımınız benim için değerli. {price_str} üzerinden satışı onaylıyorum!",
                ),
            )
        elif pers == SellerPersonality.CUNNING:
            message = _pick(
                active_rng,
                (
                    f"Doğrusu çok sıkı pazarlık ettiniz, beni ikna ettiniz. {price_str} üzerinden el sıkışalım!",
                    f"Normalde bu fiyata bırakmazdım ama hızlı kapanış hatırına {price_str} teklifinizi kabul ediyorum.",
                ),
            )
        else:
            message = _pick(
                active_rng,
                (
                    f"{product_name} için sunduğunuz {price_str} teklifi değerleme aralığıma uygun. Satışı onaylıyorum, hayırlı olsun.",
                    f"Makul ve net bir teklif oldu. {price_str} üzerinden anlaşmamızı tamamlayalım.",
                ),
            )

    elif action == AgentAction.REJECT:
        if buyer_walked_away:
            if pers == SellerPersonality.STUBBORN:
                message = _pick(
                    active_rng,
                    (
                        f"Karar sizin elbette, ancak {price_str} fiyatının altına inmem mümkün değildi. İyi günler.",
                        f"Bu kalitedeki ürünü {price_str} altından veremem. Nasip değilmiş, iyi günler dilerim.",
                    ),
                )
            elif pers == SellerPersonality.HELPFUL:
                message = _pick(
                    active_rng,
                    (
                        f"Ortak bir noktada buluşamamamıza üzüldüm ama {price_str} altı kurtarmıyor. Fikriniz değişirse buradayım.",
                        f"Yine de ilginiz için çok teşekkürler, {price_str} altında satış yapamıyorum. İyi günler.",
                    ),
                )
            else:
                message = _pick(
                    active_rng,
                    (
                        f"Görüşme için teşekkürler, ancak {price_str} mevcut koşullardaki son sınırımdı. İyi günler dilerim.",
                        f"Anlaşma sağlayamadık, sağlık olsun. {price_str} fiyatından aşağı inemiyorum.",
                    ),
                )
        elif seller_intervention == PlayerIntervention.SELLER_HOLD_FIRM:
            message = _pick(
                active_rng,
                (
                    f"Ürünün kondisyonu ve piyasa değeri ortada; {price_str} fiyatımı kararlılıkla koruyorum.",
                    f"{buyer_str} teklifini kabul edemem; fiyatımda esneme yapmadan {price_str} seviyesinde bekliyorum.",
                ),
            )
        elif seller_intervention == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            message = f"Ürünün donanımı, temizliği ve piyasa emsallerine bakıldığında {price_str} oldukça adil bir değer."
        elif seller_intervention == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
            message = f"Şeffaf ilerlemek isterim; cihazın durumunu tüm detaylarıyla paylaştım ve {price_str} seviyesini koruyorum."
        elif lowball:
            if pers == SellerPersonality.STUBBORN:
                message = _pick(
                    active_rng,
                    (
                        f"{buyer_str} teklifini ciddiye almam mümkün değil! Bu ürünün değeri ortada, fiyatım {price_str}.",
                        f"Kusura bakmayın ama {buyer_str} aşırı düşük bir rakam. {price_str} üzerinden konuşacaksak devam edelim.",
                    ),
                )
            else:
                message = _pick(
                    active_rng,
                    (
                        f"{buyer_str} piyasa gerçeklerinin çok altında kalıyor, bu teklifi reddetmek zorundayım. Güncel fiyatım {price_str}.",
                        f"Ürünün kondisyonuna göre {buyer_str} çok düşük bir teklif. Fiyatımı {price_str} olarak koruyorum.",
                    ),
                )
        elif at_min_price:
            message = _pick(
                active_rng,
                (
                    f"{price_str} benim için mutlak maliyet sınırı; bunun bir adım bile altına inemem.",
                    f"Zaten taban fiyatım olan {price_str} seviyesindeyim, {buyer_str} teklifini kabul edemiyorum.",
                ),
            )
        else:
            message = _pick(
                active_rng,
                (
                    f"{buyer_str} teklifinizi bu aşamada kabul edemiyorum. {price_str} üzerinden devam edebiliriz.",
                    f"Bu teklif beklentimi karşılamıyor, şimdilik {price_str} fiyatımı koruyorum.",
                ),
            )

    else:
        # COUNTER_OFFER / MAKE_OFFER
        if seller_intervention == PlayerIntervention.SELLER_OFFER_CONCESSION:
            base_msg = _pick(
                active_rng,
                (
                    f"Orta yolu bulmak adına sizin için anlamlı bir indirim yaptım; yeni fiyatım {price_str}.",
                    f"Yapıcı ilerlemek istiyorum, fiyatı ciddi biçimde düşerek {price_str} sunuyorum.",
                ),
            )
        elif seller_intervention == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            base_msg = _pick(
                active_rng,
                (
                    f"Ürünün donanımı, temizliği ve piyasa emsallerine bakıldığında {price_str} oldukça adil bir değer.",
                    f"Performans ve kondisyon avantajıyla {price_str} rakamı gerçekten hak edilen seviye.",
                ),
            )
        elif seller_intervention == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
            base_msg = _pick(
                active_rng,
                (
                    f"Şeffaf ilerlemek isterim; cihazın durumunu tüm detaylarıyla paylaştım ve bunu göz önünde bulundurarak {price_str} sunuyorum.",
                    f"Her detayı açıkça belirttim, buna göre güncellediğim dürüst fiyatım {price_str}.",
                ),
            )
        elif pers == SellerPersonality.STUBBORN:
            base_msg = _pick(
                active_rng,
                (
                    f"{product_name} temiz ve sağlam bir ürün, kolay kolay düşmem ama sizin için {price_str} diyebilirim.",
                    f"{buyer_str} beklentimin çok altında. Yine de bir jest olarak {price_str} seviyesine iniyorum.",
                    f"Değerinden ödün vermek istemiyorum; yapabileceğim en fazla indirimle fiyatım {price_str}.",
                ),
            )
        elif pers == SellerPersonality.HELPFUL:
            base_msg = _pick(
                active_rng,
                (
                    f"Sizi de yormak istemem, orta yolu bulmak adına fiyatı {price_str} seviyesine çekiyorum.",
                    f"İyi niyetinize karşılık olarak güzel bir indirim yaptım; {price_str} nasıl olur?",
                    f"Gelin ikimizin de içine sinsin, {price_str} üzerinden ilerleyelim.",
                ),
            )
        elif pers == SellerPersonality.CUNNING:
            if cunning_mode == "firm":
                base_msg = _pick(
                    active_rng,
                    (
                        f"Bu ürüne bu seviyede talep zaten var, yine de kırmamak için sadece {price_str} yapabilirim.",
                        f"Açıkçası indirim yapacak pek yerim yok; son derece dar bir marjla {price_str} sunuyorum.",
                        f"Normalde hiç oynamazdım ama size özel küçük bir adımla {price_str} diyorum.",
                    ),
                )
            else:
                base_msg = _pick(
                    active_rng,
                    (
                        f"İşi uzatmadan bağlamak istiyorum, sizin için ciddi bir esneme yapıp {price_str} seviyesine indim.",
                        f"Bugün satışı kapatmak adına normalde inmeyeceğim {price_str} rakamını veriyorum.",
                        f"Pazarlığı uzatmayalım, elimden gelen güçlü indirimi yaptım: {price_str}.",
                    ),
                )
        else:
            # PROFESSIONAL
            base_msg = _pick(
                active_rng,
                (
                    f"Ürünün mevcut durumu ve piyasa verileri ışığında fiyatı {price_str} olarak güncelliyorum.",
                    f"{buyer_str} teklifinizi değerlendirdim; makul bir denge noktası olarak {price_str} sunuyorum.",
                    f"Şeffaf ilerleyelim: maliyet ve talep dengesine göre güncel satış fiyatım {price_str}.",
                ),
            )

        modifiers: list[str] = []
        if defect_names:
            if pers in (SellerPersonality.HELPFUL, SellerPersonality.PROFESSIONAL):
                modifiers.append(
                    f"Belirttiğiniz {defect_names} konusunu haklı bulduğum için bunu fiyata yansıttım."
                )
            elif pers == SellerPersonality.STUBBORN:
                modifiers.append(
                    f"Bahsettiğiniz {defect_names} kullanımı engelleyen bir durum değil ama yine de ufak bir pay düştüm."
                )
            else:
                modifiers.append(
                    f"{defect_names} detayını dikkate alsam da ürünün temel değeri hâlâ çok güçlü."
                )

        if persuasion_active:
            if pers == SellerPersonality.HELPFUL:
                modifiers.append("Samimi ve yapıcı üslubunuz nedeniyle biraz daha esnedim.")
            elif pers == SellerPersonality.PROFESSIONAL:
                modifiers.append("Yapıcı ve tutarlı yaklaşımınız fiyat esnekliğime olumlu yansıdı.")

        if seller_trust <= 30 and not persuasion_active:
            modifiers.append("Karşılıklı güveni korumak için şimdilik temkinli ilerliyorum.")
        elif seller_trust >= 75 and pers != SellerPersonality.STUBBORN:
            modifiers.append("Size güvendiğim için elimden gelen kolaylığı gösteriyorum.")

        message = " ".join([base_msg, *modifiers]).strip()

    # 2) Analitik gerekçe üretimi
    reason_parts = [
        f"Tur {round_number}/{max_rounds}",
        f"Kişilik: {pers.display_name}",
        f"Güven: {seller_trust}/100",
    ]
    if seller_intervention is not None:
        reason_parts.append(f"Satıcı Müdahalesi: {seller_intervention.display_name}")
    if product_condition:
        reason_parts.append(f"Kondisyon: {product_condition}")
    if persuasion_active:
        reason_parts.append("İkna Etkisi: Aktif")
    if detected_defects:
        reason_parts.append(f"Tespit Edilen Kusur: {defect_names}")
    if pers == SellerPersonality.CUNNING and buyer_budget is not None:
        if cunning_mode == "firm":
            reason_parts.append(
                f"Kurnaz Analizi: Alıcı bütçesi ({format_tl(buyer_budget)}) mevcut teklife yakın/yüksek olduğu için indirim sıkı tutuldu"
            )
        elif cunning_mode == "close_deal":
            reason_parts.append(
                f"Kurnaz Analizi: Alıcı bütçesi ({format_tl(buyer_budget)}) dar olduğu için anlaşmayı kapatmak adına indirim hızlandırıldı"
            )

    margin_note = ""
    if min_price is not None and min_price > 0 and price is not None:
        margin_pct = ((price - min_price) / min_price) * 100.0
        margin_note = f" (alt sınırın %{margin_pct:.1f} üzerinde)"

    if action == AgentAction.WALK_AWAY:
        action_summary = "Oyuncu (Satıcı) müdahalesiyle satıştan vazgeçilerek pazarlık sonlandırıldı."
    elif action == AgentAction.ACCEPT:
        action_summary = (
            f"Alıcı teklifi ({buyer_str}) alt sınırı karşıladığı ve kabul eşiğine ulaştığı için kabul edildi{margin_note}."
        )
    elif action == AgentAction.REJECT:
        if buyer_walked_away:
            action_summary = f"Alıcı pazarlıktan çekildiği için mevcut {current_str} teklifiyle satış reddedildi."
        elif lowball:
            action_summary = (
                f"Alıcı teklifi ({buyer_str}) alt sınırın çok altında aşırı düşük bulunduğu için {current_str} korunarak reddedildi."
            )
        else:
            action_summary = (
                f"Taban fiyat korunarak {buyer_str} teklifi reddedildi; fiyat {price_str} olarak tutuldu."
            )
    else:
        action_summary = (
            f"{current_str} seviyesinden {price_str} karşı teklifine inildi{margin_note}."
        )

    if extra_note:
        reason_parts.append(extra_note)

    reason = f"{' | '.join(reason_parts)} — {action_summary}"
    return message, reason
