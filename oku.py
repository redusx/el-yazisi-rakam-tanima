# Okuma: fotoğraf girer, puanlar çıkar
#
# Bütün program kagidi_oku fonksiyonunda özetlenir:
#   formu düzelt -> siyah-beyaz yap -> kutuları kes -> rakamlara ayır -> CNN'e sor -> toplamı kontrol et

import os

import cv2
import numpy as np

from form import FormBulunamadi, formu_duzelt, kutu_yerleri, kutuyu_kes, kutuyu_oturt
from kontrol import BASKA_FORM, KONTROL_ET, TAMAM, YENIDEN_CEK, puanlari_kontrol_et
from on_isleme import maskeyi_28x28_yap


def modelleri_yukle():
    """İki CNN var. rakam: bu hangi rakam (0-9)?  yapisik: bu parça tek rakam mı, birbirine değen iki rakam mı?"""
    from tensorflow import keras  # TensorFlow yavaş açılır, yalnızca gerekince yükleriz
    klasor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")
    return {"rakam": keras.models.load_model(os.path.join(klasor, "rakam_cnn_v2.keras")),
            "yapisik": keras.models.load_model(os.path.join(klasor, "yapisik_cnn.keras"))}


def kagidi_oku(gri, en_yuksek, hane_sayisi, modeller):
    """Bir kâğıdın gri fotoğrafını okur ve kontrol eder. en_yuksek: her sorunun en yüksek puanı, örneğin [20, 20, 20]"""
    try:
        duz_form, soru_sayisi = formu_duzelt(gri)
    except FormBulunamadi as hata:
        return {"durum": YENIDEN_CEK, "nedenler": [str(hata)]}
    if soru_sayisi != len(en_yuksek):
        return {"durum": BASKA_FORM, "form": duz_form,
                "nedenler": [f"Bu form {soru_sayisi} soruluk, seçilen sınav {len(en_yuksek)} soruluk"]}

    # Bütün kutuları oku
    siyah_beyaz = esikle(duz_form)
    yerler = kutu_yerleri(soru_sayisi, hane_sayisi)
    numara = [kutuyu_oku(duz_form, siyah_beyaz, yer, modeller, tek_rakam=True) for yer in yerler["numara"]]
    puan = [kutuyu_oku(duz_form, siyah_beyaz, yer, modeller) for yer in yerler["puan"]]
    toplam = kutuyu_oku(duz_form, siyah_beyaz, yerler["toplam"], modeller)

    # Sağlama: puanların toplamı, öğretmenin yazdığı toplama eşit mi?
    puanlar = [kutu["deger"] for kutu in puan]
    nedenler, supheli_kutular = puanlari_kontrol_et(puanlar, toplam["deger"], en_yuksek)
    adlar = [f"Soru {i + 1}" for i in range(soru_sayisi)] + ["Toplam"]
    for i, kutu in enumerate(puan + [toplam]):
        if kutu["yapisik"]:
            nedenler.append(f"{adlar[i]} kutusunda rakamlar birbirine değiyor olabilir")
            supheli_kutular.append(i)

    haneler = [kutu["deger"] for kutu in numara]
    if None in haneler:
        nedenler.append("Öğrenci numarası okunamadı")

    return {"durum": KONTROL_ET if nedenler else TAMAM,
            "nedenler": nedenler,
            "supheli_kutular": supheli_kutular,
            "ogrenci_no": None if None in haneler else "".join(str(hane) for hane in haneler),
            "puanlar": puanlar,
            "yazilan_toplam": toplam["deger"],
            "hesaplanan_toplam": None if None in puanlar else sum(puanlar),
            "kutular": {"numara": numara, "puan": puan, "toplam": toplam},
            "form": duz_form}


def isigi_esitle(gri):
    """Gölgeyi siler: kâğıt her yerde beyaz, yazı koyu olur."""
    yumusak = cv2.GaussianBlur(gri, (5, 5), 0)
    # Hafta 4-5: closing. Kernel (6 mm) yazıdan kalın olduğu için yazı silinir, geriye kâğıdın aydınlığı kalır
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))
    kagit = cv2.morphologyEx(yumusak, cv2.MORPH_CLOSE, kernel)
    return cv2.divide(yumusak, kagit, scale=255)  # aydınlığa bölünce gölgedeki kâğıt da 255 olur


def esikle(gri):
    """Hafta 10: adaptive eşikleme. Yazı beyaz, kâğıt siyah olur."""
    return cv2.adaptiveThreshold(isigi_esitle(gri), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 75, 15)


def kutuyu_oku(duz_form, siyah_beyaz, yer, modeller, tek_rakam=False):
    """Tek kutuyu okur: "15" yazıyorsa deger 15 olur. Boş kutuda deger None'dır."""
    yer = kutuyu_oturt(duz_form, yer)
    rakamlar = rakamlara_ayir(kutuyu_kes(siyah_beyaz, yer), tek_rakam)
    if not rakamlar:
        return {"yer": yer, "deger": None, "yapisik": False, "olasiliklar": np.zeros((0, 10))}

    girdi = np.stack([maskeyi_28x28_yap(rakam, ortala=True)["sonuc"] for rakam in rakamlar])[..., np.newaxis]
    olasiliklar = np.array(modeller["rakam"](girdi))        # her rakam için 10 olasılık
    okunan = olasiliklar.argmax(axis=1)                     # en olası rakamlar, örneğin [1, 5]
    yapisik = np.array(modeller["yapisik"](girdi)) > 0.9    # ikinci CNN %90'dan eminse rakamlar değiyordur
    return {"yer": yer, "deger": int("".join(str(rakam) for rakam in okunan)), "yapisik": bool(yapisik.any()),
            "olasiliklar": olasiliklar}


def rakamlara_ayir(kutu, tek_rakam=False):
    """Siyah-beyaz kutudaki yazıyı rakamlara böler: "15" için iki görüntü döndürür, soldan sağa.

    tek_rakam: öğrenci numarası kutusunda hep tek rakam vardır, bütün parçalar birleştirilir."""
    # Hafta 4-5: birbirine değen beyaz pikseller bir parçadır
    adet, etiketler, olculer, _ = cv2.connectedComponentsWithStats(kutu)
    parcalar = []
    for etiket in range(1, adet):  # 0 = arka plan
        x, y, en, boy, alan = olculer[etiket]
        if alan >= 50:             # daha küçüğü tozdur
            maske = np.where(etiketler == etiket, 255, 0).astype(np.uint8)
            parcalar.append({"sol": x, "sag": x + en, "boy": boy, "maske": maske})
    parcalar.sort(key=lambda parca: parca["sol"])

    # Rakamın bir parçası kopuk olabilir (5'in üst çizgisi gibi): en az 1 mm üst üste duran iki parça aynı rakamdır
    rakamlar = []
    for parca in parcalar:
        if rakamlar and (tek_rakam or parca["sol"] < rakamlar[-1]["sag"] - 10):
            onceki = rakamlar[-1]
            onceki["sag"] = max(onceki["sag"], parca["sag"])
            onceki["boy"] = max(onceki["boy"], parca["boy"])
            onceki["maske"] = onceki["maske"] | parca["maske"]
        else:
            rakamlar.append(parca)

    return [rakam["maske"] for rakam in rakamlar if rakam["boy"] >= 22]  # 2 mm'den kısa iz rakam değildir
