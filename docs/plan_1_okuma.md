# Uygulama Planı, 1. Aşama: Okuma

**Hedef:** Doldurulmuş formun fotoğrafından puanları ve toplamı okuyup kontrol sonucunu veren kod.

**Yaklaşım:** Formu çizen ve bulan kod aynı ölçüleri kullanır (`form.py`). Kutular düzeltilmiş görüntüden kesilir,
rakamlara ayrılır ve CNN'e verilir (`oku.py`). Karar kuralları görüntüden habersizdir (`kontrol.py`).

**Araçlar:** Python 3.10, OpenCV 5.1, NumPy 2.2, TensorFlow 2.22, Pillow (matplotlib ile kurulu), pytest (yalnızca test)

**Tasarım:** [tasarim.md](tasarim.md)

**Durum (24 Aralık 2026):** Bütün görevler bitti. Kalan tek iş, 5 gerçek formun doldurulup fotoğraflanması. Uygularken plandan
ayrılan yerler en altta.

## Her görevde geçerli kurallar

- Form 180 × 46 mm, 10 piksel = 1 mm, yani 1800 × 460 piksel.
- ArUco sözlüğü `DICT_4X4_50`. İşaret numarası = (soru sayısı − 1) × 4 + köşe sırası (sol üst 0, sağ üst 1, sağ alt 2, sol alt 3).
- 1-10 soru, 4-12 haneli öğrenci numarası (varsayılan 9).
- Numara kutusu 10 × 11 mm. Puan kutusu en fazla 20 mm. Toplam kutusu 1,5 kat geniş. Kutu 1 mm içeriden kesilir.
- `rakami_hazirla()` varsayılan ayarıyla bugünkü sonucu vermeye devam eder; 01-03 notebook'ları bozulmaz.
- Emin olunmayan kâğıt sessizce "Tamam" sayılmaz.
- Türkçe adlar ve açıklamalar, var olan kod tarzı (fonksiyon + sözlük, ders haftası belirten yorumlar).
- Commit ve push yok.

## Tasarımda yazmayan ama karşılaşılacak durumlar

| Durum | Beklenen davranış | Testi |
|---|---|---|
| Fotoğrafta iki form var | İki kâğıt karışmaz, "Yeniden çek" denir | Görev 2 |
| Dosya açılamıyor (HEIC, bozuk) ya da klasör adında Türkçe harf var | Anlaşılır mesaj; Türkçe adlı dosya açılır | Görev 2 |
| Fotoğraf çok küçük (WhatsApp) ya da çok büyük (12 megapiksel) | İkisi de okunur | Görev 2, 3 |
| Sıfır yerine "–" ya da buçuklu puan ("7,5") yazılmış | Başka bir sayı gibi okunup geçmez | Görev 3 |
| Form hiç doldurulmamış | Bütün kutular boş çıkar, 0 sayılmaz | Görev 3, 4 |

## Görev 1: Ağırlık merkezine göre ortalama

**Dosyalar:** `on_isleme.py` (değişir), `testler/test_on_isleme.py`

**Verdiği fonksiyonlar**
- `maskeyi_28x28_yap(rakam_maskesi, kalinlastir=True, ortala=False) -> dict`: `5_kirpma`, `6_kare`, `7_kalinlastirma`,
  `8_mnist_28x28`, `sonuc`
- `rakami_hazirla(..., ortala=False)`

**Testler**
- [x] `ortala=True` ile ağırlık merkezi 28×28'in ortasına en fazla 0,6 piksel uzakta
- [x] Eski model 10 gerçek fotoğrafta hâlâ 03 notebook'undaki tahminleri veriyor (9/10)
- [x] Bir kerelik kontrol: 20 örnek fotoğrafta eski ve yeni kodun bütün ara görüntüleri birebir aynı

## Görev 2: Formu çizmek ve fotoğrafta bulmak

**Dosyalar:** `form.py`, `testler/yapay_form.py` (yapay kâğıt ve fotoğraf üretir), `testler/test_form.py`

**Verdiği fonksiyonlar**
- `kutu_yerleri(soru_sayisi, hane_sayisi=9) -> dict`: `numara` ve `puan` listeleri, `toplam`; her kutu `(x, y, en, boy)`
- `form_ciz(en_yuksek: list[int], hane_sayisi=9) -> np.ndarray`
- `png_kaydet(form, yol)`, `pdf_kaydet(sayfalar, yol)`
- `fotograf_oku(yol) -> np.ndarray` ve `formu_duzelt(gri) -> (duz_form, soru_sayisi)`; olmazsa `FormBulunamadi(mesaj)`

**Testler**
- [x] Bütün soru ve hane sayılarında kutular formun içinde, işaretlerle ve birbirleriyle çakışmıyor
- [x] 1-10 soruluk her form eğik, gölgeli yapay fotoğrafta bulunuyor ve soru sayısı doğru okunuyor
- [x] Dört yöne döndürülmüş fotoğraf aynı sonucu veriyor
- [x] Küçük (1280 piksel) ve büyük (4032 piksel) fotoğrafta form bulunuyor
- [x] Bir köşe kapalıysa, iki form varsa ya da dosya bozuksa `FormBulunamadi` ve Türkçe mesaj
- [x] Türkçe karakterli dosya yolu açılıyor
- [x] PNG 180 mm genişliğinde, PDF A4 boyutunda

## Görev 3: Kutudaki sayıyı okumak

**Dosyalar:** `oku.py`, `testler/test_oku.py`

**Verdiği fonksiyonlar**
- `model_yukle(yol=...)`
- `rakamlara_ayir(kutu_ikili, tek_rakam=False) -> (maskeler, iz_var)`; `iz_var`: rakama benzemeyen, okunmamış bir iz kaldı
- `kagidi_oku(gri, en_yuksek, hane_sayisi, model) -> dict`: `durum`, `nedenler`, `ogrenci_no`, `puanlar`, `yazilan_toplam`,
  `hesaplanan_toplam`, `kutular`, `form`

**Testler**
- [x] Boş form: bütün kutular `None`, durum "Kontrol et"
- [x] Bir, iki ve üç haneli sayılar doğru sayıda parçaya ayrılıyor
- [x] Üst çizgisi kopuk 5 tek rakam sayılıyor, kutu çizgisinin kalıntısı rakam sayılmıyor
- [x] "–" boş sayılıyor, "7,5" yazılınca `iz_var` işaretleniyor
- [x] 20 yapay kâğıtta kutuların en az %90'ı doğru ve fark edilmeden geçen yanlış yok
- [x] Form bulunamazsa "Yeniden çek", soru sayısı farklıysa "Başka form"

## Görev 4: Kontrol kuralları

**Dosyalar:** `kontrol.py`, `testler/test_kontrol.py`

**Verdiği fonksiyon**
- `puanlari_kontrol_et(puanlar, yazilan_toplam, en_yuksek) -> dict`: `durum`, `nedenler`, `hesaplanan_toplam`

**Testler**
- [x] Toplam tutuyorsa "Tamam"; bütün puanlar 0 ve toplam 0 da "Tamam"
- [x] Toplam tutmuyorsa nedende iki sayı da yazıyor (68 ve 63)
- [x] Boş puan, boş toplam ve en yüksek puanı aşan puan "Kontrol et"

## Görev 5: Modeli yeniden eğitmek

**Dosyalar:** `04_model_iyilestirme.ipynb`, `model/rakam_cnn_v2.keras`

- [x] Aynı CNN (121.930 parametre), çoğaltılmış eğitim verisi; ayarlar yalnızca doğrulama verisiyle seçilir
- [x] Eski ve yeni model MNIST testinde, 10 gerçek fotoğrafta ve yapay formlarda karşılaştırılır
- [x] Yeni model MNIST testinde ya da formlarda daha kötüyse eski model kullanılır

## Görev 6: Adım adım gösterim ve gerçek form denemesi

**Dosyalar:** `05_puan_okuma.ipynb`, `ornekler/formlar/`

- [x] Bir kâğıdın fotoğraftan karara kadar bütün adımları resimlerle
- [x] Yazdırılacak 5 deneme formu (PDF) ve doğru değerler (CSV)
- [x] Fotoğraflar klasöre konunca notebook sonucu kendisi hesaplar

## Görev 7: Son kontrol ve belgeler

- [x] Bütün testler ve 01-05 notebook'ları baştan çalışır
- [x] Gerçek kodla yeni ölçüm; README, tasarım ve çalışma notları güncellenir

## Uygularken değişenler

| Plandaki | Yapılan | Neden |
|---|---|---|
| Ağırlık merkezi 28×28'in ortasına (13,5) | 14. piksele | MNIST'in 60.000 görüntüsünde merkez ortalama 14,00 çıktı |
| Kutular hesaplanan yerden kesilir | `kutuyu_oturt()` önce basılı çizgiyi arar | 3,5 mm kıvrık kâğıtta doğru kutu oranı %72'den %96'ya çıktı |
| | `en_iyi_kayma()`: kutunun karşılıklı iki çizgisi de koyu olmalı | Titrek fotoğrafta 7'nin kalın üst çizgisi kutunun çizgisi sanılıyor, rakam yarım kesiliyordu |
| | `cizgiler_yerinde_mi()`: en az iki kutunun çizgisi bulunamazsa "Kâğıt çok kıvrık" | Ortası 4,5 mm'den çok kaymış kâğıtta anlamsız sayılar okunuyordu |
| Kenara yapışık ince parça, kutu çizgisinin kalıntısıdır | Yalnızca kutunun köşesine uzanıyorsa | Kutunun kenarına yazılmış ince bir 1 siliniyordu |
| Yalnızca adaptive eşikleme | Önce görüntü kâğıdın aydınlığına bölünür | Keskin gölgede öğretmene sorulmadan geçen kâğıt %32'den %78'e, karanlıkta %7'den %72'ye çıktı |
| `model_yukle()` | `modelleri_yukle()`: iki model birlikte | Yapışık rakam modeli eklendi (aşağıda) |
| Ayarlar yalnızca doğrulama verisiyle seçilir | 10 gerçek fotoğrafa da bakıldı | Doğrulama oranı en yüksek ayarlar gerçek 4'ü 6 okuyordu. Bu 10 fotoğraf artık bağımsız bir sınav sayılmaz |
| Kontrol yalnızca toplama bakar | İki ek kontrol: yapışık rakam modeli ve ikinci ihtimaller (`supheli_ikili`) | Toplam tuttuğu hâlde yanlış okunan kâğıtlar görüldü. Ayrıntısı tasarımın 5. ve 7. bölümünde |
| | `deneme_formu_uret.py` | Yazdırılacak formlar ve doğru değerleri aynı yerden üretilsin |

## Küçük kararlar

| Karar | Neden | Yanlışsa ne olur? |
|---|---|---|
| Dört işaretin köşeleri en çok 8 piksel şaşıyorsa aynı forma ait sayılır | Doğru dörtlülerde sapma en çok 2,6, iki kâğıt karışınca en az 144 piksel çıktı | Sağlam form reddedilir ya da iki kâğıt karışır |
| Boş kutuda "boş" değil "rakam yok" denir | Kutuda "–" gibi bir işaret olabilir | Yalnızca metin değişir |
| Okunamayan bir iz kâğıdı kontrole düşürür | "7,5" başka bir sayı gibi okunmasın | Lekeli kâğıda boşuna bakılır |
| Üst çizgisi ayrı yazılmış 5 için ayrı kural | Bir denemede sorunlu 37 kutunun 14'ü buydu | Rakamın sağ üstündeki leke rakama katılabilir |
| Birbirine değen rakamlar bölünmez, öğretmene gösterilir | Bölme denemesi değenlerin yarısını yakaladı, tek rakamların %2-6'sını bozdu | Bu kâğıtlara öğretmen bakar |
| İkinci model, yanındaki rakama boydan boya yapışmış "1" için yeniden eğitilmedi | Zorlanmış 500 kâğıtta 5 kez, normal 1.000 kâğıtta hiç görülmedi | Böyle bir kâğıt yanlış geçebilir; bu yüzden görüntüsü ekranda duracak |
| Işık eşitlemede 61 piksellik kernel | 41 piksel, kalın kalemle yazılmış rakamı siliyordu | 6 mm'den dar bir gölge yazı sanılabilir |
| Köşede iki çizgi birden kesime girerse ayrıca temizlenmez | 1.400 boş kutuda hiç görülmedi | Kâğıda boşuna bakılır |
| Her rakama bir kez bakılır | Beş ayrı açıdan bakıp ortalama almak fark yaratmadı | Yok |
| Modeller `predict()` yerine doğrudan çağrılır | Sonuç aynı, kâğıt başına süre 155 ms'den 104 ms'ye indi | Yalnızca hız |

## 2. aşamaya not

Bir kâğıt hiç okunamazsa (örneğin form silik basılmışsa) "Yeniden çek" tek başına yetmez. Ekranda puanlar elle de girilebilmeli.
