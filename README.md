# El Yazısı Rakam Tanıma

**Dijital Görüntü Çözümleme dersi final projesi**

Kağıda elle yazılmış bir rakamın fotoğrafını alıp **klasik görüntü işleme** yöntemleriyle temizleyen,
ardından **Evrişimli Sinir Ağı (CNN)** ile hangi rakam olduğunu tahmin eden bir sistem.

```
Fotoğraf → Gri seviye → Eşikleme → Morfolojik temizlik → En büyük parça → Kırpma → Kalınlaştırma → 28×28 → CNN → Tahmin
```

## Sonuçlar

| Veri | Doğruluk |
|---|---|
| MNIST test seti (10.000 görüntü) | **%98,78** |
| Sentetik test görüntüleri (10) | 10/10 |
| Telefonla çekilmiş gerçek el yazısı fotoğrafları (10) | **9/10** |

![Gerçek fotoğraflarda tahminler](ciktilar/gercek_tahminler.png)

## Derste İşlenen Konularla İlişkisi

| Proje adımı | Ders konusu |
|---|---|
| Görüntüyü okuma, gri seviyeye çevirme | Hafta 2 |
| Kırpma, yeniden boyutlandırma (resize) | Hafta 2-3 |
| Erosion, dilation, opening, closing ile gürültü temizleme; dilation ile çizgi kalınlaştırma | Hafta 4-5 |
| Boş (siyah) matris oluşturma, koordinat arama | Hafta 6-7 |
| Global, Otsu ve adaptive eşikleme | Hafta 10 |
| Yapay sinir ağı katmanları, train / validation / test ayrımı | Hafta 11 |
| Kernel, feature map, pooling (CNN) | Hafta 12 |

## Proje Yapısı

```
el-yazisi-rakam-tanima/
├── 01_on_isleme.ipynb       → Fotoğrafı MNIST formatına (28×28) getiren ön işleme adımları
├── 02_model_egitimi.ipynb   → MNIST veri setiyle CNN eğitimi            (17 Aralık)
├── 03_tahmin.ipynb          → Kendi el yazısıyla uçtan uca test          (18 Aralık)
├── sentetik_ornek_uret.py   → Test için yapay "kağıt fotoğrafı" üretici
├── ornekler/
│   ├── sentetik/            → Yapay üretilmiş test görüntüleri
│   └── gercek/              → Telefonla çekilmiş gerçek el yazısı fotoğrafları
├── ciktilar/                → Notebook'ların kaydettiği görseller
└── model/                   → Eğitilmiş model (rakam_cnn.keras)
```

## Kurulum ve Çalıştırma

```bash
conda create --name dgc_proje python=3.10 -y
conda activate dgc_proje
pip install -r requirements.txt
python -m ipykernel install --user --name dgc_proje
```

Ardından notebook'ları sırasıyla (01 → 02 → 03) Jupyter'de açıp `dgc_proje` çekirdeğiyle çalıştırın.

## İlerleme Günlüğü

### 1. Aşama (16 Aralık): Ön işleme
- Proje iskeleti, kurulum dosyaları
- Test için sentetik görüntü üretici (gölgeli kağıt, gürültü, leke, döndürülmüş rakam)
- `01_on_isleme.ipynb`:
  - Global, Otsu ve adaptive eşikleme karşılaştırması (gölgeli kağıtta neden adaptive gerekli?)
  - Opening ve closing ile gürültü temizleme
  - Rakamın sınırlarını bulup kırpma, MNIST formatına (20×20 rakam, 28×28 tuval) getirme
  - Tüm adımları tek fonksiyonda toplama: `rakami_hazirla()`

### 2. Aşama (17 Aralık): Model eğitimi
- `02_model_egitimi.ipynb`:
  - MNIST veri seti: 54.000 eğitim / 6.000 doğrulama / 10.000 test
  - CNN: 2 evrişim + 2 max pooling + 64 nöronlu gizli katman + 10 çıkışlı softmax (121.930 parametre)
  - Early stopping ile eğitim (en iyi epoch'un ağırlıkları geri yüklenir)
  - **Test doğruluğu: %98,78** (10.000 test görüntüsünden 122'si yanlış)
  - Karmaşıklık matrisi, yanlış tahmin örnekleri
  - İlk evrişim katmanının feature map'leri ve öğrenilmiş kernel'leri
- Eğitilen model `model/rakam_cnn.keras` olarak kaydedildi (03 notebook'u yeniden eğitmeden kullanır)
- Ön işlemeden geçen 10 sentetik rakamın 10'u da doğru tahmin edildi

| Eğitim grafikleri | Karmaşıklık matrisi |
|---|---|
| ![Eğitim](ciktilar/egitim_grafikleri.png) | ![Karmaşıklık](ciktilar/karmasiklik_matrisi.png) |

### 3. Aşama (18 Aralık): Uçtan uca test ve sonuçlar
- `03_tahmin.ipynb`: ön işleme + CNN, telefonla çekilmiş 10 gerçek fotoğrafla uçtan uca test
- Gerçek fotoğraflar, sentetik görüntülerde olmayan iki sorun ortaya çıkardı; `on_isleme.py` ve
  `01_on_isleme.ipynb` bu iki adımla güncellendi:
  - **Kenar filtresi:** Fotoğraftaki masa / kağıt kenarı rakamdan büyük bir parça oluşturup rakam yerine
    seçiliyordu. Artık görüntünün kenarına değen parçalar aday sayılmıyor.
  - **Çizgi kalınlaştırma:** İnce uçlu kalemle yazılan rakam 28×28'de silik bir ize dönüşüyordu. Çizgi kalınlığı
    `distanceTransform` ile ölçülüp MNIST'teki orana (rakam boyunun ~%14'ü) gelene kadar dilation uygulanıyor.
- Ön işleme adımlarının gerçek fotoğraflardaki katkısı:

| Ön işleme | Doğru |
|---|---|
| Hiç yok (sadece 28×28'e küçültme) | 2/10 |
| Eşikleme + morfoloji + en büyük parça + kırpma | 5/10 |
| + Kenar filtresi | 7/10 |
| + Çizgi kalınlaştırma | **9/10** |

![Ön işlemenin katkısı](ciktilar/on_isleme_katkisi.png)

- **Hata analizi:** Yanlış tahmin edilen tek rakam 4 (%95 güvenle 6). Alt kısmı kıvrık yazılan bu 4, MNIST'teki
  4'lerden çok 6'lara benziyor; bu ön işlemenin değil, eğitim verisinin (MNIST yazı stilleri) sınırı.

**Sistemin sınırları:** Fotoğrafta tek rakam olmalı ve rakam görüntünün kenarına değmemeli; MNIST'ten çok farklı
yazı stillerinde (kıvrık 4, çizgili 7) hata olasılığı artar.

**Geliştirme fikirleri:** Kendi el yazısı örnekleriyle ek eğitim (fine-tuning), eğitimde veri artırma
(data augmentation), tek fotoğrafta birden fazla rakam okuma.
