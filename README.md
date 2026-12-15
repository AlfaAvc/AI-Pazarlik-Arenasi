# AI Pazarlık Arenası — Multi-Agent Negotiation Simulation

**AI Pazarlık Arenası**, iki bağımsız kural-tabanlı yapay zekâ ajanının (**Buyer Agent** ve **Seller Agent**) ikinci el elektronik ürünler üzerinde gerçek zamanlı pazarlık yaptığı, insan oyuncunun ise stratejik müdahaleler ve ürün inceleme kararlarıyla süreci yönlendirdiği modüler bir Python masaüstü simülasyonudur.

> **Tamamen Çevrimdışı / Sıfır LLM API Bağımlılığı:** Uygulama hiçbir harici LLM API anahtarı, ücretli yapay zekâ servisi veya internet bağlantısı gerektirmez. Tüm ajan kararları, gerekçeleri, puanlama kuralları ve oyun sonu analizleri deterministik/seed destekli kural tabanlı Python motoru ile yerel olarak çalışır.

---

## Temel Özellikler

- **Gerçek Çoklu Ajan (Multi-Agent) Karar Mekanizması**
  - **Buyer Agent (`buyer_agent.py`):** Bütçe sınırını aşmadan mevcut fiyat, hedef fiyat, kusur indirimi, sabır, satıcı güveni, tur sayısı ve insan müdahalesini analiz ederek yapılandırılmış karar (`agent`, `action`, `price`, `strategy`, `reason`) üretir.
  - **Seller Agent (`seller_agent.py`):** Taban satış fiyatının (`seller_min_price`) altına asla inmeden 4 farklı satıcı kişiliğine (**İnatçı**, **Yardımsever**, **Kurnaz**, **Profesyonel**) ve zorluk profiline göre karşı teklif veya kabul/ret kararı üretir.
- **4 İkinci El Elektronik Ürün & Sabit Gizli Kusur Sistemi (`product_data.py`)**
  - Akıllı Telefon (`ProPhone 14 Pro 256GB`), Dizüstü Bilgisayar (`UltraBook X15 RTX 4060`), Kablosuz Kulaklık (`AirSound Studio ANC Pro`) ve Oyun Konsolu (`PlayStation 5 Slim 1TB`).
  - Oyun başında seed destekli olarak sabitlenen gerçek kusur (düşük pil sağlığı, ekranda mikro çizik, kamera OIS arızası, şarj soketi gevşekliği vb.) veya tamamen kusursuz ürün durumu.
  - 3 İnceleme Seçeneği: **Detaylı İnceleme** (%100 kesin tespit), **Hızlı İnceleme** (önem derecesine göre olasılıklı tespit/ipucu), **İncelemesiz Devam**.
- **5 Alıcı Stratejisi & 6 İnsan Oyuncu Müdahalesi**
  - Stratejiler: *Agresif*, *Dengeli*, *Sabırlı*, *İkna Edici*, *Pazarlıktan Çekil*.
  - Müdahaleler: *Daha Agresif Pazarlık Yap*, *Sabırlı Ol*, *Satıcıyı İkna Etmeye Çalış*, *Ürünü Detaylı İncele*, *Mevcut Teklifi Kabul Et*, *Pazarlıktan Çekil*.
- **Olay Tabanlı & Tekrar Korumalı Puanlama (`scoring.py`)**
  - Başlangıç değerleri: **Alıcı Sabrı = 100**, **Satıcı Güveni = 50**, **Maksimum Tur = 10**.
  - Tüm değerler `0–100` aralığında tutulur. Normal tur geçişi satıcı güvenini otomatik artırmaz; güven yalnızca makul/düşük teklif, saygılı ikna, agresif baskı gibi somut olaylarla ve idempotent (tekrar korumalı) biçimde güncellenir.
- **Katı Öncelik Sıralı 7 Oyun Sonu (`endings.py`)**
  - **Satın alma gerçekleştiyse (`purchased = True`):**
    1. **Hidden Defect:** Gerçek kusur var ve satın alma anında tespit edilmemişse *(kusursuz üründe asla oluşmaz)*.
    2. **Impatient Purchase:** Alıcı hiç karşı teklif vermeden ilk/mevcut fiyatı doğrudan kabul ettiyse.
    3. **Perfect Bargain:** Ürün kusursuz ve kapanış fiyatı hedef fiyatta veya altındaysa.
    4. **Smart Shopping:** Tespit edilen kusur için adil indirim tavanında veya altında satın alındıysa.
    5. **Win-Win:** Bütçe ve taban fiyat sınırları içinde uzlaşı sağlanan diğer tüm başarılı satın almalar.
  - **Satın alma gerçekleşmediyse (`purchased = False`):**
    1. **Negotiation Crisis:** Alıcı sabrı sıfıra (`<= 0`) düşerek görüşme çöktüyse.
    2. **Smart Shopping (Bilinçli Çekilme):** Tespit edilen orta/yüksek seviyeli veya adil indirim üstü pahalı kusurlu üründen alıcı/oyuncu masadan çekildiyse.
    3. **No Agreement:** Maksimum 10 tur dolduğunda uzlaşma sağlanamadıysa veya taraflardan biri çekildiyse.
- **3 Zorluk Seviyesi (`Kolay`, `Orta`, `Zor`)**
  - Satıcı indirim esnekliği, güven kazanım/kayıp çarpanları, ikna bonusu ve alıcı sabır düşüş hızını doğrudan etkiler.
- **Canlı Fiyat Seyri Grafiği & Oyun Sonu Koçluk Analizi**
  - `price_graph.py`: Başlangıç fiyatı, alıcı teklifleri, satıcı karşı teklifleri ve final anlaşma fiyatını X ekseni (Pazarlık Turu) / Y ekseni (TL) üzerinde canlı gösterir (Matplotlib OO `Figure` + `FigureCanvasTkAgg`, ayrıca Tkinter `Canvas` yedek çizicisi).
  - `analysis_engine.py` & `achievements.py`: Tasarruf tutarı/yüzdesi, kalan bütçe, performans puanı (0–100), istatistik temelli unvan (**Negotiation Master**, **Smart Buyer**, **Budget Protector**, **Patient Trader**, **Risky Shopper**, **Poor Negotiator**), başarımlar ve *En İyi Karar / En Büyük Hata / Strateji Önerisi* raporları.
- **Modern Karanlık CustomTkinter Arayüzü (`ui/`) & Konsol Modu (`--cli`)**
  - Lacivert/siyah arka plan, mavi/mor vurgu renkleri, kart tabanlı düzen, bloklamayan `after()` tur akışı ve özel ikon/logo görselleri (`assets/images/`).

---

## Mimari ve Dosya Yapısı

Proje döngüsel importları sıfıra indiren **6 katmanlı tek yönlü bağımlılık grafı (DAG)** üzerine kurulmuştur:

```text
Katman 5 (Giriş)        : main.py (GUI + --cli konsol simülasyonu)
Katman 4 (Arayüz)       : ui/main_menu.py, ui/game_screen.py, ui/result_screen.py, ui/components.py
Katman 3 (Orkestrasyon) : game_engine.py, negotiation.py
Katman 2 (Ajan & Analiz): buyer_agent.py, seller_agent.py, analysis_engine.py
Katman 1 (Kurallar/Veri): product_data.py, scoring.py, endings.py, dialogue_templates.py, price_graph.py, achievements.py
Katman 0 (Yaprak Model) : models.py (yalnızca Python stdlib)
```

```text
AI_PAZARLIK_ARENASI/
├── main.py                  # Masaüstü GUI (NegotiationArenaApp) ve --cli simülasyon girişi
├── models.py                # Ortak enumlar, veri sınıfları, gözlem snapshotları ve GameState
├── buyer_agent.py           # 5 stratejili ve bütçe korumalı Alıcı Ajan
├── seller_agent.py          # 4 kişilikli ve taban fiyat korumalı Satıcı Ajan
├── dialogue_templates.py    # Parametrik Türkçe diyalog ve gerekçe şablonları
├── product_data.py          # 4 kategori ürün kataloğu ve seed destekli kusur ataması
├── scoring.py               # Olay tabanlı, idempotent 0-100 sabır/güven puanlama motoru
├── endings.py               # Katı öncelik sırasına sahip 7 oyun sonu yöneticisi
├── negotiation.py           # Karar doğrulama, bütçe/taban fiyat koruması ve fiyat kesişim kontrolü
├── game_engine.py           # Merkezi durum makinesi, inceleme ve tur orkestratörü
├── price_graph.py           # Canlı Matplotlib fiyat değişim grafiği (Tk.Canvas yedekli)
├── achievements.py          # İstatistik tabanlı unvan ve başarım değerlendirici
├── analysis_engine.py       # Kural tabanlı oyun sonu performans ve strateji analiz motoru
├── baslat_windows.bat       # Windows için tek tıkla sanal ortam, paket kurulumu ve başlatıcı
├── requirements.txt         # Çalıştırma bağımlılıkları
├── requirements-dev.txt     # Test ve geliştirme bağımlılıkları (pytest dahil)
├── README.md                # Türkçe kurulum ve kullanım dokümantasyonu
├── ui/
│   ├── __init__.py
│   ├── components.py        # Karanlık tema sabitleri, CTk bileşenleri ve uyumluluk katmanı
│   ├── main_menu.py         # Ana menü (ürün, zorluk, inceleme ve strateji seçimi)
│   ├── game_screen.py       # Canlı pazarlık arenası, sohbet, göstergeler, grafik ve müdahale butonları
│   └── result_screen.py     # Sonuç özeti, unvan, başarımlar, koçluk analizi ve final grafik
├── assets/
│   └── images/              # Uygulama logosu ve ürün kategori ikonları (.png)
└── tests/
    ├── __init__.py
    ├── test_agents.py                # Ajan karar, strateji, kişilik ve sınır testleri
    ├── test_scoring.py               # Puanlama sınır, idempotency ve çarpan testleri
    ├── test_endings.py               # 7 sonun tamamı için erişilebilirlik ve öncelik testleri
    ├── test_game_engine.py           # Motor, müdahale, seed, zorluk ve sıfırlama testleri
    ├── test_analytics_integration.py # Grafik serisi, analiz, unvan/başarım ve DAG testleri
    └── test_gui_smoke.py             # GUI uçtan uca duman testi ve CTk/Matplotlib sözleşme testleri
```

---

## Kurulum

Python **3.10+** (önerilen **3.12**) gereklidir.

### Çalıştırma Bağımlılıkları
```bash
cd AI_PAZARLIK_ARENASI
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` içeriği:
- `customtkinter>=5.2.2`
- `matplotlib>=3.8.0`
- `Pillow>=10.0.0`

### Test ve Geliştirme Bağımlılıkları (`pytest` dahil)
```bash
pip install -r requirements-dev.txt
```

### Windows Tek Tıkla Başlatma ve Uyumluluk Notu
- Windows kullanıcıları `baslat_windows.bat` dosyasına çift tıklayarak `.venv` oluşturma, `requirements.txt` paketlerini kurma ve arayüzü başlatma adımlarını otomatik çalıştırabilir. `baslat_windows.bat` tüm paketlerin kurulumunu zorunlu tutar; kurulum başarısız olursa hata mesajıyla durur.
- `customtkinter` veya `matplotlib` paketlerinin kurulamadığı çevrimdışı ortamlarda ise `tkinter` ve `Pillow` mevcutsa `python3 main.py` ile doğrudan çalıştırıldığında gömülü karanlık Tkinter / `tk.Canvas` uyumluluk katmanı devreye girer.

---

## Çalıştırma

### 1. Masaüstü Arayüzü (GUI — Varsayılan)
```bash
python3 main.py
```
İsteğe bağlı tekrarlanabilir seed ile GUI başlatma:
```bash
python3 main.py --seed 42
```

### 2. Konsol (CLI) Simülasyonu
Etkileşimli (her turda insan müdahalesi seçmeli) konsol modu:
```bash
python3 main.py --cli
```

Tam otomatik konsol simülasyonu (ürün, zorluk, inceleme ve seed belirterek):
```bash
python3 main.py --cli --auto --product smartphone_pro14 --difficulty medium --inspection detailed --seed 42
```

Kullanılabilir ürün kimlikleri: `smartphone_pro14`, `laptop_ultrabook`, `headphones_anc`, `console_ps5`.

---

## Testleri Çalıştırma

Tüm birim, entegrasyon, sonlanma, analitik, sözleşme ve GUI duman testlerini çalıştırmak için:

```bash
# pytest ile (önerilen)
pytest -v

# veya Python standart kütüphanesi unittest ile
python3 -m unittest discover -s tests -v
```

*(Linux headless sunucuda GUI duman testlerini çalıştırmak için `DISPLAY=:99` veya `xvfb-run -a python3 -m unittest discover -s tests -v` kullanabilirsiniz.)*
