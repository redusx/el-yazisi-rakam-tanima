# Ön işleme fonksiyonları
#
# 01_on_isleme.ipynb notebook'unda adım adım anlatılan işlemlerin hepsi burada
# tek bir fonksiyonda (rakami_hazirla) toplanmıştır. Böylece 03_tahmin.ipynb
# notebook'u aynı kodu tekrar yazmadan kullanabilir.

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
                   kernel_boyutu: int = 3) -> dict:
    """Kağıda yazılmış rakam fotoğrafını MNIST formatına (28x28, siyah zemin,
    beyaz rakam, 0-1 aralığı) getirir.

    Her ara adımın görüntüsü de sözlük (dict) içinde döndürülür ki
    notebook'ta yan yana gösterilebilsin.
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
    # Birbirine değen beyaz pikseller bir "bileşen" oluşturur; en büyük bileşen rakamdır.
    rakam_maskesi = en_buyuk_bileseni_al(kapanmis)
    adimlar["4_en_buyuk_bilesen"] = rakam_maskesi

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

    # Hafta 3: resize. MNIST'te rakam 20x20'lik bir alana sığdırılıp
    # 28x28'lik tuvalin ortasına konur (kenarlarda 4'er piksel boşluk).
    kucuk = cv2.resize(kare, (20, 20), interpolation=cv2.INTER_AREA)
    tuval = np.zeros((28, 28), dtype=np.uint8)  # Hafta 6: siyah matris
    tuval[4:24, 4:24] = kucuk
    adimlar["7_mnist_28x28"] = tuval

    # Hafta 4: normalizasyon, piksel değerleri 0-255 yerine 0-1 aralığında
    adimlar["sonuc"] = tuval.astype(np.float32) / 255.0
    return adimlar


def en_buyuk_bileseni_al(ikili_goruntu: np.ndarray) -> np.ndarray:
    """Siyah-beyaz görüntüde birbirine bağlı en büyük beyaz bölgeyi bırakır,
    geri kalan her şeyi siyaha boyar."""
    bilesen_sayisi, etiketler, istatistikler, _ = cv2.connectedComponentsWithStats(ikili_goruntu)
    if bilesen_sayisi <= 1:  # 0 numaralı etiket arka plandır; başka bileşen yoksa
        return ikili_goruntu
    alanlar = istatistikler[1:, cv2.CC_STAT_AREA]  # arka planı (0) atlıyoruz
    en_buyuk = 1 + int(np.argmax(alanlar))
    maske = np.zeros_like(ikili_goruntu)
    maske[etiketler == en_buyuk] = 255
    return maske


def kareye_tamamla(goruntu: np.ndarray) -> np.ndarray:
    """Dikdörtgen görüntüyü, kısa kenarına eşit miktarda siyah ekleyerek kare yapar."""
    yukseklik, genislik = goruntu.shape
    kenar = max(yukseklik, genislik)
    kare = np.zeros((kenar, kenar), dtype=goruntu.dtype)
    y_baslangic = (kenar - yukseklik) // 2
    x_baslangic = (kenar - genislik) // 2
    kare[y_baslangic:y_baslangic + yukseklik, x_baslangic:x_baslangic + genislik] = goruntu
    return kare
