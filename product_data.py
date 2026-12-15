"""İkinci el elektronik ürün kataloğu ve deterministik kusur atama modülü."""

from __future__ import annotations

import random
from typing import Any, Optional

from models import Defect, DefectSeverity, Product, ProductCategory

_UNSET = object()

_PRODUCT_TEMPLATES: tuple[Product, ...] = (
    Product(
        id="smartphone_pro14",
        name="ProPhone 14 Pro 256GB",
        category=ProductCategory.SMARTPHONE,
        specs=(
            "6.1\" LTPO Super Retina 120Hz OLED Ekran",
            "256GB NVMe Depolama",
            "48MP Üçlü Pro Kamera Sistemi (OIS)",
            "A16 Pro İşlemci / 5G Desteği",
            "Kutu ve Orijinal USB-C Kablosu Dahil",
        ),
        condition="Çok İyi (İkinci El)",
        initial_price=26000,
        seller_min_price=19500,
        buyer_max_budget=26500,
        buyer_target_price=21500,
        icon_key="smartphone",
        possible_defects=(
            Defect(
                code="smartphone_battery_low",
                name="Pil Sağlığı Düşük (%76)",
                description=(
                    "Pil sağlığı %76 seviyesine gerilemiş ve yoğun kullanımda "
                    "gün ortasında yeniden şarj gerektiriyor; pil değişimi önerilir."
                ),
                severity=DefectSeverity.LOW,
                fair_discount_ratio=0.12,
                quick_hint="Pil ayarları menüsünde servis/bakım uyarısı gözlemleniyor.",
            ),
            Defect(
                code="smartphone_screen_micro_scratch",
                name="Ekranda Mikro Çizikler",
                description=(
                    "Ekran camının üst bölgesinde ışık altında belirginleşen çoklu "
                    "mikro çizikler ve oleofobik kaplama aşınması mevcut."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.14,
                quick_hint="Ekran ışığa tutulduğunda yüzeyde ince yansıma izleri görülüyor.",
            ),
            Defect(
                code="smartphone_camera_ois_fault",
                name="Kamera OIS Odaklama Arızası",
                description=(
                    "Ana kamerada optik görüntü sabitleyici (OIS) titreşim yapıyor "
                    "ve düşük ışıkta odaklama gecikmesi yaşanıyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.17,
                quick_hint="Kamera açıldığında hafif mekanik tıkırtı ve odak dalgalanması var.",
            ),
            Defect(
                code="smartphone_charging_port_loose",
                name="Şarj Soketinde Gevşeklik",
                description=(
                    "Şarj portu girişi gevşemiş; kablo hafif hareket ettirildiğinde "
                    "bağlantı kesiliyor ve hızlı şarj kararsız çalışıyor."
                ),
                severity=DefectSeverity.HIGH,
                fair_discount_ratio=0.22,
                quick_hint="Şarj kablosu takıldığında sokette belirgin boşluk hissediliyor.",
            ),
        ),
    ),
    Product(
        id="laptop_ultrabook",
        name="UltraBook X15 RTX 4060",
        category=ProductCategory.LAPTOP,
        specs=(
            "15.6\" QHD 165Hz IPS Ekran",
            "Intel Core i7-13700H / RTX 4060 8GB GPU",
            "16GB DDR5 RAM / 1TB PCIe 4.0 SSD",
            "Alüminyum Kasa / Aydınlatmalı Klavye",
            "Orijinal 180W Güç Adaptörü Dahil",
        ),
        condition="İyi (İkinci El)",
        initial_price=38000,
        seller_min_price=29000,
        buyer_max_budget=38500,
        buyer_target_price=32000,
        icon_key="laptop",
        possible_defects=(
            Defect(
                code="laptop_battery_wear",
                name="Batarya Kapasite Kaybı",
                description=(
                    "Batarya tasarım kapasitesinin %71'ine düşmüş durumda; prizden "
                    "çıkarıldığında pil süresi 2 saatin altına iniyor."
                ),
                severity=DefectSeverity.LOW,
                fair_discount_ratio=0.11,
                quick_hint="Güç göstergesi tam doluyken bile kalan süreyi kısa tahmin ediyor.",
            ),
            Defect(
                code="laptop_hinge_backlight_bleed",
                name="Menteşe Gevşekliği ve Işık Sızması",
                description=(
                    "Ekran menteşeleri gevşemiş ve koyu sahnelerde alt çerçeve "
                    "kenarından belirgin arka ışık sızması görülüyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.15,
                quick_hint="Kapak açılıp kapanırken menteşede hafif esneme fark ediliyor.",
            ),
            Defect(
                code="laptop_port_keyboard_fault",
                name="USB-C Portu ve Tuş Tepki Sorunu",
                description=(
                    "Sol taraftaki Thunderbolt/USB-C portu veri aktarımı yapmıyor ve "
                    "klavyedeki birkaç tuş sert basılmadan algılanmıyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.19,
                quick_hint="Yan portlardan birinde bağlantı ışığı tepki vermiyor.",
            ),
            Defect(
                code="laptop_thermal_throttling",
                name="Yüksek Yükte Termal Kısma / Fan Arızası",
                description=(
                    "Sağ soğutma fanı yüksek devirde sürtünme sesi çıkarıyor ve "
                    "GPU yük altında 95°C'yi aşarak frekans düşürüyor."
                ),
                severity=DefectSeverity.HIGH,
                fair_discount_ratio=0.21,
                quick_hint="Boşta bile kasa sağ altından alışılmadık fan uğultusu geliyor.",
            ),
        ),
    ),
    Product(
        id="headphones_anc",
        name="AirSound Studio ANC Pro",
        category=ProductCategory.WIRELESS_HEADPHONES,
        specs=(
            "Hibrit Aktif Gürültü Engelleme (ANC)",
            "40mm Özel Neodimyum Ses Sürücüleri",
            "Bluetooth 5.3 ve Çoklu Cihaz Bağlantısı",
            "35 Saat Pil Ömrü / USB-C Hızlı Şarj",
            "Sert Taşıma Kılıfı ve 3.5mm Kablo Dahil",
        ),
        condition="Temiz (İkinci El)",
        initial_price=7500,
        seller_min_price=5200,
        buyer_max_budget=7600,
        buyer_target_price=6000,
        icon_key="wireless_headphones",
        possible_defects=(
            Defect(
                code="headphones_earpad_wear",
                name="Kulak Pedlerinde Soyulma",
                description=(
                    "Her iki kulak pedinin suni deri kaplamasında dökülme ve "
                    "sünger kısmında sertleşme var; hijyen ve konfor için değişim gerekir."
                ),
                severity=DefectSeverity.LOW,
                fair_discount_ratio=0.12,
                quick_hint="Kulak yastıklarının iç kenarlarında yüzey çatlakları seçiliyor.",
            ),
            Defect(
                code="headphones_mic_bluetooth_drop",
                name="Mikrofon Cızırtısı ve Kopma",
                description=(
                    "Görüşme sırasında dahili mikrofon ortam gürültüsünü filtreleyemiyor "
                    "ve Bluetooth bağlantısı 4-5 metrede kesintiye uğruyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.16,
                quick_hint="Eşleştirme sırasında ses bağlantısı kısa süreli duraksıyor.",
            ),
            Defect(
                code="headphones_driver_imbalance",
                name="Sağ Sürücüde Ses Dengesizliği",
                description=(
                    "Sağ kulaklık sürücüsü sol tarafa göre yaklaşık %25 daha düşük "
                    "ses veriyor ve yüksek seste bas frekanslarda titreme yapıyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.20,
                quick_hint="Müzik çalarken stereo dengesi hafifçe sola kayıyor gibi duyuluyor.",
            ),
            Defect(
                code="headphones_anc_sensor_fault",
                name="ANC Modunda Sürekli Uğultu Arızası",
                description=(
                    "Aktif gürültü engelleme açıldığında sol kapsüldeki geri besleme "
                    "mikrofonu arızalı olduğu için sürekli rüzgar/uğultu sesi üretiyor."
                ),
                severity=DefectSeverity.HIGH,
                fair_discount_ratio=0.24,
                quick_hint="ANC düğmesine basıldığında sol taraftan hafif statik ses duyuluyor.",
            ),
        ),
    ),
    Product(
        id="console_ps5",
        name="PlayStation 5 Slim 1TB",
        category=ProductCategory.GAME_CONSOLE,
        specs=(
            "1TB Yüksek Hızlı Özel NVMe SSD",
            "4K 120Hz HDMI 2.1 Video Çıkışı",
            "1x DualSense Kablosuz Kontrolcü",
            "Ultra HD Blu-ray Disk Sürücüsü",
            "Güç, HDMI 2.1 ve USB-C Kabloları Dahil",
        ),
        condition="Çok İyi (İkinci El)",
        initial_price=22000,
        seller_min_price=16500,
        buyer_max_budget=22500,
        buyer_target_price=18500,
        icon_key="game_console",
        possible_defects=(
            Defect(
                code="console_cosmetic_thumbstick_wear",
                name="Kasa Çizikleri ve Analog Aşınması",
                description=(
                    "Parlak orta panelde kılcal çizikler ve DualSense kontrolcünün "
                    "sol analog lastiğinde belirgin yüzey aşınması bulunuyor."
                ),
                severity=DefectSeverity.LOW,
                fair_discount_ratio=0.12,
                quick_hint="Kontrolcü analog başlığında ve parlak şeritte kullanım izi var.",
            ),
            Defect(
                code="console_controller_drift",
                name="DualSense Analog Stick Drift",
                description=(
                    "DualSense kontrolcünün sol analog kolu merkez konumdayken "
                    "menülerde ve oyunlarda sola doğru istenmeyen kayma yapıyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.16,
                quick_hint="Ana menüde imleç dokunulmadığında bile ara sıra hareket ediyor.",
            ),
            Defect(
                code="console_disc_drive_slow",
                name="Optik Disk Sürücüsü Okuma Gecikmesi",
                description=(
                    "Blu-ray disk sürücüsü oyun disklerini takarken yüksek mekanik "
                    "ses çıkarıyor ve kurulum sırasında birkaç kez okuma hatası veriyor."
                ),
                severity=DefectSeverity.MEDIUM,
                fair_discount_ratio=0.20,
                quick_hint="Disk yuvası çevresinde hafif mekanik çalışma sesi dikkat çekiyor.",
            ),
            Defect(
                code="console_hdmi_port_loose",
                name="HDMI Portunda Temassızlık Arızası",
                description=(
                    "Arka HDMI 2.1 portunun iç pinlerinde gevşeme var; kablo hafifçe "
                    "oynadığında 4K görüntü sinyali tamamen kesiliyor."
                ),
                severity=DefectSeverity.HIGH,
                fair_discount_ratio=0.22,
                quick_hint="Arka HDMI girişi çevresinde hafif fiziksel zorlanma izi görülüyor.",
            ),
        ),
    ),
)

_PRODUCT_BY_ID: dict[str, Product] = {product.id: product for product in _PRODUCT_TEMPLATES}


def get_product_catalog() -> list[Product]:
    """Katalogdaki tüm ürün şablonlarının bağımsız kopyalarını döndürür."""
    return [template.clone_with_defect(None) for template in _PRODUCT_TEMPLATES]


def get_product_template(product_id: str) -> Product:
    """Verilen ID'ye karşılık gelen ürün şablonunun kopyasını döndürür."""
    template = _PRODUCT_BY_ID.get(product_id)
    if template is None:
        raise ValueError(f"Bilinmeyen ürün ID: {product_id!r}")
    return template.clone_with_defect(template.actual_defect)


def create_product_instance(
    product_id: str,
    seed: Optional[int] = None,
    defect_probability: float = 0.65,
    forced_defect: Any = _UNSET,
) -> Product:
    """Belirtilen ürün için deterministik kusur atamalı oyun örneği oluşturur."""
    template = get_product_template(product_id)

    selected_defect: Optional[Defect]
    if forced_defect is _UNSET:
        rng = random.Random(seed)
        clamped_prob = max(0.0, min(1.0, float(defect_probability)))
        if template.possible_defects and rng.random() < clamped_prob:
            selected_defect = rng.choice(template.possible_defects)
        else:
            selected_defect = None
    elif forced_defect is None:
        selected_defect = None
    elif isinstance(forced_defect, Defect):
        selected_defect = forced_defect
    elif isinstance(forced_defect, str):
        matched = next(
            (defect for defect in template.possible_defects if defect.code == forced_defect),
            None,
        )
        if matched is None:
            raise ValueError(
                f"{product_id!r} ürünü için geçersiz kusur kodu: {forced_defect!r}"
            )
        selected_defect = matched
    else:
        raise TypeError(
            "forced_defect yalnızca _UNSET, None, Defect veya kusur kodu (str) olabilir."
        )

    return template.clone_with_defect(selected_defect)
