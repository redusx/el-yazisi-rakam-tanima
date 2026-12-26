# Boş formu çizer: Word'e eklenecek resim (PNG) ve yazdırılacak A4 sayfası (PDF)

import os

import cv2
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from form import BOY, EN, ISARET, KOSELER, SOZLUK, kutu_yerleri

EN_COK_SORU = 10
A4_EN, A4_BOY = 2100, 2970  # 10 piksel = 1 mm
DPI = 254                   # yazıcıya ve Word'e "10 piksel = 1 mm" bilgisini verir (1 inç = 25,4 mm)
YAZI_TIPI = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")  # Türkçe harfleri var


def form_ciz(en_yuksek: list, hane_sayisi: int = 9) -> np.ndarray:
    """Boş formu çizer. en_yuksek: her sorunun en yüksek puanı, örneğin [20, 20, 20, 20, 20]"""
    soru_sayisi = len(en_yuksek)
    if not 1 <= soru_sayisi <= EN_COK_SORU:
        raise ValueError("Soru sayısı 1 ile 10 arasında olmalı")
    if not 4 <= hane_sayisi <= 12:
        raise ValueError("Öğrenci numarası 4 ile 12 hane arasında olmalı")
    if not all(1 <= puan <= 100 for puan in en_yuksek):
        raise ValueError("Bir sorunun en yüksek puanı 1 ile 100 arasında olmalı")

    goruntu = np.full((BOY, EN), 255, np.uint8)  # Hafta 6: beyaz matris
    for kose, (x, y) in enumerate(KOSELER):
        goruntu[y:y + ISARET, x:x + ISARET] = cv2.aruco.generateImageMarker(
            SOZLUK, (soru_sayisi - 1) * 4 + kose, ISARET)

    resim = Image.fromarray(goruntu)
    kalem = ImageDraw.Draw(resim)
    yerler = kutu_yerleri(soru_sayisi, hane_sayisi)

    kalem.text((110, 85), "Öğrenci no", font=yazi_tipi(38), fill=30, anchor="lm")
    for x, y, en, boy in yerler["numara"]:
        kalem.rectangle((x, y, x + en, y + boy), outline=40, width=3)

    dar = yerler["puan"][0][2] < 170  # çok soruluk formda "Soru 10" yazısı kutuya sığmaz
    basliklar = [f"S{i + 1}" if dar else f"Soru {i + 1}" for i in range(soru_sayisi)] + ["Toplam"]
    for (x, y, en, boy), baslik, puan in zip(yerler["puan"] + [yerler["toplam"]], basliklar,
                                             list(en_yuksek) + [sum(en_yuksek)]):
        kalem.rectangle((x, y - 52, x + en, y), outline=40, width=3)    # başlık
        kalem.rectangle((x, y, x + en, y + boy), outline=40, width=3)   # puanın yazılacağı yer
        kalem.text((x + 12, y - 25), baslik, font=yazi_tipi(27), fill=30, anchor="lm")
        kalem.text((x + en - 10, y - 25), f"/{puan}", font=yazi_tipi(23), fill=110, anchor="rm")

    kalem.text((EN // 2, 412), "Puanları tam sayı olarak, kutunun içine ve rakamları birbirine değdirmeden yazın.",
               font=yazi_tipi(25), fill=60, anchor="mm")
    kalem.text((EN // 2, 441), "Hiçbir kutuyu boş bırakmayın, puan yoksa 0 yazın.",
               font=yazi_tipi(25), fill=60, anchor="mm")
    return np.array(resim)


def yazi_tipi(boyut: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(YAZI_TIPI, boyut)


def a4_sayfasi(form_goruntusu: np.ndarray) -> np.ndarray:
    """Formu boş bir A4 sayfasının başına yerleştirir."""
    sayfa = np.full((A4_BOY, A4_EN), 255, np.uint8)
    sayfa[150:150 + BOY, 150:150 + EN] = form_goruntusu
    return sayfa


def png_kaydet(goruntu: np.ndarray, yol) -> None:
    """Word'e eklenecek resim. DPI bilgisi sayesinde gerçek boyutunda (180 mm) açılır."""
    Image.fromarray(goruntu).save(yol, format="PNG", dpi=(DPI, DPI), optimize=True)


def pdf_kaydet(sayfalar: list, yol) -> None:
    """Sayfaları (A4 görüntüleri) tek bir PDF dosyasına yazar."""
    ilk, *digerleri = [Image.fromarray(sayfa) for sayfa in sayfalar]
    ilk.save(yol, format="PDF", resolution=DPI, quality=95, save_all=True, append_images=digerleri)
