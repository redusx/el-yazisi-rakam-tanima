# Puan formu: ölçüleri, çizilmesi, fotoğrafta bulunması ve düzeltilmesi
#
# Formu çizen ve okuyan kod aynı ölçüleri kullanır. Fotoğraftaki form düzeltilip çizildiği
# boyuta getirildiği için her kutunun yeri önceden bilinir; yalnızca kâğıdın kıvrıklığından gelen
# 1-3 mm'lik kayma düzeltilir (kutuyu_oturt).

import itertools
import os

import cv2
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MM = 10                          # formda 1 mm = 10 piksel
EN, BOY = 180 * MM, 46 * MM      # formun boyutu
A4_EN, A4_BOY = 210 * MM, 297 * MM
DPI = 25.4 * MM                  # yazıcıya ve Word'e "10 piksel = 1 mm" bilgisini verir (1 inç = 25,4 mm)

ISARET = 6 * MM                  # köşe işaretinin boyutu
KENAR = 2 * MM                   # işaretin çevresindeki beyaz boşluk (bulunabilmesi için gerekli)
# İşaretlerin sol üst noktaları. Sıra: sol üst, sağ üst, sağ alt, sol alt
KOSELER = [(KENAR, KENAR), (EN - KENAR - ISARET, KENAR),
           (EN - KENAR - ISARET, BOY - KENAR - ISARET), (KENAR, BOY - KENAR - ISARET)]

EN_COK_SORU = 10
KIRPMA_PAYI = 1 * MM             # kutu çizgisi görüntüye girmesin diye 1 mm içeriden keseriz
ARAMA = 3 * MM                   # kâğıt kıvrıksa kutunun çizgisi en çok bu kadar uzakta aranır
EN_SILIK_CIZGI = 0.15            # kutunun basılı çizgisi kâğıttan en az %15 koyu olmalı
EN_COK_HATA = 8                  # dört işaret gerçekten aynı formunsa köşeler en çok bu kadar piksel şaşar

# ArUco: OpenCV'nin tanıdığı hazır kare işaretler. Bu sözlükte 50 farklı 4x4'lük desen var.
SOZLUK = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
BULUCU = cv2.aruco.ArucoDetector(SOZLUK, cv2.aruco.DetectorParameters())

YAZI_TIPI = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")  # Türkçe harfleri var


class FormBulunamadi(Exception):
    """Fotoğraf okunamadı. Mesajı, öğretmene ne yapması gerektiğini söyler."""


# --- Formun ölçüleri ve çizilmesi ---

def kutu_yerleri(soru_sayisi: int, hane_sayisi: int = 9) -> dict:
    """Formdaki kutuların yerleri. Her kutu: (x, y, en, boy), piksel cinsinden."""
    numara = [(420 + i * 100, 30, 100, 110) for i in range(hane_sayisi)]
    # Puan satırı 158 mm. Toplam kutusu 1,5 soru kutusu genişliğinde; kutular en fazla 20 mm.
    en = min(20 * MM, int(158 * MM / (soru_sayisi + 1.5)))
    puan = [(110 + i * en, 232, en, 144) for i in range(soru_sayisi)]
    toplam = (110 + soru_sayisi * en, 232, int(1.5 * en), 144)
    return {"numara": numara, "puan": puan, "toplam": toplam}


def isaret_numarasi(soru_sayisi: int, kose: int) -> int:
    """Köşe işaretinin numarası. Hem hangi köşe olduğunu hem de formun kaç soruluk olduğunu taşır.
    Örnek: 5 soruluk formun işaretleri 16, 17, 18, 19."""
    return (soru_sayisi - 1) * 4 + kose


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
            SOZLUK, isaret_numarasi(soru_sayisi, kose), ISARET)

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
    sayfa[15 * MM:15 * MM + BOY, 15 * MM:15 * MM + EN] = form_goruntusu
    return sayfa


def png_kaydet(goruntu: np.ndarray, yol) -> None:
    """Word'e eklenecek resim. DPI bilgisi sayesinde gerçek boyutunda (180 mm) açılır."""
    Image.fromarray(goruntu).save(yol, format="PNG", dpi=(DPI, DPI), optimize=True)


def pdf_kaydet(sayfalar: list, yol) -> None:
    """Sayfaları (A4 görüntüleri) tek bir PDF dosyasına yazar."""
    ilk, *digerleri = [Image.fromarray(sayfa) for sayfa in sayfalar]
    ilk.save(yol, format="PDF", resolution=DPI, quality=95, save_all=True, append_images=digerleri)


# --- Fotoğrafta bulma ve düzeltme ---

def fotograf_oku(yol) -> np.ndarray:
    """Hafta 2: fotoğrafı gri seviyede okur.

    cv2.imread yerine dosyanın içeriğini okuyup imdecode ile çözüyoruz: imread, Windows'ta adında
    Türkçe harf olan dosyaları açamıyor."""
    with open(yol, "rb") as dosya:
        return fotograf_coz(dosya.read())


def fotograf_coz(veri: bytes) -> np.ndarray:
    """Bellekteki fotoğraf dosyasını gri görüntüye çevirir. Ekrandan yüklenen fotoğraf diske yazılmaz."""
    gri = cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_GRAYSCALE) if veri else None
    if gri is None:
        raise FormBulunamadi("Dosya açılamadı. Fotoğrafı JPEG olarak kaydedip yeniden yükle.")
    return gri


def formu_duzelt(gri: np.ndarray) -> tuple:
    """Fotoğraftaki formu bulur, eğikliğini giderip çizildiği boyuta (1800 x 460) getirir.
    Düzeltilmiş görüntüyü ve formun kaç soruluk olduğunu döndürür."""
    isaretler, numaralar, _ = BULUCU.detectMarkers(gri)

    # Bulunan işaretleri soru sayısına ve köşesine göre ayır:
    # gruplar[5] = [sol üst adayları, sağ üst adayları, sağ alt adayları, sol alt adayları]
    gruplar = {}
    for isaret, numara in zip(isaretler, [] if numaralar is None else numaralar.ravel()):
        if numara < 4 * EN_COK_SORU:
            grup = gruplar.setdefault(int(numara) // 4 + 1, [[], [], [], []])
            grup[numara % 4].append(isaret.reshape(4, 2))

    # Alttan ya da yandan başka bir kâğıdın köşesi de görünebilir. Bu yüzden her köşe için birer aday
    # alıp dördünün gerçekten tek bir form oluşturup oluşturmadığına bakıyoruz.
    formlar = []
    for soru_sayisi, adaylar in gruplar.items():
        for dort_isaret in itertools.product(*adaylar):
            donusum, hata = perspektifi_bul(dort_isaret)
            if hata <= EN_COK_HATA:
                formlar.append((donusum, soru_sayisi))

    if len(formlar) > 1:
        raise FormBulunamadi("Fotoğrafta birden fazla form var. Her kâğıdı ayrı çek.")
    if not formlar:
        raise FormBulunamadi("Formun dört köşesi de fotoğrafta görünmeli ve kâğıt düz durmalı. Yeniden çek.")

    donusum, soru_sayisi = formlar[0]
    return cv2.warpPerspective(gri, donusum, (EN, BOY)), soru_sayisi


def perspektifi_bul(dort_isaret: tuple) -> tuple:
    """Fotoğraftaki dört işareti formdaki yerlerine taşıyan dönüşümü hesaplar.

    Hafta 3'teki döndürme ve boyutlandırmanın genel hâli: 3x3'lük bir matris, eğik çekilmiş
    dörtgeni dikdörtgene çevirir. İkinci değer, dönüşümden sonra köşelerin olması gereken yerden
    en fazla kaç piksel uzakta kaldığıdır; işaretler farklı kâğıtlardan geliyorsa büyük çıkar."""
    fotograftaki = np.float32(dort_isaret).reshape(-1, 2)  # 4 işaret x 4 köşe = 16 nokta
    formdaki = np.float32([[(x, y), (x + ISARET, y), (x + ISARET, y + ISARET), (x, y + ISARET)]
                           for x, y in KOSELER]).reshape(-1, 2)
    donusum, _ = cv2.findHomography(fotograftaki, formdaki)
    if donusum is None:
        return None, np.inf
    varis = cv2.perspectiveTransform(fotograftaki[:, np.newaxis], donusum)[:, 0]
    return donusum, float(np.linalg.norm(varis - formdaki, axis=1).max())


def kutuyu_oturt(duz_form: np.ndarray, kutu: tuple) -> tuple:
    """Kâğıt kıvrıksa kutu, hesaplanan yerinden kayar. Basılı çizgilerini bulup yerini düzeltir.

    Hafta 7: koordinat arama. Kutunun sol ve sağ çizgisi, görüntüde koyu birer sütundur; üst ve alt
    çizgisi koyu birer satırdır. Kutuyu 3 mm soldan 3 mm sağa, 3 mm yukarıdan 3 mm aşağıya kaydırıp
    karşılıklı iki çizginin de koyu olduğu yeri seçiyoruz (en_iyi_kayma)."""
    x, y, en, boy = kutu
    sutunlar = 255 - duz_form[y + ARAMA:y + boy - ARAMA, x - ARAMA:x + en + ARAMA + 1].mean(axis=0)
    satirlar = 255 - duz_form[y - ARAMA:y + boy + ARAMA + 1, x + ARAMA:x + en - ARAMA].mean(axis=1)
    return x + en_iyi_kayma(sutunlar, en), y + en_iyi_kayma(satirlar, boy), en, boy


def en_iyi_kayma(koyuluk: np.ndarray, aralik: int) -> int:
    """Aralarında `aralik` piksel olan iki çizginin kaç piksel kaydığını bulur.

    Asıl ölçü, iki çizgiden silik olanın koyuluğu: ikisi de koyu olmalı. Böylece kutunun içine yazılmış
    düz bir "1" ya da 7'nin kalın üst çizgisi, kutunun çizgisi sanılmaz. Koyu olana da az bir pay
    veriyoruz; çizgilerden biri hiç basılmamışsa yeri öteki gösterir."""
    adet = 2 * ARAMA + 1  # denenecek yer sayısı: -30, ..., 0, ..., +30 piksel
    ilk, ikinci = koyuluk[:adet], koyuluk[aralik:aralik + adet]
    puan = np.minimum(ilk, ikinci) + 0.2 * np.maximum(ilk, ikinci)
    return int(puan.argmax()) - ARAMA


def cizgiler_yerinde_mi(duz_form: np.ndarray, kutu: tuple) -> bool:
    """Kutunun dört kenarında gerçekten basılı çizgi var mı?

    Kâğıt çok kıvrıksa çizgiler aradığımız yerin dışında kalır. O zaman kutu yanlış yere oturmuştur ve
    içinden okunan sayıya güvenilmez."""
    x, y, en, boy = kutu
    kagit = np.median(duz_form[y:y + boy, x:x + en])
    satirlar, sutunlar = slice(y + ARAMA, y + boy - ARAMA), slice(x + ARAMA, x + en - ARAMA)
    kenarlar = [duz_form[satirlar, x], duz_form[satirlar, x + en],      # sol, sağ
                duz_form[y, sutunlar], duz_form[y + boy, sutunlar]]     # üst, alt
    return all(kenar.mean() < (1 - EN_SILIK_CIZGI) * kagit for kenar in kenarlar)


def kutuyu_kes(goruntu: np.ndarray, kutu: tuple) -> np.ndarray:
    """Hafta 2: kırpma. Kutunun içini, çizgisi girmesin diye 1 mm içeriden keser."""
    x, y, en, boy = kutu
    return goruntu[y + KIRPMA_PAYI:y + boy - KIRPMA_PAYI, x + KIRPMA_PAYI:x + en - KIRPMA_PAYI]
