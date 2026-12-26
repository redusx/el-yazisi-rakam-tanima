# Yapay sınav kâğıdı üretici
#
# Gerçek kâğıtlar gelene kadar formu okuyan kodu denemek için kullanılır:
#   - Form, programın kendi çizdiği formdur (arayuz/form_ciz.py).
#   - Rakamlar MNIST'ten alınır; "test" bölümündekileri model eğitimde görmemiştir.
#   - Fotoğraf; eğiklik, gölge, gürültü, hafif kıvrılma ve dönme ile gerçeğe benzetilir.
# Gerçek kâğıdın yerini tutmaz: gerçek el yazısı ve telefon fotoğrafı daha zordur.

import cv2
import numpy as np

from arayuz.form_ciz import form_ciz
from form import kutu_yerleri

KAGIT = 243      # kâğıdın gri değeri (tam beyaz değil)
SAYFA_EN = 2100  # A4 genişliği, 10 piksel = 1 mm


def sayfaya_koy(form_goruntusu, sayfa_boyu=1250):
    """Formu bir sınav kâğıdının başına koyar, altına soru metnine benzeyen satırlar yazar."""
    sayfa = np.full((sayfa_boyu, SAYFA_EN), KAGIT, np.uint8)
    boy, en = form_goruntusu.shape
    sayfa[110:110 + boy, 150:150 + en] = np.minimum(form_goruntusu, KAGIT)
    for i in range(6):
        cv2.putText(sayfa, "1) Asagidaki sorulari cevaplayiniz ve islemleri gosteriniz ....",
                    (170, 110 + boy + 130 + i * 90), cv2.FONT_HERSHEY_SIMPLEX, 1.3, 60, 2, cv2.LINE_AA)
    return sayfa


def fotografla(sayfa, rng, kivrilma=8, yon=None, egiklik=100):
    """Kâğıdın masada, elle çekilmiş telefon fotoğrafına benzer bir görüntü üretir.

    kivrilma: kâğıdın ortasının en fazla kaç piksel kayacağı (10 piksel = 1 mm)
    yon: fotoğrafın kaç kez 90 derece döneceği; verilmezse rastgele
    egiklik: kâğıdın köşeleri, 2400 piksellik fotoğrafta en fazla kaç piksel oynasın"""
    boy, en = sayfa.shape

    # Kâğıt hafif kıvrık: ortası yukarı ya da aşağı kayar
    yy, xx = np.mgrid[0:boy, 0:en].astype(np.float32)
    kayma = rng.uniform(-kivrilma, kivrilma) * np.sin(np.pi * xx / en)
    sayfa = cv2.remap(sayfa, xx, yy + kayma, cv2.INTER_LINEAR, borderValue=KAGIT)

    # Telefon kâğıda tam tepeden bakmıyor: köşeler rastgele oynar (perspektif)
    foto_en, foto_boy = 2400, round(2400 * boy / en) + 72
    kaynak = np.float32([[0, 0], [en, 0], [en, boy], [0, boy]])
    hedef = np.float32([[170, 140], [foto_en - 170, 140],
                        [foto_en - 170, foto_boy - 130], [170, foto_boy - 130]])
    hedef += rng.uniform(-egiklik, egiklik, (4, 2)).astype(np.float32)
    donusum = cv2.getPerspectiveTransform(kaynak, hedef)
    kagit = cv2.warpPerspective(sayfa, donusum, (foto_en, foto_boy), flags=cv2.INTER_AREA)
    kagit_alani = cv2.warpPerspective(np.full_like(sayfa, 255), donusum, (foto_en, foto_boy)) > 127
    masa = 85 + cv2.GaussianBlur(rng.normal(0, 40, (foto_boy, foto_en)).astype(np.float32), (0, 0), 3)
    foto = np.where(kagit_alani, kagit.astype(np.float32), masa)

    # Gölge: ışık bir taraftan gelir, öbür taraf yarı yarıya kararır
    yy, xx = np.mgrid[0:foto_boy, 0:foto_en].astype(np.float32)
    aci = rng.uniform(0, 2 * np.pi)
    golge = np.cos(aci) * xx / foto_en + np.sin(aci) * yy / foto_boy
    golge = (golge - golge.min()) / (golge.max() - golge.min())
    foto = foto * (1 - 0.5 * golge)

    # Hafif bulanıklık, gürültü ve JPEG sıkıştırması
    foto = cv2.GaussianBlur(foto, (3, 3), 0) + rng.normal(0, 5, foto.shape)
    foto = np.clip(foto, 0, 255).astype(np.uint8)
    foto = cv2.imdecode(cv2.imencode(".jpg", foto, [cv2.IMWRITE_JPEG_QUALITY, 85])[1], 0)
    return np.rot90(foto, int(rng.integers(4)) if yon is None else yon).copy()


def zorlastir(foto, kosul, rng):
    """Fotoğrafı, çekerken sık karşılaşılan bir soruna göre bozar."""
    boy, en = foto.shape
    if kosul == "keskin gölge":  # kâğıdın üstüne telefonu tutan elin gölgesi düşmüş
        sol = rng.uniform(0.2, 0.6) * en
        isik = np.ones((boy, en), np.float32)
        cv2.fillPoly(isik, [np.int32([[sol, 0], [sol + 450, 0], [sol + 600, boy], [sol + 200, boy]])], 0.45)
        foto = foto * cv2.GaussianBlur(isik, (0, 0), 6)
    elif kosul == "karanlık":  # loş oda: az ışık, belirgin gürültü
        foto = foto * 0.3 + rng.normal(0, 7, foto.shape)
    elif kosul == "WhatsApp":  # küçültülmüş ve sıkıştırılmış
        oran = 1280 / max(boy, en)
        foto = cv2.resize(foto, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA)
        foto = cv2.imdecode(cv2.imencode(".jpg", foto, [cv2.IMWRITE_JPEG_QUALITY, 55])[1], 0)
    elif kosul == "titreme":  # çekerken telefon oynamış: her nokta 9 piksellik bir çizgiye yayılır
        cizgi = np.zeros((9, 9), np.float32)
        cizgi[4, :] = 1
        cizgi = cv2.warpAffine(cizgi, cv2.getRotationMatrix2D((4, 4), rng.uniform(0, 180), 1), (9, 9))
        foto = cv2.filter2D(foto, -1, cizgi / cizgi.sum())
    else:
        raise ValueError(f"Bilinmeyen koşul: {kosul}")
    return np.clip(foto, 0, 255).astype(np.uint8)


def mnist_rakamlari(bolum="test"):
    """MNIST görüntülerini rakama göre ayırır: sonuc[7] bütün 7'lerdir.

    "test": model hiç görmedi, sonuç ölçmek için. "dogrulama": eğitimin son 6.000 görüntüsü,
    ayar denemek için."""
    from tensorflow import keras  # yalnızca gerektiğinde yüklenir, TensorFlow yavaş açılıyor
    (x_egitim, y_egitim), (x_test, y_test) = keras.datasets.mnist.load_data()
    x, y = (x_test, y_test) if bolum == "test" else (x_egitim[54000:], y_egitim[54000:])
    return [x[y == rakam] for rakam in range(10)]


def sayi_yaz(goruntu, kutu, metin, rakamlar, rng, aralik=(-3, 14), kalin=0, yana=5):
    """Kutunun içine, MNIST'ten rastgele seçilmiş rakamlarla bir sayı "yazar".

    aralik: iki rakam arasındaki boşluk (piksel); eksi değerde rakamlar üst üste biner
    kalin: 0'dan büyükse yazı bu kadar piksel kalınlaştırılır (kalın uçlu kalem)
    yana: yazı, kutunun ortasından en fazla bu kadar piksel sağa ya da sola kayar"""
    x, y, en, boy = kutu
    yukseklik = rng.integers(62, 92)   # 6-9 mm
    incelik = int(rng.integers(1, 6))  # MNIST kalın kalemle yazılmış; tükenmez kalem gibi inceltir
    murekkep = rng.uniform(30, 110)    # siyah, mavi ya da kırmızı kalemin gri değeri

    parcalar = []
    for rakam in metin:
        resim = rakamlar[int(rakam)][rng.integers(len(rakamlar[int(rakam)]))]
        satirlar, sutunlar = np.where(resim > 40)
        resim = resim[satirlar.min():satirlar.max() + 1, sutunlar.min():sutunlar.max() + 1]
        oran = yukseklik / max(resim.shape)
        resim = cv2.resize(resim, None, fx=oran, fy=oran, interpolation=cv2.INTER_CUBIC)
        if kalin:
            resim = cv2.copyMakeBorder(resim, kalin, kalin, kalin, kalin, cv2.BORDER_CONSTANT, value=0)
            resim = cv2.dilate(resim, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kalin, kalin)))
        else:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (incelik, incelik))
            resim = cv2.erode(resim, kernel, borderValue=0)
        parcalar.append(resim)

    araliklar = [int(rng.integers(*aralik)) for _ in parcalar[1:]] + [0]
    genislik = sum(p.shape[1] for p in parcalar) + sum(araliklar)
    if genislik > en - 26:  # sığmıyorsa bütün sayıyı küçült
        oran = (en - 26) / genislik
        parcalar = [cv2.resize(p, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA) for p in parcalar]
        araliklar = [int(a * oran) for a in araliklar]
        genislik = sum(p.shape[1] for p in parcalar) + sum(araliklar)

    sol = x + (en - genislik) // 2 + int(rng.integers(-yana, yana + 1))
    sol = min(sol, x + en - 4 - genislik)
    for parca, aralik in zip(parcalar, araliklar):
        ust = max(y + 4, y + (boy - parca.shape[0]) // 2 + int(rng.integers(-7, 8)))
        sol = max(x + 4, sol)
        alan = goruntu[ust:ust + parca.shape[0], sol:sol + parca.shape[1]]
        koyuluk = parca[:alan.shape[0], :alan.shape[1]] / 255.0
        alan[:] = np.minimum(alan, 255 - (255 - murekkep) * koyuluk).astype(np.uint8)
        sol += parca.shape[1] + aralik


def rastgele_kagit(soru_sayisi, rng, rakamlar, hane_sayisi=9, toplam_farki=0, sayfa_boyu=1250,
                   aralik=(-3, 14), kalin=0, yana=5, **foto_ayarlari):
    """Rastgele doldurulmuş bir kâğıdın fotoğrafını ve üzerinde yazan doğru değerleri üretir.

    toplam_farki: öğretmen toplarken bu kadar yanılmış olsun
    sayfa_boyu: kâğıdın ne kadarı çekilmiş; 1250 = üst 125 mm, 2970 = bütün A4 sayfası
    aralik, kalin, yana: puanların nasıl yazıldığı (sayi_yaz'daki gibi)"""
    en_yuksek = [100 // soru_sayisi] * soru_sayisi
    puanlar = [int(p) for p in rng.integers(0, en_yuksek[0] + 1, soru_sayisi)]
    gercek = {"en_yuksek": en_yuksek, "puanlar": puanlar,
              "yazilan_toplam": sum(puanlar) + toplam_farki,
              "ogrenci_no": "".join(str(r) for r in rng.integers(0, 10, hane_sayisi))}

    kagit = form_ciz(en_yuksek, hane_sayisi)
    yerler = kutu_yerleri(soru_sayisi, hane_sayisi)
    for kutu, rakam in zip(yerler["numara"], gercek["ogrenci_no"]):
        sayi_yaz(kagit, kutu, rakam, rakamlar, rng, kalin=kalin)
    for kutu, puan in zip(yerler["puan"] + [yerler["toplam"]], puanlar + [gercek["yazilan_toplam"]]):
        sayi_yaz(kagit, kutu, str(puan), rakamlar, rng, aralik, kalin, yana)
    return fotografla(sayfaya_koy(kagit, sayfa_boyu), rng, **foto_ayarlari), gercek
