# Sınav Kâğıdı Puan Okuyucu

**Dijital Görüntü Çözümleme dersi final projesi**

Öğretmen soru puanlarını ve toplamı hazır bir forma elle yazıyor. Araç formun telefonla çekilmiş fotoğrafından puanları okuyor,
topluyor, kâğıtta yazan toplamla karşılaştırıyor ve sınıfın not listesini Excel olarak veriyor. Amaç, elle toplarken ve not
girerken yapılan hataları yakalamak.

Fotoğraf **klasik görüntü işleme** ile temizleniyor, rakamları bir **Evrişimli Sinir Ağı (CNN)** okuyor.

![Aracın ekranı: toplamı yanlış yazılmış bir kâğıt](docs/gorseller/ekran.png)

Ekrandaki kâğıtta puanların toplamı 63, ama öğretmen 64 yazmış. Araç toplam kutusunu kırmızı kalemle daire içine alıp öğretmene
soruyor. Emin olmadığı hiçbir notu listeye kendiliğinden yazmıyor.

## Nasıl Kullanılır?

1. **Aç:** Mac'te `baslat.command`, Windows'ta `baslat.bat` dosyasına çift tıkla ([kurulum](#kurulum-ve-çalıştırma)). Araç tarayıcıda açılır.
2. **Sınavı tanımla:** Adını, soru sayısını ve her sorunun en yüksek puanını yaz. Formu indirip sınavın ilk sayfasının başına koy.
3. **Puanla:** Numarayı öğrenci, soru puanlarını ve toplamı sen yazarsın.
4. **Yükle:** Her kâğıdın fotoğrafını (JPG ya da PNG) ve istersen sınıf listesini (Excel ya da CSV) seç.
5. **Kontrol et:** Araç yalnızca emin olmadığı kâğıtları sorar. Okunan her sayı, kâğıttan kesilmiş kutusunun altında durur.
6. **Excel'i indir.**

Her şey öğretmenin bilgisayarında çalışır: fotoğraflar, sınıf listesi ve notlar internete gönderilmez, diske de kaydedilmez.

## Nasıl Çalışır?

![Solda fotoğraf, sağda düzeltilmiş form ve okunan puanlar](ciktilar/puan_okuma.png)

```
Fotoğraf → Formu bul → Düzelt → Kutuları kes → Eşikle → Rakamlara ayır → 28×28 → CNN → Toplamı kontrol et
```

**Durum:** Araç baştan sona çalışıyor. İlk 5 gerçek form denendi. Sırada daha çok gerçek kâğıtla ölçüm ve öğretmenlerin denemesi var.

## Sonuçlar

### Gerçek kâğıtla ilk deneme

Elle doldurulup telefonla çekilen 5 form, kod değiştirilmeden okutuldu.

| Ne ölçüldü? (28 Aralık) | 5 gerçek form |
|---|---|
| Bulunup düzeltilen form | 5 / 5 (ikisi yan çekilmiş, üçünde gölge var) |
| Doğru okunan puan ve toplam kutusu | **32 / 35** (%91,4) |
| Doğru okunan öğrenci numarası hanesi | **45 / 45** |
| Fark edilmeden geçen yanlış okuma | **0** (üç yanlış da öğretmene soruldu) |
| Bilerek konan toplama hatası (76 yerine 67) | Yakalandı |

5 form küçük bir sayıdır ve hepsi mavi kalemle dolduruldu; bu bir ilk denemedir, genel başarı oranı değildir.

Hangi kutuda ne yazıyordu, program ne okudu: [ornekler/sonuc_kontrolu.pdf](ornekler/sonuc_kontrolu.pdf)

### Bilgisayarda üretilen 1.000 kâğıt

| Ne ölçüldü? | Yapay kâğıt | Sonuç |
|---|---|---|
| Doğru okunan puan kutusu | 1.000 | **%97,4** |
| Öğretmene sorulmadan geçen kâğıt | 1.000 | %78,6 (kalanını öğretmen kontrol eder) |
| Fark edilmeden geçen yanlış okuma | 1.000 | **1** |
| Yakalanan toplama hatası (1-10 puan) | 500 | **498** |
| En kötü durumda fark edilmeden geçen yanlış okuma | 500 | 3 |
| Puanı da öğrencisi de sorulmadan geçen kâğıt (60 kişilik liste) | 1.000 | %73,2 |

Fark edilmeyen o tek kâğıtta iki okuma hatası birbirini götürdü: 3 ve 6 yazan iki kutu 5 ve 4 okundu, toplam değişmedi. Bu yüzden
"Tamam" denen kâğıtların görüntüsü de ekranda durur.

En kötü durum: rakamlar birbirine değecek kadar sık yazılmış ve öğretmen de eldeyi unutup 10 eksik toplamış.

**Öğrenciyi bulma:** Aynı sınıfın numaraları çoğu zaman yalnızca son hanelerde farklıdır, tek yanlış rakam notu başkasına yazabilir.
Araç bu yüzden okunan numarayı listede aramak yerine, listedeki her öğrencinin ne kadar olası olduğunu hesaplar. Ardışık numaralı
60 kişilik sınıflarda numarayı düz aramak kâğıtların %1,44'ünü yanlış öğrenciye yazıyor, bu kural %0,40'ını. Aynı öğrenciye denk
gelen iki kâğıt da öğretmene sorulunca oran, bütün sınıfın canlandırmasında en çok %0,06'ya iniyor.

Bu kâğıtları bilgisayar üretti: rakamlar MNIST'in test bölümünden, gölge ve eğiklik sonradan eklendi. Ayrıntılar: [docs/tasarim.md](docs/tasarim.md), bölüm 7

### Tek rakam okuma (projenin ilk hâli)

Proje, kâğıttaki tek bir rakamı tanıyan bir sistem olarak başladı. Puan okuyucu bunun üzerine kuruldu.

| Veri | Doğruluk |
|---|---|
| MNIST test seti (10.000 görüntü), ilk model | %98,78 |
| MNIST test seti (10.000 görüntü), şimdi kullanılan model | **%99,17** |
| Telefonla çekilmiş el yazısı rakamlar (10 fotoğraf), ilk model | 9/10 |

![Gerçek fotoğraflarda tahminler](ciktilar/gercek_tahminler.png)

Adım adım, resimlerle: [05_puan_okuma.ipynb](05_puan_okuma.ipynb) · Tasarım: [docs/tasarim.md](docs/tasarim.md)

## Sorunun Dayandığı Araştırma

| Bulgu | Kaynak |
|---|---|
| İngiltere'de OCR sınav kurumunun 2011 yazı sınavlarında **1.370 toplama hatası** bulundu, **251 not** değişti. İmha edilmemiş yaklaşık 98 bin kâğıtta 991 hata doğrulandı: yaklaşık 100 kâğıtta 1 (kâğıtlar rastgele seçilmemişti). | [Ofqual, 2012](https://dera.ioe.ac.uk/15451/1/2012-09-11-ocr-clerical-errors-summer-2011-exams.pdf), par. 6 ve 49 |
| AQA sınav kurumunun Manchester ofisinde, 2001 yazında A level okuyucularının %38'i, GCSE okuyucularının %70'i puanları toplarken ya da kaydederken hata yaptı. | [Meadows ve Billington, 2005](https://assets.publishing.service.gov.uk/media/5a820a57e5274a2e87dc0d5a/0505_Meadows_and_Billington_CERP_RP.pdf), s. 66-67 |
| Hindistan'ın Gujarat eyaletinde 2022 ve 2023 sınavlarında puanları yanlış toplayan **9.218 öğretmene** ceza kesildi. | [Vibes of India, 2024](https://www.vibesofindia.com/over-9000-teachers-in-gujarat-slapped-with-rs-1-54-crore-for-wrong-evaluation/) |
| Türkiye'de incelenen üç üniversite biriminde böyle bir hata, not ilan edildikten sonra 5-7 iş günü içinde itiraz edilirse düzeltiliyor. | [Siirt Ü.](https://resmigazete.gov.tr/eskiler/2025/10/20251013-6.htm), [ESOGÜ](https://mmf.ogu.edu.tr/Sayfa/Index/87/sinavlara-itiraz-ve-degerlendirme), [Konya Teknik Ü.](https://www.ktun.edu.tr/Dosyalar/1006/files/TBMY%E2%80%90IA%E2%80%905_00_033_Maddi%20Hata%20(S%C4%B1nava%20%C4%B0tiraz)%20%C4%B0%C5%9Flemleri%20%C4%B0%C5%9F%20Ak%C4%B1%C5%9F%20%C5%9Eemas%C4%B1(1).pdf) |
| Bilinen çözüm, toplamayı bilgisayara yaptırmak. Ofqual'ın incelediği diğer kurumlardan üçü böyle çalışıyordu. | [Ofqual, 2012](https://dera.ioe.ac.uk/15451/1/2012-09-11-ocr-clerical-errors-summer-2011-exams.pdf), par. 27 |

Türkiye'de bu hatanın ne sıklıkta olduğunu ölçen bir çalışma bulunamadı. Sayıların sınırları, benzer çalışmalar ve bütün
kaynaklar: [docs/arastirma.md](docs/arastirma.md)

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
| Formda gölgeyi giderme (closing), sayıyı rakamlara ayırma (bağlı parçalar) | Hafta 4-5 |
| Formdaki kutunun basılı çizgisini arama | Hafta 7 |
| Eğik çekilmiş formu düzeltme (perspektif) | Hafta 3'teki döndürmenin devamı |
| Formun köşelerini bulma (ArUco işaretleri) | Derste yoktu |

## Kod Nerede?

Fotoğraftan puana kadar olan işin tamamı **dört kısa dosyada**:

| Dosya | Tek cümleyle işi |
|---|---|
| [form.py](form.py) | Fotoğraftaki formu bulur, yamukluğunu düzeltir, kutuları keser |
| [on_isleme.py](on_isleme.py) | Bir rakamı, CNN'in beklediği 28×28'lik resme dönüştürür |
| [oku.py](oku.py) | Kutudaki sayıyı rakamlara ayırır, CNN'e sorar, sonucu birleştirir |
| [kontrol.py](kontrol.py) | Puanları toplar, kâğıtta yazan toplamla karşılaştırır |

Okumaya `oku.py` içindeki `kagidi_oku` fonksiyonundan başlayın: bütün adımlar orada sırayla çağrılır.

```
sinav-kagidi-puan-okuyucu/
├── form.py, on_isleme.py, oku.py, kontrol.py   → Programın kendisi
├── 01_on_isleme.ipynb          → Fotoğrafı MNIST formatına (28×28) getiren ön işleme adımları
├── 02_model_egitimi.ipynb      → MNIST veri setiyle CNN eğitimi
├── 03_tahmin.ipynb             → Kendi el yazısıyla uçtan uca test
├── 04_model_iyilestirme.ipynb  → Modeli iyileştirme, eski modelle karşılaştırma
├── 05_puan_okuma.ipynb         → Sınav formunun adım adım okunması
├── baslat.command, baslat.bat  → Aracı açar (Mac, Windows)
├── arayuz/                     → Öğretmenin gördüğü taraf; görüntü işleme yok
│   ├── uygulama.py             → Ekran (Streamlit)
│   ├── form_ciz.py             → Yazdırılacak boş formu çizer
│   ├── ogrenci.py              → Okunan numarayı sınıf listesindeki öğrenciyle eşleştirir
│   └── dosyalar.py             → Sınav tanımı, sınıf listesi ve Excel
├── yapay_ornek/                → Denemeler için bilgisayarda kâğıt ve rakam görüntüsü üretir
├── ornekler/
│   ├── sentetik/               → Yapay üretilmiş test görüntüleri
│   ├── gercek/                 → Telefonla çekilmiş gerçek el yazısı fotoğrafları
│   ├── formlar/                → 5 gerçek form: boş hâli (PDF), doldurulmuş fotoğrafları, yazılan değerler
│   ├── deneme_sinavi/          → Aracı denemek için: bilgisayarda üretilmiş 12 kâğıt ve uydurma sınıf listesi
│   └── sonuc_kontrolu.pdf      → Kâğıtta yazan ile programın okuduğu, yan yana
├── model/                      → Eğitilmiş modeller
├── ciktilar/                   → Notebook'ların kaydettiği görseller
├── docs/                       → Tasarım ve sorunun araştırması
└── .streamlit/                 → Ekranın renkleri ve ayarları
```

## Kurulum ve Çalıştırma

### Aracı kullanmak için

1. **Python 3.12** yoksa [python.org](https://www.python.org/downloads/) adresinden kur (3.10, 3.11 ve 3.13 de olur).
2. Bu repoyu **Code → Download ZIP** ile indirip aç.
3. Mac'te `baslat.command`, Windows'ta `baslat.bat` dosyasına çift tıkla.

İlk açılışta gereken paketler bu klasördeki `.ortam` klasörüne kurulur: internet, yaklaşık 2 GB yer ve birkaç dakika gerekir.
Sonraki açılışlarda internet gerekmez.

- **Mac "açılamadı" derse:** Sistem Ayarları → Gizlilik ve Güvenlik → en altta **Yine de Aç**. Bu soru yalnızca ilk açılışta çıkar.
- **Mac'te Apple işlemci (M1 ve sonrası) gerekir**, çünkü kullanılan TensorFlow sürümünün Intel işlemcili Mac paketi yok.
- `baslat.command` hiçbir şeyin kurulu olmadığı bir klasörde baştan denendi. `baslat.bat` **henüz Windows'ta denenmedi**.
- **Fotoğrafları doğrudan telefondan yüklemek için** araç
  `python -m streamlit run arayuz/uygulama.py --server.address=0.0.0.0` ile açılır ve telefonda ekrana yazılan "Network URL" adresine
  girilir. Dikkat: bu sırada aynı ağdaki başkaları da adrese ulaşabilir, telefonda yapılanlar da bilgisayardaki sayfada görünmez.

### Hazır örneklerle denemek için

1. Aracı aç, adını yazıp sınavı kaydet. Soru sayısı (5), puanlar (20'şer) ve numara uzunluğu (9 hane) hazır gelir.
2. **Sınavdan sonra: kâğıtları oku** sekmesinde `ornekler/deneme_sinavi/` klasöründeki 12 fotoğrafı ve `sinif_listesi.xlsx` dosyasını seç.
   Aralarında toplaması yanlış, köşesi kesik, gölgeli ve iki kez çekilmiş kâğıtlar var.
3. Gerçek kâğıt için `ornekler/formlar/` klasöründeki `form_1.jpg` - `form_4.jpg` aynı sınavla okunur. `form_5.jpg` 10 soruludur:
   onun için 10 soruluk ayrı bir sınav tanımla.

### Notebook'lar için

```bash
conda create --name dgc_proje python=3.10 -y
conda activate dgc_proje
pip install -r requirements.txt
python -m ipykernel install --user --name dgc_proje
```

Ardından notebook'ları sırasıyla (01 → 05) Jupyter'de açıp `dgc_proje` çekirdeğiyle çalıştırın. Eğitilmiş modeller repoda
olduğu için 03 ve 05, eğitim notebook'ları çalıştırılmadan da açılabilir.

**Kendi formunla denemek için:** `ornekler/formlar/deneme_formlari.pdf` yazdırılıp doldurulur, her sayfanın fotoğrafı aynı klasördeki
`form_1.jpg`, `form_2.jpg` … dosyalarının yerine konur, yazılan değerler `dogru_degerler.csv` dosyasına girilir ve 05 notebook'unun
10. bölümü çalıştırılır.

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
  4'lerden çok 6'lara benziyor.
  - *Düzeltme (24 Aralık):* O gün hatayı yalnızca yazı stiline bağlamıştık. 4. aşamada rakamın 28×28 içinde MNIST'tekinden
    farklı bir yere konduğu görüldü. Yeri düzeltilince aynı model bu 4'ü de doğru okudu (%77 olasılıkla).

**Sistemin sınırları:** Fotoğrafta tek rakam olmalı ve rakam görüntünün kenarına değmemeli; MNIST'ten çok farklı
yazı stillerinde (kıvrık 4, çizgili 7) hata olasılığı artar.

**Geliştirme fikirleri:** Kendi el yazısı örnekleriyle ek eğitim (fine-tuning), eğitimde veri artırma
(data augmentation), tek fotoğrafta birden fazla rakam okuma. (Son ikisi 4. aşamada yapıldı.)

### 4. Aşama (24 Aralık): Sınav formunu okuma
- `form.py`, `oku.py`, `kontrol.py`: fotoğraftaki formu bulup düzelten, kutulardaki sayıları okuyan ve toplamı kontrol eden kod
- `04_model_iyilestirme.ipynb`:
  - Rakamı ağırlık merkezine göre yerleştirmek: aynı model, yeniden hazırlanan doğrulama rakamlarında **%94,45 → %98,75**
  - Çoğaltılmış veriyle yeniden eğitim: MNIST testinde **%98,78 → %99,17**
  - Birbirine değen rakamları fark eden ikinci, küçük bir CNN
- `05_puan_okuma.ipynb`: bir kâğıdın bütün adımları, zor fotoğraflar (gölge, karanlık, WhatsApp) ve gerçek form denemesi
- Ölçerken bulunan ve düzeltilen üç sorun:
  - **Keskin gölge ve karanlık:** Gölgenin kenarı yazı sanılıyordu. Eşiklemeden önce görüntü, kâğıdın closing ile bulunan
    aydınlığına bölünüyor.
  - **Kıvrık kâğıt ve titrek fotoğraf:** Kutular bazen yanlış yerden kesiliyordu. Program artık her kutunun karşılıklı iki basılı
    çizgisini birlikte arıyor.
  - **Birbirine değen rakamlar:** 18, değen uçları yüzünden 8 okundu; öğretmenin toplama hatası da aynı büyüklükte olduğu için
    toplam tuttu. İkinci CNN bunların çoğunu yakalıyor.

### 5. Aşama (25 Aralık): Öğretmenin kullanacağı araç
- `uygulama.py`: tarayıcıda açılan ekran. Şüpheli kutu kırmızı kalemle daire içine alınıyor, modelin emin olmadığı kutu fosforlu
  kalemle boyanıyor; öğretmen onaylıyor ya da düzeltiyor
- `ogrenci.py`: kâğıdı sınıf listesindeki öğrenciyle eşleştiren kural; aynı öğrenciye iki kâğıt denk gelirse öğretmene soruluyor
- `dosyalar.py`: sınav tanımı, sınıf listesini okuma ve Excel çıktısı. Kontrol edilmemiş satırda toplam boş kalıyor
- `baslat.command` ve `baslat.bat`: çift tıklayınca gerekeni kurup aracı açan dosyalar
- Denerken bulunan ve düzeltilen iki sorun:
  - **Son yazılan puan kayboluyordu:** Öğretmen puanı yazıp hemen "Sınavı kaydet"e basınca eski değer kaydediliyordu.
  - **Yanlış okumayı onaylatan düğme:** Toplam tutmadığında öne çıkan mavi düğme "toplama hatası var" diyordu, oysa program
    yanlış okumuş da olabilir. Artık önce "Sayılar kâğıttakiyle aynı mı?" diye soruluyor, düğme de öne çıkmıyor.

### 6. Aşama (27 Aralık): Kodu sadeleştirme
- Fotoğraftan puana giden kod dört dosyada toplandı ve 847 satırdan 319 satıra indi. Ekran ve Excel ile ilgili her şey `arayuz/`
  klasörüne ayrıldı.
- Az işe yarayan kurallar çıkarıldı. Bunlardan biri, birbirini götüren iki okuma hatasını yakalayan kuraldı: böyle bir hata
  1.000 kâğıtta bir görülüyor, kural ise kodun en zor anlaşılan parçasıydı.
- 04 ve 05 notebook'ları yeni kodla baştan çalıştırıldı; yukarıdaki sonuç tablosu yeni kodla, yeni üretilen kâğıtlarda ölçüldü.
  Eski kod da aynı kâğıtlarda çalıştırıldı, sonuçlar neredeyse aynı (karşılaştırma: [docs/tasarim.md](docs/tasarim.md), bölüm 7).

### 7. Aşama (28 Aralık): Gerçek kâğıtla ilk deneme
- 5 form elle dolduruldu, telefonla çekildi ve kod değiştirilmeden okutuldu: 35 kutunun 32'si doğru, yanlış okunan üç kutu da
  öğretmene soruldu
- Yanlışların nedenleri: kalemin atlamasıyla ikiye bölünen 1, birbirine değen 2 ile 0, dar yazılmış 4
  (ayrıntı: [docs/tasarim.md](docs/tasarim.md), bölüm 7)
