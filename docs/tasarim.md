# Tasarım: Sınav Kâğıdı Puan Okuyucu

> **Durum:** onaylandı (24 Aralık 2026) · 1., 2. ve 3. aşamanın kodu yazıldı (25 Aralık), kod
> sadeleştirildi (27 Aralık) · 5 gerçek formla ilk deneme yapıldı (28 Aralık)
> **Sorunun kaynakları:** [arastirma.md](arastirma.md)

## 1. Ne yapacağız, neden?

Öğretmen, sınav kâğıdının başına soru puanlarını ve toplamı elle yazar. Araç, bu tablonun telefonla çekilmiş
fotoğrafından puanları okur, toplar, kâğıtta yazan toplamla karşılaştırır ve sınıfın not listesini Excel olarak verir.

- **Kime yarar:** Kâğıtla sınav yapan öğretmene ve puanı yanlış toplanabilecek öğrenciye.
- **Neyi çözer:** Yanlış toplamayı ve puanları listeye elle geçirme işini.
- **Ne yapmaz:** Cevapları değerlendirmez, not vermez. Puanı öğretmen verir, son sözü de o söyler.

Şunlardan biri olursa proje başarısız sayılır:
- Şüpheli bir notun öğretmene gösterilmeden listeye yazılması
- Öğrenci bilgisinin internete gönderilmesi
- Nasıl çalıştığı adım adım gösterilemeyen bir kod

## 2. Nasıl kullanılacak?

1. **Sınavı tanımla:** Sınav adı, soru sayısı (1-10), her sorunun en yüksek puanı, öğrenci numarasının hane
   sayısı (4-12, varsayılan 9). Toplamın üst sınırı, soruların en yüksek puanlarının toplamıdır.
2. **Formu indir:** Word'e eklenecek resim (PNG) ya da hazır A4 sayfası (PDF). Form, sınavın ilk sayfasının başına konur.
3. **Sınavı yap ve puanla:** Numarayı öğrenci, puanları ve toplamı öğretmen yazar.
4. **Yükle:** Her kâğıt için bir fotoğraf (JPG veya PNG, hepsi birlikte seçilebilir) ve sınıf listesi (Excel veya CSV;
   ilk iki sütun numara ve ad soyad). Hane sayısı tutmayan numaralar yüklerken bildirilir.
5. **Kontrol et:** Önce şüpheli kâğıtlar gelir. Öğretmen görüntüye bakar, okunan değeri onaylar ya da
   düzeltir, gerekirse öğrenciyi listeden seçer veya iki kez çekilmiş kâğıdı çıkarır.
6. **Excel'i indir.**

Kontrol ekranı (yapay kâğıt, uydurma öğrenci):

![Kontrol ekranı](gorseller/ekran.png)

Okunan her sayı, kâğıttan kesilmiş kutusunun tam altında durur. Şüpheli kutu kırmızı kalemle daire içine alınır, modelin emin
olmadığı kutu fosforlu kalemle boyanır.

Sınıf listesi yüklenmezse araç yine çalışır, ama okunan numara "doğrulanmadı" diye işaretlenir ve ad soyad boş kalır.

## 3. Form

![Örnek form](gorseller/ornek_form.png)

- **Ölçü:** 180 × 46 mm. En-boy oranı korunarak küçültülebilir; rahat yazmak için genişlik en az 160 mm olmalı.
- **Köşeler:** Dört **ArUco işareti** (QR koda benzeyen, OpenCV'nin hazır tanıdığı kareler). Program bunlardan formun
  yerini, hangi yöne döndüğünü ve kaç soruluk olduğunu anlar. İşaret numarası = (soru sayısı − 1) × 4 + köşe sırası
  (sol üst 0, sağ üst 1, sağ alt 2, sol alt 3).
- **Öğrenci numarası:** Her rakama ayrı bir kutu (10 × 11 mm).
- **Puanlar:** Soru başına bir kutu, en fazla 20 mm genişlikte; soru sayısı arttıkça daralır. "Toplam" kutusu 1,5 kat geniş.
- **Yazma kuralı:** Tam sayı yazılır, rakamlar birbirine değmez, sıfır puan için "0" yazılır. Boş kutu kontrole düşer.

## 4. Fotoğraftan puana

| # | Adım | Nasıl | Ders konusu |
|---|---|---|---|
| 1 | Griye çevirme | Fotoğraf gri seviyede okunur | Hafta 2 |
| 2 | Formu bulma | Dört ArUco işareti aranır | Yeni konu |
| 3 | Düzeltme | İşaretlerin köşelerinden perspektif düzeltilir, form 1800 × 460 piksele getirilir (10 piksel = 1 mm) | Hafta 3'ün devamı, yeni konu |
| 4 | Kutuları kesme | Yerleri bilinir; kâğıt kıvrıksa kutu 3 mm'ye kadar kaydırılıp basılı çizgisine oturtulur. Kutu çizgisi girmesin diye 1 mm içeriden kırpılır | Hafta 2, 7 |
| 5 | Eşikleme | Kâğıdın aydınlığı closing ile bulunup görüntü ona bölünür (keskin gölge ve karanlık için), sonra adaptive eşikleme | Hafta 4-5, 10 |
| 6 | Rakamlara ayırma | Bağlı parçalar soldan sağa sıralanır, lekeler atılır. 5'in ayrı yazılmış üst çizgisi gövdesine katılır. Numara kutusunda bütün parçalar tek rakamdır | Hafta 4-5 |
| 7 | 28×28'e getirme | `on_isleme.py`'deki kareye tamamlama, kalınlaştırma ve küçültme; ek olarak ağırlık merkezine göre ortalama | Hafta 3-6 |
| 8 | Rakamı tanıma | CNN, her rakam için 0-9 olasılığı verir. İkinci, küçük bir CNN parçada birbirine değen rakamlar olup olmadığına bakar | Hafta 11-12 |
| 9 | Kontrol | Bölüm 5'teki kurallar | |

**Rakam modeli:** İlk aşamadaki CNN'in aynısı (121.930 parametre). Eğitim verisine rastgele döndürülmüş, boyutu değiştirilmiş, yana
yatırılmış ve kaydırılmış kopyalar eklendi. Kural baştan konmuştu: yeni model MNIST testinde ya da formlarda eskisinden kötü
çıkarsa eski model kullanılacaktı. İkisinde de daha iyi çıktığı için `model/rakam_cnn_v2.keras` kullanılıyor. Eski model ve
01-03 notebook'ları değişmedi.

**Yapışık rakam modeli:** "Bu parça tek rakam mı, birbirine değen rakamlar mı?" sorusunu cevaplayan küçük bir CNN (30.465
parametre, `model/yapisik_cnn.keras`). Okunan puanı değiştirmez, yalnızca kâğıdı "Kontrol et"e düşürür. 1. aşamadaki ölçümde
görülen bir açık yüzünden eklendi (bölüm 5).

İki modelin eğitimi: `04_model_iyilestirme.ipynb`

## 5. Kontrol kuralları

| Durum | Ne zaman? | Öğretmene ne denir? |
|---|---|---|
| **Yeniden çek** | Fotoğrafta tam dört işaret yok ya da dosya açılamadı | "Fotoğrafta tek form olmalı ve dört köşesi de görünmeli. Yeniden çek." |
| **Başka form** | Formdaki soru sayısı, seçilen sınavınkinden farklı | "Bu form 5 soruluk, seçtiğin sınav 10 soruluk" |
| **Kontrol et** | Boş kutu, birbirine değen rakamlar, en yüksek puanı aşan puan, tutmayan toplam, okunamayan numara, kesinleşmeyen öğrenci ya da aynı öğrenciye denk gelen iki kâğıt | Nedeni ve ilgili kutunun görüntüsü |
| **Tamam** | Hiçbiri yoksa | Listede kutuların görüntüsüyle birlikte durur, istenirse düzeltilir |

**Toplam tutmazsa** ya program yanlış okumuştur ya da öğretmen yanlış toplamıştır. Buna öğretmen görüntüye bakarak karar
verir. Listeye her zaman onaylanan soru puanlarının toplamı yazılır. Kâğıttaki toplam farklıysa satıra "Toplama hatası:
63 → 68" notu düşülür.

**Toplam tutsa bile** kâğıt yanlış okunmuş olabilir. Bunun iki yolu var:

1. **Öğretmenin hatası ile programınki aynı büyüklükte.** 18'in 1'i 8'e değerse program tek rakam görüp 8 okur, yani 10 eksik
   bulur. Öğretmen de toplarken eldeyi unutup 10 eksik yazdıysa toplam tutar. Bunların çoğunu yapışık rakam modeli yakalar.
2. **İki okuma hatası birbirini götürmüş.** 15 + 3 = 18 yerine 16 + 2 = 18 de tutar. Son ölçümde 1.000 kâğıdın 1'inde oldu.
   İlk sürümde bunun için de bir kural vardı; seyrek işe yarayıp kodu zorlaştırdığı için 27 Aralık'ta çıkarıldı.

**Öğrenciyi bulma:** Aynı sınıfın numaraları çoğu zaman yalnızca son hanelerde farklıdır. Bu yüzden tek bir yanlış rakam,
notu başka bir öğrenciye yazabilir. Program numarayı düz aramak yerine listedeki her öğrenci için modelin hane
olasılıklarını çarpar ve en olası öğrenciyi seçer. Şu üç şarttan biri sağlanmazsa kâğıt kontrole düşer:

1. Seçilen öğrenci, ikinci sıradakinden en az 55 kat daha olası.
2. Model, seçilen numaranın her hanesine en az %1 olasılık vermiş. (Listede olmayan numarayı yakalar.)
3. Aynı öğrenciye başka bir kâğıt denk gelmemiş.

Kesinleşmeyen öğrenci yalnızca önerilir: adı "en yakını" diye yazılır, seçim kutusunda ilk sırada durur, ama seçili gelmez ve Excel'e
geçmez. Öğretmen numaraya bakıp kendisi seçer.

**Düşük güvenli rakam** ekranda sarı gösterilir, ama kâğıt yalnızca bu yüzden kontrole düşmez. Nedeni bölüm 7'de.

## 6. Excel çıktısı

| Öğrenci no | Ad soyad | S1 … Sn | Hesaplanan toplam | Kâğıttaki toplam | Durum | Fotoğraf |
|---|---|---|---|---|---|---|
| 210706014 | Ayşe Örnek | 12 … 11 | 68 | 63 | Toplama hatası: 63 → 68 | IMG_07.jpg |

- **Durum değerleri:** Tamam · Elle düzeltildi · Toplama hatası · Kontrol bekliyor · Kâğıt yok
- Kontrol edilmemiş satırda hesaplanan toplam **boş** bırakılır; yanlış bir not farkında olmadan kopyalanamaz.
- Listede olup kâğıdı bulunmayan öğrenciler sona "Kâğıt yok" diye eklenir.

## 7. Ön deneme: çalışacağını nereden biliyoruz?

Koda başlamadan önce geçici bir denemeyle fikrin işleyip işlemediğine bakıldı. Formlar bilgisayarda üretildi: rakamlar
MNIST'in, modelin eğitimde görmediği test bölümünden alındı; fotoğraflar eğik, gölgeli, gürültülü, hafif kıvrık ve dört
yönden birine dönüktü. Gerçek kâğıtla ilk deneme bu bölümün sonunda.

![Ön denemeden bir örnek: üstte yapay fotoğraf, altta düzeltilmiş form](gorseller/on_deneme.jpg)

| Soru | Sonuç | Tasarıma etkisi |
|---|---|---|
| Form bulunuyor mu? | Kendi yazdığımız siyah kare arama kuralı 360 fotoğrafın 253'ünde, ArUco 360'ında buldu | Köşelerde ArUco |
| Kutular doğru okunuyor mu? | 5 soruluk formda %95,8, 10 soruluk formda %97,7 | |
| Kaç kâğıt puan kontrolünden kendiliğinden geçiyor? | 5 soruda %79,4, 10 soruda %75,6 | Kalanına öğretmen bakar |
| Yanlış okuma fark edilmeden geçiyor mu? | 613 kâğıtta 1 (iki okuma hatası birbirini götürmüş) | "Tamam" satırlarında da kutu görüntüsü durur |
| Öğretmenin toplama hatası yakalanıyor mu? | Toplam 1-10 puan yanlış yazıldığında %99,1 | |
| Düşük güvenli kâğıt ayrılsın mı? | 0,8 eşiği o 1 hatayı yakalıyor, ama kâğıtların %10,6'sını boşuna kontrole yolluyor | Eşik yok, sarı işaret var |
| Numara öğrenciyle eşleşiyor mu? | Düz arama kâğıtların %2,05'ini, yukarıdaki kural %0,12'sini yanlış öğrenciye yazıyor. Kendiliğinden eşleşen: %85,7 | Bölüm 5'teki kural |
| Numara listede yoksa? | 2. şart olmadan bu kâğıtların %65'i, şartla yaklaşık %2'si başka öğrenciye yazılıyor | 2. şart |
| Rakam 28×28'e nasıl yerleşmeli? | Doğru okunan kutu oranı ağırlık merkeziyle %91,4'ten %95,7'ye, yeni eğitimle %96,8'e çıktı (daha basit ilk form, 400 kâğıt) | İkisi de yapılacak |

Numara satırları, okunan 3.240 rakamdan kurulan 60 kişilik, ardışık numaralı sınıflarla hesaplandı. Puan ve numara kontrolü
birlikte düşünülünce kendiliğinden geçen kâğıdın **%65-68**'e inmesi beklenir; bu bir hesap, ikisi bir arada denenmedi.

### Gerçek kodla ölçüm (27 Aralık)

Yukarıdakiler geçici deneme kodunun sonuçlarıydı. Programın kendisi, daha önce kullanılmamış 2.000 yapay kâğıtta çalıştırıldı
(yarısı 5, yarısı 10 soruluk). **Bunlar da yapay kâğıt.**

| Soru | Kâğıt | Sonuç |
|---|---|---|
| Form bulunuyor mu? | 2.000 | Hepsinde |
| Puan ve toplam kutuları doğru okunuyor mu? | 1.000 | 5 soruluk formda %96,0, 10 soruluk formda %98,1 |
| Kaç kâğıt kendiliğinden geçiyor? | 1.000 | 5 soruda %77,8, 10 soruda %79,4 |
| Yanlış okuma fark edilmeden geçiyor mu? | 1.000 | 1 (iki okuma hatası birbirini götürdü) |
| Öğretmenin 1-10 puanlık toplama hatası yakalanıyor mu? | 500 | 498'i. İkisinde programın okuma hatası, öğretmenin hatasıyla aynı büyüklükteydi |
| En kötü durum: rakamlar değecek kadar sık yazılmış **ve** öğretmen eldeyi unutup 10 eksik yazmış | 500 | 3 yanlış fark edilmeden geçti; ikinci CNN olmasa 49 olacaktı |

"Tamam" satırlarında kutu görüntüsünün durması bu yüzden gerekli.

**İkinci CNN neden var?** 1. aşamadaki ilk ölçümde 600 kâğıttan 3'ünde yanlış okuma fark edilmeden geçti; üçünde de iki rakam
birbirine değiyordu. Yapışık rakam modeli bunun üzerine eklendi.

**Sadeleştirme ne değiştirdi?** 27 Aralık'ta kod kısaltılırken eski ve yeni sürüm aynı 2.000 kâğıtta yan yana çalıştırıldı:

| | Eski kod | Sadeleşmiş kod |
|---|---|---|
| Programın kendisi (`form.py`, `oku.py`, `kontrol.py`, `on_isleme.py`) | 847 satır | 319 satır |
| Doğru okunan puan kutusu (1.000 kâğıt) | %97,5 | %97,4 |
| Sorulmadan geçen kâğıt (1.000 kâğıt) | %75,9 | %78,6 |
| Fark edilmeyen yanlış okuma (1.000 kâğıt) | 0 | 1 |
| Yakalanan toplama hatası (500 kâğıt) | 498 | 498 |
| En kötü durumda fark edilmeyen yanlış (500 kâğıt) | 7 | 3 |
| Puanı da öğrencisi de sorulmadan geçen (1.000 kâğıt) | %71,2 | %73,2 |

Fark edilmeyen o bir kâğıt, çıkarılan kuralın bedeli: 3 ve 6 yazan iki kutu 5 ve 4 okundu, toplam değişmedi. Eski sürümdeki kural
bunu yakalıyordu, ama doğru okunmuş birçok kâğıdı da boşuna soruyordu. En kötü durumdaki iyileşme koddan değil, bu arada yeniden
eğitilen ikinci CNN'den geliyor.

**Kıvrık kâğıt** (300 kâğıt; üçte ikisi ayrıca karanlık, gölgeli, WhatsApp'tan geçmiş ya da titrek): Katlanmış bir kâğıdın ortası
yukarı aşağı kayar. Program kutuyu 3 mm'ye kadar kaydırıp basılı çizgisine oturtur.

| Kâğıdın ortası ne kadar kaymış? | Kâğıt | Formu bulunan | Doğru kutu | Kendiliğinden geçen | Fark edilmeyen yanlış |
|---|---|---|---|---|---|
| 3 mm'den az | 91 | 86 | %97,0 | 66 | 0 |
| 3 - 4,5 mm | 45 | 43 | %96,4 | 31 | 0 |
| 4,5 - 5 mm | 15 | 15 | %80,8 | 2 | 0 |
| 5 - 9 mm | 149 | 143 | %36,6 | 0 | 0 |

Kâğıt çok kıvrıksa kutular yanlış yerden kesiliyor ve okunan sayılar anlamsızlaşıyor. Toplam da tutmadığı için hepsi öğretmene
soruluyor.

**Zor fotoğraflar** (gölge, karanlık, WhatsApp, titreme): `05_puan_okuma.ipynb`, bölüm 9.

### Öğrenci eşleştirme

Aynı 1.000 kâğıttaki numaraların hanelerinin %98,9'u, numaraların bütünüyle %90,0'ı doğru okundu. Okunan hanelerden 60 kişilik,
ardışık numaralı sınıflar kuruldu.

| Soru | Sonuç |
|---|---|
| Puanı da öğrencisi de sorulmadan geçen kâğıt | %73,2 (hedef en az %60) |
| Öğrencisi kesin sayılan kâğıt (ilk iki şart) | %92,5 |
| Yanlış öğrenciye yazılan (ilk iki şart) | %0,40 |
| Yanlış öğrenciye yazılan (numara listede düz aransaydı) | %1,44 |

3. şart, sınıfın bütün kâğıtları birlikte okununca işe yarar. Bu yüzden bütün sınıfın canlandırması ayrıca yapıldı:

| Sınava katılan | Öğrencisi kesin sayılan | Yanlış öğrenciye yazılan |
|---|---|---|
| %100 | %92,4 | %0,025 |
| %90 | %91,9 | %0,032 |
| %70 | %92,6 | %0,059 |

**Açık kalan durum:** Listede hiç olmayan bir öğrencinin kâğıdı, ilk iki şarta rağmen %4,2 olasılıkla listedeki başka birine
yazılıyor (düz aramada %1,4). O kişinin kendi kâğıdı da varsa ikisi birden öğretmene sorulur. "Tamam" satırlarında numaranın
görüntüsü ile öğrencinin adı bu yüzden yan yana durur.

**55 kat sınırı** için 150 ve 400 de denendi: yanlış oranında belirgin bir kazanç yoktu, öğretmene sorulan kâğıt arttı. 55 kaldı.

### Gerçek kâğıtla ilk deneme (28 Aralık)

`ornekler/formlar/` klasöründeki 5 form elle dolduruldu, telefonla çekildi ve WhatsApp'tan geçti. Kod ve ayarlar değiştirilmedi.

| Ne ölçüldü? (28 Aralık) | 5 gerçek form |
|---|---|
| Bulunup düzeltilen form | 5 / 5 (ikisi yan çekilmiş, üçünde gölge var) |
| Doğru okunan puan ve toplam kutusu | **32 / 35** (%91,4) |
| Doğru okunan öğrenci numarası hanesi | **45 / 45** |
| Fark edilmeden geçen yanlış okuma | **0** (üç yanlış da öğretmene soruldu) |
| Bilerek konan toplama hatası (76 yerine 67) | Yakalandı |

Yanlış okunan üç kutu:

| Kutu | Yazan | Okunan | Neden? | Nasıl fark edildi? |
|---|---|---|---|---|
| Form 1, Soru 1 | 12 | 112 | Kalem atlamış, 1 iki parçaya bölünmüş | 20 sınırını aşıyor, toplam tutmuyor |
| Form 1, Soru 4 | 20 | 4 | 2 ile 0 birbirine değiyor | İkinci CNN değdiğini söyledi, toplam tutmuyor |
| Form 3, Toplam | 45 | 15 | Dar yazılmış 4, 1'e benzetildi | Toplam tutmuyor |

İki form (2 ve 5) "Tamam", üçü "Kontrol et" oldu; 4. formdaki soru zaten bilerek konan toplama hatasıydı. Bu 5 form ayar için
ayrılmış küçük bir denemedir ve hepsi mavi kalemle yazıldı. Asıl ölçüm 11. bölümdeki 20 formla yapılacak.

## 8. Yaklaşımlar ve seçimler

| Yaklaşım | Artısı | Eksisi |
|---|---|---|
| **A. Kendi formumuz + görüntü işleme + kendi CNN'imiz (seçildi)** | Ders konularını kullanır, her adımı gösterilebilir, internetsiz ve ücretsiz çalışır | Özel form gerekir, karalanmış yazıda zorlanır |
| B. Hazır yapay zekâ servisi (Gemini, GPT gibi) | Bozuk el yazısında daha güçlü olabilir | Öğrenci bilgisi dışarı gider, internet ve ücret gerekir, işin dersle ilgili kısmı kaybolur |
| C. Her biçimdeki puan tablosunu okumak | Öğretmen kendi formunu kullanır | Tabloyu bulup anlamak çok daha zor; sonraki sürüm için bir fikir |

Diğer seçimler:
- **Ekran: Streamlit.** Python'la az kodla web ekranı kurulur. Mevcut kurulumla uyumlu olduğu kontrol edildi
  (Streamlit 1.65, openpyxl 3.1).
- **Yer: aynı repo.** Rakam tanıma ilk aşama olarak kalır, gelişim commit geçmişinden görünür.

## 9. Dosyalar

```text
sinav-kagidi-puan-okuyucu/
├── form.py           → Formu fotoğrafta bulur, düzeltir, kutulara keser
├── on_isleme.py      → Bir rakamı 28×28'e getirir (ilk aşamadan; ağırlık merkezine ortalama eklendi)
├── oku.py            → Işığı eşitler, kutudaki sayıyı rakamlara ayırır, iki CNN ile okur
├── kontrol.py        → Puanları toplar, yazılan toplamla karşılaştırır (görüntüyle işi yok)
├── arayuz/
│   ├── uygulama.py   → Yalnızca ekran
│   ├── form_ciz.py   → Yazdırılacak boş formu çizer
│   ├── ogrenci.py    → Öğrenciyi bulma, kâğıdın son durumu
│   └── dosyalar.py   → Sınav tanımı, sınıf listesini okuma, Excel
├── baslat.command, baslat.bat → Aracı açar; ilk açılışta paketleri kurar
├── 04_model_iyilestirme.ipynb  → Yeni eğitim ve eski modelle karşılaştırma
├── 05_puan_okuma.ipynb         → Bir kâğıdın bütün adımları resimlerle
├── 06_olcum.ipynb              → Gerçek formlardaki sonuçlar (4. aşamada yazılacak)
├── yapay_ornek/      → Yapay kâğıt ve rakam görüntüsü üretir
├── ornekler/formlar/ → Doldurulmuş gerçek formların fotoğrafları ve doğru değerleri (uydurma bilgilerle)
└── sinavlar/         → Sınav tanımları (öğrenci bilgisi içermez, repoya girmez)
```

Dersin konusu olan kod kökteki dört dosyada, ekranla ilgili her şey `arayuz/` klasöründe. Kodu denetleyen otomatik testler
geliştirme sırasında kullanıldı; 27 Aralık'ta repodan çıkarıldı, commit geçmişinde duruyor.

`rakami_hazirla()` varsayılan ayarıyla bugünkü sonucu vermeye devam eder; 01-03 notebook'ları bozulmaz.

## 10. Gizlilik

Öğrenci numarası ve not kişisel veridir.
- Her şey öğretmenin bilgisayarında çalışır. Streamlit'in kullanım istatistiği göndermesi kapatılır.
- Fotoğraflar ve sınıf listesi diske kaydedilmez, tarayıcı kapanınca silinir. Kalıcı olan tek şey indirilen Excel'dir.
- Araç varsayılan olarak yalnızca o bilgisayardan açılır. Telefondan yükleme isteğe bağlı açılır, çünkü o sırada aynı ağdaki
  başkaları da adrese ulaşabilir.
- Repodaki bütün isim, numara ve puanlar uydurmadır.

## 11. Başarı nasıl ölçülecek?

En az **20 gerçek form**, en az 3 farklı kişi, kırmızı, mavi ve siyah kalem. Numara ve puanlar uydurma. Ayar için ayrı
5 form kullanılır; bu 20 form ayar için kullanılmaz.

| Ölçüt | Hedef |
|---|---|
| Form bulunan fotoğraf | En az %95 |
| Fark edilmeden geçen yanlış toplam ya da yanlış öğrenci | 0 |
| Kendiliğinden geçen kâğıt | En az %60 |
| 20 kâğıdı elle toplayıp Excel'e girmeye göre süre | Daha kısa |
| Python bilmeyen biri, yazılı tarifle aracı kullanabiliyor mu? | Evet, en az 1 kişi |

Ayrıca en az iki öğretmene bugün puanları nasıl topladıkları ve bu aracı kullanıp kullanmayacakları sorulur. Hedef
tutmazsa sonuç olduğu gibi yazılır.

## 12. Aşamalar

| Aşama | Yapılacak | Bitince elde ne olur? |
|---|---|---|
| 1. Okuma (bitti) | Form, okuma, toplam kontrolü, yeni model, 04 ve 05 notebook'ları; ardından 5 gerçek formla ilk deneme | Bir fotoğraftan puanlar ve kontrol sonucu |
| 2. Araç (yazıldı) | Web ekranı, Excel, çift tıklamayla açılan başlatma dosyası (Mac'te denenir), kurulum tarifi | Öğretmenin kullanabileceği araç |
| 3. Öğrenci (2. aşamayla birlikte yazıldı) | Sınıf listesi ve öğrenci eşleştirme | Adlı not listesi |
| 4. Ölçüm | 20 gerçek form, süre karşılaştırması, öğretmen görüşmeleri, 06 notebook'u, README ve sunum | Ölçülmüş sonuçlar |

Her aşama tek başına çalışır.

## 13. Kapsam dışı

Ad soyad okuma, buçuklu puan (7,5), üstü çizilip düzeltilmiş puan, başka biçimdeki tablolar, cevap değerlendirme, telefon
uygulaması, üniversitenin not sistemine otomatik giriş, internette yayınlama.

## 14. Riskler

| Risk | Önlem |
|---|---|
| Gerçek el yazısında başarı düşer | İlk 5 form 1. aşamanın sonunda denenir; gerekirse ek eğitim yapılır, eğitim ve ölçüm yazıları farklı kişilerden seçilir |
| Rakamlar birbirine değer | Formda uyarı var. Toplam kontrolü tek başına yetmedi (bölüm 5), bu yüzden yapışık rakam modeli eklendi |
| Kâğıt katlanmış ya da kıvrık | Kutular basılı çizgilerinden aranır. Çok kıvrıksa okunan sayılar anlamsızlaşır, toplam tutmaz ve öğretmene sorulur (bölüm 7) |
| iPhone fotoğrafı HEIC biçiminde gelir | Açılamayan dosyada "JPEG olarak kaydet" mesajı gösterilir |
| Okul ağı telefonla bilgisayarın bağlantısını engeller | Fotoğraflar bilgisayara kabloyla aktarılıp yüklenir |

## 15. Yapana bırakılanlar

Ekranın renk ve yerleşimi: beyaz kâğıt, mavi tükenmez, kırmızı kalem ve sarı fosforlu kalem.

1. aşamada seçilenler: eşikleme 75 ve 15 (denemedeki değerler), aydınlık için 61 piksellik closing, veri çoğaltmada en çok 14
derece dönme, %14 boyut ve 1 piksel kayma.
