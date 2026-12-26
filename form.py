# Form: fotoğrafta bul, düzelt, kutuları kes
#
# Boş formu da biz çizdiğimiz için (arayuz/form_ciz.py) her kutunun yerini önceden biliyoruz.
# Bu yüzden fotoğraftaki formu çizildiği boyuta geri getirmek yetiyor: 1800 x 460 piksel, 10 piksel = 1 mm.

import cv2
import numpy as np

EN, BOY = 1800, 460   # formun boyutu (18 cm x 4,6 cm)
ISARET = 60           # köşe işaretinin boyutu (6 mm)
KOSELER = [(20, 20), (1720, 20), (1720, 380), (20, 380)]  # işaretlerin yeri: sol üst, sağ üst, sağ alt, sol alt

# ArUco: OpenCV'nin tanıdığı hazır kare işaretler. Her işaretin bir numarası var
SOZLUK = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
BULUCU = cv2.aruco.ArucoDetector(SOZLUK)


class FormBulunamadi(Exception):
    """Fotoğraf okunamadı. Mesajı, öğretmene ne yapması gerektiğini söyler."""


def kutu_yerleri(soru_sayisi, hane_sayisi=9):
    """Formdaki kutuların yerleri. Her kutu: (x, y, en, boy)"""
    en = min(200, int(1580 / (soru_sayisi + 1.5)))  # soru çoksa kutular daralır; toplam kutusu 1,5 kat geniş
    return {"numara": [(420 + i * 100, 30, 100, 110) for i in range(hane_sayisi)],
            "puan": [(110 + i * en, 232, en, 144) for i in range(soru_sayisi)],
            "toplam": (110 + soru_sayisi * en, 232, int(1.5 * en), 144)}


def formu_duzelt(gri):
    """Fotoğraftaki formu bulur, yamukluğunu giderir. Düz formu ve kaç soruluk olduğunu döndürür."""
    isaretler, numaralar, _ = BULUCU.detectMarkers(gri)
    if len(isaretler) != 4:
        raise FormBulunamadi("Fotoğrafta tek form olmalı ve dört köşesi de görünmeli. Yeniden çek.")

    # İşaretin numarası iki şey söyler: hangi köşe (numara % 4) ve form kaç soruluk (numara // 4 + 1)
    sira = np.argsort(numaralar.ravel())  # sol üst, sağ üst, sağ alt, sol alt
    soru_sayisi = int(numaralar.min()) // 4 + 1

    # Hafta 3'teki döndürmenin genel hâli: noktaların fotoğraftaki yerini formdaki yerine taşıyan 3x3 matris
    fotograftaki = np.float32([isaretler[i] for i in sira]).reshape(-1, 2)  # 4 işaretin 4'er köşesi = 16 nokta
    formdaki = np.float32([[(x, y), (x + ISARET, y), (x + ISARET, y + ISARET), (x, y + ISARET)]
                           for x, y in KOSELER]).reshape(-1, 2)
    matris, _ = cv2.findHomography(fotograftaki, formdaki)
    return cv2.warpPerspective(gri, matris, (EN, BOY)), soru_sayisi


def kutuyu_oturt(duz_form, kutu):
    """Kâğıt kıvrıksa kutu birkaç mm kayar. Hafta 7'deki koordinat arama: basılı çizgilerini bulup yerini düzeltir."""
    x, y, en, boy = kutu
    sutunlar = duz_form[y + 30:y + boy - 30].mean(axis=0)     # her sütunun ortalama rengi (0 siyah, 255 beyaz)
    satirlar = duz_form[:, x + 30:x + en - 30].mean(axis=1)   # her satırın ortalama rengi

    # Kutuyu 3 mm sola, sağa, yukarı, aşağı kaydır; karşılıklı iki kenarın ikisinin de koyu olduğu yeri seç
    kaymalar = range(-30, 31)
    dx = min(kaymalar, key=lambda k: max(sutunlar[x + k], sutunlar[x + en + k]))
    dy = min(kaymalar, key=lambda k: max(satirlar[y + k], satirlar[y + boy + k]))
    return x + dx, y + dy, en, boy


def kutuyu_kes(goruntu, kutu):
    """Hafta 2: kırpma. Kutunun kendi çizgisi girmesin diye 1 mm içeriden keser."""
    x, y, en, boy = kutu
    return goruntu[y + 10:y + boy - 10, x + 10:x + en - 10]
