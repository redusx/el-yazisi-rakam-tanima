# Ön işleme fonksiyonları
#
# 01_on_isleme.ipynb notebook'unda adım adım anlatılan işlemlerin hepsi burada
# tek bir fonksiyonda (rakami_hazirla) toplanmıştır. Böylece 03_tahmin.ipynb
# notebook'u aynı kodu tekrar yazmadan kullanabilir.
#
# Son kısmı (rakamı 28x28'e getirme) maskeyi_28x28_yap fonksiyonunda: sınav formundaki
# kutuları okuyan oku.py da aynı adımları kullanır.

import cv2
import numpy as np


HEDEF_UZUN_KENAR = 400  # her fotoğraf önce bu boyuta getirilir


def boyutu_sabitle(gri_goruntu: np.ndarray, uzun_kenar: int = HEDEF_UZUN_KENAR) -> np.ndarray:
    """Hafta 3: resize. Telefon fotoğrafları 3000-4000 piksel olabilir. Eşikleme ve
    morfoloji parametreleri (blockSize, kernel) piksel cinsinden olduğu için her
    fotoğrafı aynı boyuta getiriyoruz; böylece aynı parametreler her fotoğrafta çalışır.
    En-boy oranı korunur."""
    yukseklik, genislik = gri_goruntu.shape
    oran = uzun_kenar / max(yukseklik, genislik)
    yeni_boyut = (round(genislik * oran), round(yukseklik * oran))  # cv2: (genişlik, yükseklik)
    return cv2.resize(gri_goruntu, yeni_boyut, interpolation=cv2.INTER_AREA)


def rakami_hazirla(gri_goruntu: np.ndarray, block_size: int = 75, c_degeri: int = 15,
                   kernel_boyutu: int = 3, kenar_filtresi: bool = True,
                   kalinlastir: bool = True, ortala: bool = False) -> dict:
    """Kağıda yazılmış rakam fotoğrafını MNIST formatına (28x28, siyah zemin,
    beyaz rakam, 0-1 aralığı) getirir.

    Her ara adımın görüntüsü de sözlük (dict) içinde döndürülür ki
    notebook'ta yan yana gösterilebilsin.

    kenar_filtresi ve kalinlastir parametreleri, bu iki adımın sonuca katkısını
    ölçmek için kapatılabilir (03_tahmin.ipynb'deki karşılaştırma).
    ortala, sonradan eklenen ağırlık merkezi adımını açar. Varsayılanı kapalı; böylece
    ilk aşamanın notebook'ları (01-03) hep aynı sonucu verir.
    """
    gri_goruntu = boyutu_sabitle(gri_goruntu)
    adimlar = {"1_gri": gri_goruntu}

    # Hafif bulanıklaştırma (Gaussian blur): fotoğraftaki karıncalanmayı (gürültüyü)
    # yumuşatır. Yapılmazsa eşikleme her gürültü pikselini ayrı bir nokta yapar.
    yumusak = cv2.GaussianBlur(gri_goruntu, (5, 5), 0)

    # Hafta 10: Adaptive eşikleme. Gölgeli kağıtta tek bir global eşik değeri
    # işe yaramaz; her bölgeye kendi eşiği hesaplanır.
    # THRESH_BINARY_INV: koyu mürekkep -> beyaz (255), açık kağıt -> siyah (0)
    # Çünkü MNIST'te rakam beyaz, arka plan siyahtır.
    # blockSize, kalem çizgisinin kalınlığından epey büyük olmalı; yoksa blok çizginin
    # içine düştüğünde çevresi de koyu olduğu için rakamın içi boş (sadece kenarı) çıkar.
    esiklenmis = cv2.adaptiveThreshold(yumusak, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY_INV, block_size, c_degeri)
    adimlar["2_esikleme"] = esiklenmis

    # Hafta 4-5: Morfolojik işlemler
    kernel = np.ones((kernel_boyutu, kernel_boyutu), dtype=np.uint8)
    # Opening (önce erosion, sonra dilation): siyah zemin üzerindeki beyaz noktaları siler
    acilmis = cv2.morphologyEx(esiklenmis, cv2.MORPH_OPEN, kernel)
    # Closing (önce dilation, sonra erosion): rakamın çizgisindeki küçük kopuklukları kapatır
    kapanmis = cv2.morphologyEx(acilmis, cv2.MORPH_CLOSE, kernel)
    adimlar["3_morfoloji"] = kapanmis

    # Opening'in silemeyeceği kadar büyük lekeler kalabilir.
    # Birbirine değen beyaz pikseller bir "bileşen" oluşturur. Görüntünün kenarına
    # değmeyen en büyük bileşen rakamdır (kenara değenler kağıt kenarı, masa vb.).
    rakam_maskesi = en_buyuk_bileseni_al(kapanmis, kenar_filtresi)
    adimlar["4_en_buyuk_bilesen"] = rakam_maskesi

    adimlar.update(maskeyi_28x28_yap(rakam_maskesi, kalinlastir, ortala))
    return adimlar


MNIST_KALINLIK_ORANI = 0.14  # MNIST'te çizgi kalınlığı / rakam boyu (2000 görüntünün medyanı)
MNIST_MERKEZ = 14            # MNIST'te rakamın ağırlık merkezinin bulunduğu piksel (60.000 görüntünün ortalaması)


def maskeyi_28x28_yap(rakam_maskesi: np.ndarray, kalinlastir: bool = True,
                      ortala: bool = False) -> dict:
    """Siyah zemin üzerindeki beyaz rakamı MNIST formatına (28x28) getirir.
    Ara adımları da sözlük içinde döndürür."""
    adimlar = {}

    # Hafta 7: koordinat arama. Beyaz piksellerin satır ve sütunlarını bulup
    # Hafta 2: rakamın etrafından kırpıyoruz
    satirlar, sutunlar = np.where(rakam_maskesi == 255)
    kirpilmis = rakam_maskesi[satirlar.min():satirlar.max() + 1,
                              sutunlar.min():sutunlar.max() + 1]
    adimlar["5_kirpma"] = kirpilmis

    # Kare yapma: rakamın en-boy oranını bozmamak için kısa kenarı siyahla doldur.
    # (Yapmasaydık ince uzun bir "1" rakamı 20x20'ye sıkıştırılınca kalın bir blok olurdu.)
    kare = kareye_tamamla(kirpilmis)
    adimlar["6_kare"] = kare

    # Hafta 4: dilation. İnce uçlu kalemle yazılan rakam, 20x20'ye küçülünce 1 piksellik
    # silik bir ize döner. MNIST'teki çizgiler ise rakam boyunun ~%14'ü kalınlığında.
    # Çizgiyi bu orana gelene kadar kalınlaştırıyoruz.
    kalin = cizgiyi_kalinlastir(kare) if kalinlastir else kare
    adimlar["7_kalinlastirma"] = kalin

    # Hafta 3: resize. MNIST'te rakam 20x20'lik bir alana sığdırılıp
    # 28x28'lik tuvalin ortasına konur (kenarlarda 4'er piksel boşluk).
    kucuk = cv2.resize(kalin, (20, 20), interpolation=cv2.INTER_AREA)
    tuval = np.zeros((28, 28), dtype=np.uint8)  # Hafta 6: siyah matris
    tuval[4:24, 4:24] = kucuk
    if ortala:
        tuval = agirlik_merkezini_ortala(tuval)
    adimlar["8_mnist_28x28"] = tuval

    # Hafta 4: normalizasyon, piksel değerleri 0-255 yerine 0-1 aralığında
    adimlar["sonuc"] = tuval.astype(np.float32) / 255.0
    return adimlar


def agirlik_merkezini_ortala(tuval: np.ndarray) -> np.ndarray:
    """Hafta 3: kaydırma. Rakamı, ağırlık merkezi MNIST'tekiyle aynı piksele gelecek şekilde kaydırır.

    MNIST hazırlanırken rakamlar kutularının ortasına göre değil, ağırlık merkezlerine göre
    yerleştirilmiş. Örneğin 7'nin mürekkebi üstte ve sağda toplandığı için kutusu ortada durmaz."""
    m = cv2.moments(tuval)  # m00: toplam beyazlık, m10/m00: yatay merkez, m01/m00: dikey merkez
    dx = round(MNIST_MERKEZ - m["m10"] / m["m00"])
    dy = round(MNIST_MERKEZ - m["m01"] / m["m00"])
    # Hafta 6: kaydırma matrisi [[1, 0, dx], [0, 1, dy]]
    kaydirma = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(tuval, kaydirma, (28, 28))


def en_buyuk_bileseni_al(ikili_goruntu: np.ndarray, kenar_filtresi: bool = True) -> np.ndarray:
    """Siyah-beyaz görüntüde, görüntünün kenarına değmeyen en büyük beyaz bölgeyi
    bırakır, geri kalan her şeyi siyaha boyar."""
    bilesen_sayisi, etiketler, istatistikler, _ = cv2.connectedComponentsWithStats(ikili_goruntu)
    if bilesen_sayisi <= 1:  # 0 numaralı etiket arka plandır; başka bileşen yoksa
        return ikili_goruntu

    yukseklik, genislik = ikili_goruntu.shape
    adaylar = []
    for etiket in range(1, bilesen_sayisi):  # 0 = arka plan, atlıyoruz
        x, y, w, h, alan = istatistikler[etiket]
        kenara_degiyor = x == 0 or y == 0 or x + w == genislik or y + h == yukseklik
        if not (kenar_filtresi and kenara_degiyor):
            adaylar.append((alan, etiket))

    if adaylar:
        en_buyuk = max(adaylar)[1]
    else:  # her parça kenara değiyorsa (rakam kenara taşmışsa) kenar kuralını uygulamıyoruz
        en_buyuk = 1 + int(np.argmax(istatistikler[1:, cv2.CC_STAT_AREA]))

    maske = np.zeros_like(ikili_goruntu)
    maske[etiketler == en_buyuk] = 255
    return maske


def cizgi_kalinligi(ikili_goruntu: np.ndarray) -> float:
    """Beyaz çizginin piksel cinsinden yaklaşık kalınlığını ölçer.

    distanceTransform her beyaz pikselin en yakın siyah piksele uzaklığını verir.
    Çizginin tam ortasındaki pikseller, kalınlığın yarısı kadar uzaktadır.
    En uzak %10'luk dilimin değerini 2 ile çarparak kalınlığı buluyoruz."""
    uzakliklar = cv2.distanceTransform((ikili_goruntu > 0).astype(np.uint8), cv2.DIST_L2, 3)
    return 2 * float(np.percentile(uzakliklar[uzakliklar > 0], 90))


def cizgiyi_kalinlastir(kare: np.ndarray, hedef_oran: float = MNIST_KALINLIK_ORANI) -> np.ndarray:
    """Çizgiyi, kalınlığı rakam boyunun hedef_oran'ı olana kadar dilation ile kalınlaştırır.
    Çizgi zaten yeterince kalınsa görüntüyü değiştirmez."""
    hedef = hedef_oran * kare.shape[0]
    eksik = hedef - cizgi_kalinligi(kare)
    if eksik < 1:
        return kare
    # kxk'lık kernel ile dilation çizgiyi k-1 piksel kalınlaştırır
    k = int(round(eksik)) + 1
    # Kenardaki çizgiler kalınlaşırken görüntünün dışına taşmasın diye önce etrafa siyah pay ekliyoruz
    payli = cv2.copyMakeBorder(kare, k, k, k, k, cv2.BORDER_CONSTANT, value=0)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))  # yuvarlak uçlu kalem gibi
    return cv2.dilate(payli, kernel)


def kareye_tamamla(goruntu: np.ndarray) -> np.ndarray:
    """Dikdörtgen görüntüyü, kısa kenarına eşit miktarda siyah ekleyerek kare yapar."""
    yukseklik, genislik = goruntu.shape
    kenar = max(yukseklik, genislik)
    kare = np.zeros((kenar, kenar), dtype=goruntu.dtype)
    y_baslangic = (kenar - yukseklik) // 2
    x_baslangic = (kenar - genislik) // 2
    kare[y_baslangic:y_baslangic + yukseklik, x_baslangic:x_baslangic + genislik] = goruntu
    return kare
