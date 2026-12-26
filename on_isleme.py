# Ön işleme: kâğıttaki rakamı MNIST'e benzetmek
#
# CNN'i MNIST ile eğittik. MNIST'te her rakam 28x28 piksel, siyah zemin üstünde beyaz.
# Bu dosya bizim rakamlarımızı aynı biçime getirir.
#   maskeyi_28x28_yap : asıl iş. Sınav formundaki kutuları okuyan oku.py de bunu kullanır.
#   rakami_hazirla    : tek rakamlık fotoğraf için (01, 03 ve 04 notebook'ları)

import cv2
import numpy as np


def rakami_hazirla(gri, kenar_filtresi=True, kalinlastir=True, ortala=False):
    """Tek rakamlık fotoğrafı 28x28'e getirir. Notebook'ta gösterebilmek için her adımın görüntüsünü döndürür."""
    adimlar = {}

    # Hafta 3: her fotoğrafı aynı boyuta getir (uzun kenar 400), aşağıdaki ayarlar hepsinde çalışsın
    oran = 400 / max(gri.shape)
    gri = cv2.resize(gri, (round(gri.shape[1] * oran), round(gri.shape[0] * oran)), interpolation=cv2.INTER_AREA)
    adimlar["1_gri"] = gri

    # Hafta 10: adaptive eşikleme. Gölge olduğu için her bölge kendi eşiğini hesaplar; yazı beyaz, kâğıt siyah olur
    yumusak = cv2.GaussianBlur(gri, (5, 5), 0)
    esiklenmis = cv2.adaptiveThreshold(yumusak, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 75, 15)
    adimlar["2_esikleme"] = esiklenmis

    # Hafta 4-5: opening küçük beyaz noktaları siler, closing çizgideki küçük delikleri kapatır
    kernel = np.ones((3, 3), np.uint8)
    acilmis = cv2.morphologyEx(esiklenmis, cv2.MORPH_OPEN, kernel)
    kapanmis = cv2.morphologyEx(acilmis, cv2.MORPH_CLOSE, kernel)
    adimlar["3_morfoloji"] = kapanmis

    rakam = en_buyuk_parca(kapanmis, kenar_filtresi)
    adimlar["4_en_buyuk_bilesen"] = rakam

    adimlar.update(maskeyi_28x28_yap(rakam, kalinlastir, ortala))
    return adimlar


def en_buyuk_parca(siyah_beyaz, kenar_filtresi=True):
    """En büyük beyaz parçayı bırakır, gerisini siyah yapar. Görüntünün kenarına değen parça (masa, kâğıt kenarı) sayılmaz."""
    adet, etiketler, olculer, _ = cv2.connectedComponentsWithStats(siyah_beyaz)
    boy, en = siyah_beyaz.shape
    adaylar = []
    for etiket in range(1, adet):  # 0 = arka plan
        x, y, w, h, alan = olculer[etiket]
        kenara_degiyor = x == 0 or y == 0 or x + w == en or y + h == boy
        if not (kenar_filtresi and kenara_degiyor):
            adaylar.append((alan, etiket))
    en_buyuk = max(adaylar)[1]
    return np.where(etiketler == en_buyuk, 255, 0).astype(np.uint8)


def maskeyi_28x28_yap(maske, kalinlastir=True, ortala=False):
    """Siyah zemindeki beyaz rakamı MNIST biçimine (28x28) getirir. Her adımın görüntüsünü döndürür."""
    adimlar = {}

    # Hafta 7 ve 2: beyaz piksellerin yerini bul, rakamı tam sınırından kırp
    satirlar, sutunlar = np.where(maske == 255)
    rakam = maske[satirlar.min():satirlar.max() + 1, sutunlar.min():sutunlar.max() + 1]
    adimlar["5_kirpma"] = rakam

    # Hafta 6: siyah bir karenin ortasına koy. Yoksa ince uzun "1", kareye sıkıştırılınca şişman bir blok olur
    boy, en = rakam.shape
    kenar = max(boy, en)
    ust, sol = (kenar - boy) // 2, (kenar - en) // 2
    kare = np.zeros((kenar, kenar), np.uint8)
    kare[ust:ust + boy, sol:sol + en] = rakam
    adimlar["6_kare"] = kare

    if kalinlastir:
        kare = cizgiyi_kalinlastir(kare)
    adimlar["7_kalinlastirma"] = kare

    # Hafta 3: MNIST'teki gibi 20x20'ye küçült, 28x28'lik siyah tuvalin ortasına koy
    tuval = np.zeros((28, 28), np.uint8)
    tuval[4:24, 4:24] = cv2.resize(kare, (20, 20), interpolation=cv2.INTER_AREA)
    if ortala:
        tuval = agirlik_merkezini_ortala(tuval)
    adimlar["8_mnist_28x28"] = tuval

    adimlar["sonuc"] = tuval.astype(np.float32) / 255  # Hafta 4: normalizasyon, 0-255 yerine 0-1
    return adimlar


def cizgiyi_kalinlastir(kare):
    """İnce kalemle yazılan rakam küçülünce silinir. MNIST'te çizgi, rakam boyunun %14'ü kalınlıkta; o kadar kalınlaştırırız."""
    # distanceTransform: her beyaz piksel siyaha ne kadar uzak? Çizginin ortası, kalınlığın yarısı kadar uzaktır
    uzaklik = cv2.distanceTransform(kare, cv2.DIST_L2, 3)
    kalinlik = 2 * np.percentile(uzaklik[uzaklik > 0], 90)
    eksik = 0.14 * kare.shape[0] - kalinlik
    if eksik < 1:
        return kare

    # Hafta 4: dilation. k boyunda kernel çizgiyi k-1 piksel kalınlaştırır; taşmasın diye önce kenara pay ekleriz
    k = round(eksik) + 1
    payli = cv2.copyMakeBorder(kare, k, k, k, k, cv2.BORDER_CONSTANT, value=0)
    return cv2.dilate(payli, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))


def agirlik_merkezini_ortala(tuval):
    """Hafta 3: kaydırma. MNIST'te rakamın ağırlık merkezi 14. pikseldedir, bizimkini de oraya kaydırırız."""
    m = cv2.moments(tuval)  # m00: toplam beyazlık, m10/m00: yatay merkez, m01/m00: dikey merkez
    dx = round(14 - m["m10"] / m["m00"])
    dy = round(14 - m["m01"] / m["m00"])
    return cv2.warpAffine(tuval, np.float32([[1, 0, dx], [0, 1, dy]]), (28, 28))
