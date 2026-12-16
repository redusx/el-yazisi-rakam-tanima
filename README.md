# El Yazısı Rakam Tanıma

**Dijital Görüntü Çözümleme dersi final projesi**

Kağıda elle yazılmış bir rakamın fotoğrafını alıp **klasik görüntü işleme** yöntemleriyle temizleyen,
ardından **Evrişimli Sinir Ağı (CNN)** ile hangi rakam olduğunu tahmin eden bir sistem.

```
Fotoğraf → Gri seviye → Eşikleme → Morfolojik temizlik → Kırpma → 28×28 → CNN → Tahmin
```

## Derste İşlenen Konularla İlişkisi

| Proje adımı | Ders konusu |
|---|---|
| Görüntüyü okuma, gri seviyeye çevirme | Hafta 2 |
| Kırpma, yeniden boyutlandırma (resize) | Hafta 2-3 |
| Erosion, dilation, opening, closing ile gürültü temizleme | Hafta 4-5 |
| Boş (siyah) matris oluşturma, koordinat arama | Hafta 6-7 |
| Global, Otsu ve adaptive eşikleme | Hafta 10 |
| Yapay sinir ağı katmanları, train / validation / test ayrımı | Hafta 11 |
| Kernel, feature map, pooling (CNN) | Hafta 12 |

## Proje Yapısı

```
el-yazisi-rakam-tanima/
├── 01_on_isleme.ipynb       → Fotoğrafı MNIST formatına (28×28) getiren ön işleme adımları
├── 02_model_egitimi.ipynb   → MNIST veri setiyle CNN eğitimi            (19 Aralık)
├── 03_tahmin.ipynb          → Kendi el yazısıyla uçtan uca test          (22 Aralık)
├── sentetik_ornek_uret.py   → Test için yapay "kağıt fotoğrafı" üretici
├── ornekler/
│   ├── sentetik/            → Yapay üretilmiş test görüntüleri
│   └── gercek/              → Telefonla çekilmiş gerçek el yazısı fotoğrafları
├── ciktilar/                → Notebook'ların kaydettiği görseller
└── model/                   → Eğitilmiş model (repoya konmaz)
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

### 2. Aşama (19 Aralık): Model eğitimi
_Yapılacak_

### 3. Aşama (22 Aralık): Uçtan uca test ve sonuçlar
_Yapılacak_
