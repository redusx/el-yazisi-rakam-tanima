# Uygulama Planı, 2. ve 3. Aşama: Araç ve Öğrenci

**Hedef:** Python bilmeyen bir öğretmenin çift tıklayıp açtığı, fotoğrafları yükleyip Excel not listesini indirdiği araç.

**Yaklaşım:** Ekran (`uygulama.py`) yalnızca gösterir ve düğmeleri dinler. Hangi kâğıdın geçeceğine `kontrol.py` karar verir,
dosya okuma ve yazma `dosyalar.py`'dedir. Böylece kuralların hepsi ekran açılmadan test edilebilir.

**Araçlar:** 1. aşamadakiler, ek olarak Streamlit 1.65.0 (ekran) ve openpyxl 3.1.5 (Excel)

**Tasarım:** [tasarim.md](tasarim.md), bölüm 2, 5, 6, 10 ve 12

**Durum:** Bitti (25 Aralık 2026). 221 test geçiyor. Plandan ayrılan yerler sondaki "Küçük kararlar" tablosunda.

3. aşama (öğrenci eşleştirme) 2. aşamayla birlikte yapılıyor: öğrenci adı hem kontrol ekranına hem Excel'e giriyor, ayrı yapılsa
ikisi de iki kez yazılacaktı.

## Her görevde geçerli kurallar

- Emin olunmayan kâğıt sessizce geçmez. Kontrol edilmemiş satırda hesaplanan toplam boş kalır.
- Fotoğraf, sınıf listesi ve notlar diske yazılmaz. Diske yazılan tek şey, içinde öğrenci bilgisi olmayan sınav tanımıdır.
- Araç yalnızca o bilgisayardan açılır (`localhost`), kullanım istatistiği göndermez, internet istemez.
- Ekrandaki her yazı Türkçe. Hata mesajı ne yapılacağını söyler.
- Repodaki bütün isim, numara ve puanlar uydurma. Commit ve push yok.

## Tasarımda yazmayan ama karşılaşılacak durumlar

| Durum | Beklenen davranış | Testi |
|---|---|---|
| Program kâğıdı hiç okuyamadı ("Yeniden çek") | Öğretmen fotoğrafa bakıp puanları elle yazabilir ya da kâğıdı çıkarıp yenisini yükler | Görev 1, 4 |
| Aynı fotoğraf iki kez yüklendi; telefon bütün fotoğraflara `image.jpg` adını verdi | Aynı içerik bir kez eklenir; aynı adlılar "(2)" ile ayrılır | Görev 4 |
| Öğrenci listede yok (sonradan gelmiş) | Öğretmen numarayı elle yazıp onaylayabilir, satıra "listede yok" düşülür | Görev 1, 4 |
| Listede başlık satırı var, numaralar Excel'de sayı olarak duruyor, CSV Türkçe Windows'tan geliyor | Üçü de okunur | Görev 2 |
| Listede aynı numara iki kez, eksik haneli numara, ilk sütun sıra numarası | Söylenir; eşleştirme bozulmaz | Görev 2 |
| Ad "=" ile başlıyor | Excel'de formül değil yazı olur | Görev 3 |
| Yanlış sınav seçilmiş, kâğıtların hepsi "Başka form" | Ekran bunu tek cümleyle söyler | Görev 4 |

## Görev 1: Öğrenciyi bulma ve son durum

**Dosyalar:** `kontrol.py` (eklenir), `testler/test_ogrenci.py`

**Verdiği fonksiyonlar**
- `ogrenciyi_bul(olasiliklar, numaralar) -> (numara ya da None, kesin mi)`: olasiliklar hane × 10; boş hane eşit olasılıklı
- `kagitlari_degerlendir(kagitlar, soru_sayisi, liste) -> list[dict]`: her kâğıdın son durumu. Kâğıt: `dosya`, `okuma` (`kagidi_oku`
  sonucu), `karar` (öğretmenin onayı ya da None). Satır: `dosya`, `ogrenci_no`, `ad`, `puanlar`, `yazilan_toplam`,
  `hesaplanan_toplam`, `durum`, `nedenler`, `not`
- `karari_kontrol_et(karar, en_yuksek, hane_sayisi, onaylananlar) -> list[str]`: öğretmenin girdiği değerlerdeki eksikler
- `eksik_ogrenciler(satirlar, liste) -> list[dict]`

**Testler**
- [x] İkinciden 55 kattan az olası öğrenci kesin sayılmaz; hanelerden biri %1'in altındaysa kesin sayılmaz
- [x] Tek hanesi yanlış okunan numara, listedeki doğru öğrenciye gider
- [x] Aynı öğrenciye denk gelen iki kâğıt kontrole düşer; biri onaylanınca öteki kontrolde kalır
- [x] Onayda toplam tutmuyorsa "Toplama hatası", değer değiştiyse "Elle düzeltildi", yoksa "Tamam"
- [x] Liste yokken numara "doğrulanmadı" diye işaretlenir

## Görev 2: Sınav tanımı ve sınıf listesi

**Dosyalar:** `dosyalar.py`, `form.py` (`fotograf_coz(veri)` ayrılır), `testler/test_dosyalar.py`

**Verdiği fonksiyonlar**
- `sinav_kaydet(ad, en_yuksek, hane_sayisi, klasor)`, `sinavlari_oku(klasor)` (en yeni önce), `sinav_sil(sinav, klasor)`
- `sinif_listesi_oku(dosya_adi, veri, hane_sayisi) -> (liste, uyarilar)`; okunamazsa `DosyaHatasi(mesaj)`

## Görev 3: Excel

**Verdiği fonksiyon:** `excel_yap(satirlar, soru_sayisi) -> bytes`

**Testler**
- [x] Sütunlar tasarımın 6. bölümündeki sırada; kontrol edilmemiş satırda hesaplanan toplam boş
- [x] Baştaki sıfır kaybolmaz; "=" ile başlayan ad yazı olarak kalır

## Görev 4: Ekran

**Dosyalar:** `uygulama.py`, `.streamlit/config.toml`, `oku.py` (kutunun yeri sonuca eklenir), `testler/test_uygulama.py`

İki sekme, çünkü araç iki ayrı günde kullanılıyor:

```text
[ Sınavdan önce: form hazırla ]   [ Sınavdan sonra: kâğıtları oku ]

 Sınav [ ... ]      Fotoğraflar [ ... ]      Sınıf listesi [ ... ]

 40 kâğıt: 27 tamam, 13 kontrol bekliyor                     [ Excel'i indir ]

 IMG_07.jpg: Toplam tutmuyor ...
 [ numara satırının görüntüsü ]              Öğrenci [ 210706014  Ayşe Örnek ]
 [ Soru 1 ] [ Soru 2 ] [ Soru 3 ] [ Soru 4 ] [ Soru 5 ] [ Toplam ]   <- kâğıttan kesilmiş kutular
 [   12   ] [   18   ] [    7   ] [   20   ] [   11   ] [   63   ]   <- okunan değerler, düzeltilebilir
 [ Kâğıtta toplama hatası var, 68 olarak kaydet ]   [ Sonra bak ]   [ Fotoğrafı çıkar ]
```

Her okunan sayı, kâğıttan kesilmiş kutusunun tam altında durur. Şüpheli kutu, öğretmenin yaptığı gibi kırmızı kalemle daire içine
alınır; modelin emin olmadığı kutu fosforlu kalemle boyanır.

**Testler:** Streamlit'in test aracıyla (`AppTest`), gerçek modeller ve yapay kâğıtlarla: sınav oluşturma, form indirme,
fotoğraf yükleme, onaylama, çıkarma, elle girme ve sonuçtaki satırlar.

## Görev 5: Çift tıklamayla açma

**Dosyalar:** `baslat.command` (Mac), `baslat.bat` (Windows), `requirements.txt`, `.gitignore`

Kurulu ortam varsa onu kullanır, yoksa ilk açılışta kurar. Mac'te denenir; Windows dosyası burada denenemiyor.

## Görev 6: Baştan sona deneme, ölçüm, belgeler

- [x] Araç tarayıcıda baştan sona kullanılır: sınav tanımlama, 12 kâğıt, sınıf listesi, kontrol, Excel
- [x] Puan ve öğrenci kontrolü birlikte 1.000 yeni yapay kâğıtta ölçülür
- [x] Bütün testler geçer; README, tasarım ve çalışma notları güncellenir

Sonuçlar: [tasarim.md](tasarim.md), bölüm 7, "Öğrenci eşleştirme"

## Küçük kararlar

| Karar | Neden |
|---|---|
| Liste okuma ve Excel, `kontrol.py` yerine yeni `dosyalar.py`'de | `kontrol.py`'de yalnızca kurallar kalsın, dosya açmadan test edilsin |
| Kesinleşmeyen öğrenci seçili gelmez, yalnızca önerilir | Öğretmen bakmadan onaylarsa not başkasına yazılırdı |
| Toplam tutmayınca düğme "Sayılar aynı, toplama hatası var: 68 olarak kaydet" der ve öne çıkmaz | Program yanlış okumuş da olabilir. Tarayıcı denemesinde mavi düğme, yanlış okunan 43'ü onaylamaya davet ediyordu |
| Öğretmen bir puanı değiştirip hemen düğmeye basarsa basış sayılmaz | Görmediği bir toplamı onaylamasın |
| Okunan fotoğraflar yükleme alanından kaldırılır | Alan 40 dosya adıyla dolmasın; çıkarılan kâğıt geri gelmesin |
| Sınav dosyasının adı kayıt anıdır | Sınav adında "/" gibi, dosya adında olamayan işaretler bulunabilir |
| HEIC fotoğraf açılmaz, ne yapılacağı söylenir | Bir paket daha gerekirdi. Öğretmenler sık karşılaşırsa eklenebilir (`pillow-heif`) |
| Kurulum bitince `requirements.txt`'nin bir kopyası `.ortam` içine konur | Yarım kalan kurulum ya da değişen paket listesi böyle anlaşılır, kurulum yeniden yapılır |

## Bilinen eksikler

- `baslat.bat` Windows'ta denenmedi.
- Aynı soru sayısındaki iki sınavın formu birbirinden ayırt edilemez: işaretler yalnızca soru sayısını taşır.
- Sayfa yanlışlıkla kapanırsa kontrol edilenler kaybolur, fotoğrafları yeniden yüklemek gerekir. Diske öğrenci bilgisi yazılmamasının
  bedeli bu.
