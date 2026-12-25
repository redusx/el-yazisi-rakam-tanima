# Sorunun Dayandığı Araştırma

> Sınav Kâğıdı Puan Okuyucu'nun çözdüğü sorun gerçekten var mı, daha önce nasıl çözülmüş?
> Kaynaklara erişim tarihi: 24 Aralık 2026. Her kaynağın ne söylemediği de yazıldı.

## Kısa özet

- Elle puanlanan sınavlarda puanların yanlış toplanması belgelenmiş bir sorun. İngiltere'de sonradan kontrol edilen
  yaklaşık 98 bin kâğıtta 991 toplama hatası doğrulandı: yaklaşık **100 kâğıtta 1**.
- Büyük sınav kurumlarının çözümü, soru puanlarını tek tek kaydedip **toplamayı bilgisayara yaptırmak**.
- Türkiye'de incelenen üç üniversite biriminde böyle bir hata, not ilan edildikten sonra 5-7 iş günü içinde itiraz
  edilirse düzeltiliyor.
- Bu proje, büyük kurumların yaptığı kontrolü kâğıtla sınav yapan bir öğretmene telefon fotoğrafıyla sunmayı amaçlıyor.

## 1. Toplama hatası gerçekten oluyor mu?

| Kaynak | Ne buldu | Dikkat edilecek nokta |
|---|---|---|
| Ofqual, 2012 [1] (İngiltere sınav denetleme kurumu) | OCR adlı sınav kurumunun 2011 yazı sınavlarında **1.370 toplama hatası** bulundu, **251 not** değişti (par. 6). İmha edilmemiş yaklaşık 98 bin kâğıt kontrol edilince **991 hata** doğrulandı (par. 49). | Kontrol edilen kâğıtlar rastgele seçilmemişti. OCR'nin kendi tahmini daha düşük: elle puanlanan yaklaşık 1 milyon kâğıtta bulunan 1.370 hataya ek olarak 2.650 kadar hata, yani 1.000 kâğıtta 4 (par. 2, 6, 11'den hesaplandı). |
| Meadows ve Billington, 2005 [2] (literatür taraması) | AQA sınav kurumunun Manchester ofisinde, 2001 yazı sınavlarında A level (GCE) okuyucularının **%38'i**, GCSE okuyucularının **%70'i** kayıt hatası yaptı (s. 66). | "Kayıt hatası" toplamanın yanında puansız bırakılan cevabı ve listeye yanlış geçirilen puanı da kapsıyor. GCSE okuyucularının %31'i bu hatayı kâğıtlarının yalnızca %1'inde yaptı. Notu değiştiren hatalar ayrılmamış. Asıl çalışma (Jones, 2002) kurum içi bir rapor; burada taramadaki özeti kullanıldı. |
| Gujarat, Hindistan, 2024 [3] [4] | 2022 ve 2023 merkezî sınavlarında puanları yanlış toplayan **9.218 öğretmene** para cezası kesildiği eyalet meclisinde açıklandı. | Gazete haberi. Toplam öğretmen sayısı verilmediği için oran hesaplanamaz. |
| Gujarat, Hindistan, 2024 [5] | Bir 10. sınıf öğrencisi, öğretmeni puanını yanlış hesapladığı için sınavda **kaldı**. Hata, öğrenci kâğıdının yeniden incelenmesini isteyince ortaya çıktı. | Gazete haberi. |

**Toplama hatası, puanlama hatalarının yalnızca bir türü.** Ofqual'ın 2014 incelemesi [6] elle toplama ve aktarma
hatalarını sayıyor, ama en sık bildirilen türün cevap anahtarı hataları olduğunu da belirtiyor (bölüm 4.2, PDF s. 34).
Bu araç bir cevabın yanlış değerlendirilmesini yakalayamaz.

## 2. Türkiye'de durum

Puanların yanlış toplanması, not itirazlarında "maddi hata" örnekleri arasında sayılıyor [7]. İncelenen üç kurumun kuralı:

| Kurum | İtiraz süresi | Kural |
|---|---|---|
| Siirt Üniversitesi, yönetmelik madde 32 (2025) [8] | 5 iş günü | İlan edilen not, maddi hata dışında değiştirilemiyor. İlk itiraz maddi hata yönünden inceleniyor. |
| Eskişehir Osmangazi Ü., Mühendislik Mimarlık Fakültesi (2025) [9] | 7 iş günü | İtiraz yalnızca kâğıttaki maddi hata için yapılabiliyor. Üç kişilik komisyon inceliyor, kararı fakülte yönetim kurulu veriyor. |
| Konya Teknik Ü., Teknik Bilimler MYO (2025) [10] | 5 iş günü | Tespit edilen maddi hata, yüksekokul yönetim kurulu kararıyla düzeltiliyor. |

Yani not ilan edildikten sonra birinin hatayı birkaç gün içinde fark etmesi gerekiyor; ardından tek bir toplama hatası
için dilekçe, inceleme ve kurul kararı gerekebiliyor. Hatayı not girilmeden yakalamak herkes için daha kolay.

**Eksik:** Türkiye'de toplama hatasının ne sıklıkta olduğunu ölçen bir çalışma, yapılan aramalarda bulunamadı.

## 3. Çözüm fikri nereden geliyor?

- Ofqual, OCR'yi diğer sınav kurumlarıyla karşılaştırdı. AQA, Edexcel ve WJEC, kâğıt üzerinde puanlanan sınavlarda bile
  soru puanlarını bir veri tabanına girip **toplamayı sisteme yaptırıyordu**. CCEA kâğıtların tamamını ayrıca kontrol
  ediyordu. OCR ise kontrolü puanlayan kişiye bırakmıştı (par. 27-29) [1].
- Meadows ve Billington, elektronik puanlamanın bu tür hataları ortadan kaldırdığını yazıyor (s. 67) [2].
- Ofqual'ın bir uyarısı da var: puanlar sisteme elle girilirken yine hata olabilir (par. 27) [1].

Bu projede puanlar elle girilmiyor, fotoğraftan okunuyor. Kâğıtta iki ayrı bilgi var: soru puanları ve öğretmenin yazdığı
toplam. Program ikisini karşılaştırıyor; hem kendi okuma hatası hem de öğretmenin toplama hatası bu karşılaştırmada
ortaya çıkıyor.

## 4. Benzer çalışmalar

| Çalışma | Ne yapıyor | Bu projeden farkı |
|---|---|---|
| Grabowski ve Canz, 2026 [11] | Öğrenci cevaplarını tabloya harf olarak yazıyor, sistem tabloyu okuyup puanlıyor. Kendi eğittikleri model harflerin %88,28'ini doğru okuyunca büyük yapay zekâ modellerine geçmişler (en iyisi 3.009 harfte 35 hata). Belirsiz sayfalara insan bakıyor. | Burada öğretmenin yazdığı **puanlar** okunuyor ve kâğıttaki toplam sağlama olarak kullanılıyor. Model bilgisayarda çalışıyor, dış servise görüntü gönderilmiyor. |
| HUST not çizelgeleri, 2023 [12] (yalnızca özeti okundu) | Not çizelgelerindeki el yazısı puanları okuyor: 2.139 puanda %96,11 doğruluk. | Özetinde soru puanlarıyla toplamın karşılaştırılmasından söz edilmiyor. |

Fikir tamamen yeni değil. Bu projenin amacı, aynı kontrolü tek bir öğretmenin kendi bilgisayarında, internete veri
göndermeden kullanabileceği küçük bir araca dönüştürmek.

## 5. Teknik dayanak: MNIST'in hazırlanma tarifi

Model, MNIST rakamlarıyla eğitildiği için fotoğraftaki rakam da aynı biçime getirilmeli. MNIST'in tarifi [13]: rakam, oranı
korunarak 20×20'lik kutuya sığdırılır, sonra **ağırlık merkezi** 28×28'lik resmin ortasına gelecek şekilde yerleştirilir.
İlk aşamadaki kod rakamı ağırlık merkezine göre değil, kutusunun ortasına göre yerleştiriyordu. Tarife uyunca, yapay
formlarla yapılan denemede doğru okunan kutu oranı %91,4'ten %95,7'ye çıktı ([tasarım, bölüm 7](tasarim.md#7-ön-deneme-çalışacağını-nereden-biliyoruz)).

## 6. Bu araştırmanın sınırları

- Oranlar İngiltere'deki merkezî sınavlardan. Bir üniversite dersindeki oranı göstermez.
- Hindistan bilgileri gazete haberlerine dayanıyor, resmî belge görülmedi.
- Öğretmenlerin böyle bir aracı isteyip istemediği henüz sorulmadı. Tasarımdaki son aşama, en az iki öğretmenle kısa
  görüşmeyi ve elle toplama ile süre karşılaştırmasını içeriyor.

## Kaynaklar

1. Ofqual (2012). *Investigation Report: OCR Clerical Errors – Summer 2011 Exams.* <https://dera.ioe.ac.uk/15451/1/2012-09-11-ocr-clerical-errors-summer-2011-exams.pdf>
2. Meadows, M. ve Billington, L. (2005). *A Review of the Literature on Marking Reliability.* National Assessment Agency. <https://assets.publishing.service.gov.uk/media/5a820a57e5274a2e87dc0d5a/0505_Meadows_and_Billington_CERP_RP.pdf>
3. Vibes of India (8 Şubat 2024). <https://www.vibesofindia.com/over-9000-teachers-in-gujarat-slapped-with-rs-1-54-crore-for-wrong-evaluation/>
4. Gujarat Samachar (7 Şubat 2024). <https://english.gujaratsamachar.com/news/gujarat/board-teachers-fined-rupees-1-point-5-crores-in-two-years-over-mark-miscalculation>
5. The Tribune (14 Ekim 2024; Times of India'ya dayanıyor). <https://www.tribuneindia.com/news/trending/30-mark-calculation-error-fails-gujarat-class-10-student-over-4k-teacher-penalised-as-mistakes-galore-in-board-exams/amp>
6. Ofqual (2014). *Review of Quality of Marking in Exams in A Levels, GCSEs and Other Academic Qualifications: Final Report.* <https://assets.publishing.service.gov.uk/media/5a7ebfade5274a2e87db1a85/2014-02-14-review-of-quality-of-marking-in-exams-in-a-levels-gcses-and-other-academic-qualifications-final-report.pdf>
7. Targal Hukuk (3 Kasım 2026). *Sınav Notuna İtiraz.* Hukuk bürosu rehberi, ikincil kaynak. <https://targal.av.tr/sinav-notuna-itiraz>
8. *Siirt Üniversitesi Ön Lisans ve Lisans Eğitim-Öğretim ve Sınav Yönetmeliği*, madde 32. Resmî Gazete, 13 Ekim 2025, sayı 33046. <https://resmigazete.gov.tr/eskiler/2025/10/20251013-6.htm>
9. Eskişehir Osmangazi Üniversitesi Mühendislik Mimarlık Fakültesi. *Sınavlara İtiraz ve Değerlendirme.* <https://mmf.ogu.edu.tr/Sayfa/Index/87/sinavlara-itiraz-ve-degerlendirme>
10. Konya Teknik Üniversitesi Teknik Bilimler MYO (26 Kasım 2025). *Maddi Hata (Sınava İtiraz) İşlemleri İş Akış Süreci.* <https://www.ktun.edu.tr/Dosyalar/1006/files/TBMY%E2%80%90IA%E2%80%905_00_033_Maddi%20Hata%20(S%C4%B1nava%20%C4%B0tiraz)%20%C4%B0%C5%9Flemleri%20%C4%B0%C5%9F%20Ak%C4%B1%C5%9F%20%C5%9Eemas%C4%B1(1).pdf>
11. Grabowski, H. ve Canz, M. (2026). *Hybrid E-Assessment in Higher Education: Semi-Automated Grading of Paper-Based Written Examinations.* arXiv:2606.08855. <https://arxiv.org/abs/2606.08855>
12. *An approach to extract information from academic transcripts of HUST* (2023). arXiv:2304.11454. <https://arxiv.org/abs/2304.11454>
13. MNIST veri setinin açıklaması (özgün sayfaya erişilemediği için kopyası kullanıldı). <https://github.com/sunsided/mnist>
