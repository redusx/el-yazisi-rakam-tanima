# Kâğıdı okuma: fotoğraf girer, puanlar ve kontrol sonucu çıkar
#
# Sıra: formu bul ve düzelt (form.py) -> kutuları kes -> eşikle -> rakamlara ayır
#       -> 28x28'e getir (on_isleme.py) -> CNN ile tanı -> toplamı kontrol et (kontrol.py)

import os

import cv2
import numpy as np

from form import FormBulunamadi, cizgiler_yerinde_mi, formu_duzelt, kutu_yerleri, kutuyu_kes, kutuyu_oturt
from kontrol import BASKA_FORM, KONTROL_ET, TAMAM, YENIDEN_CEK, puanlari_kontrol_et, supheli_ikili
from on_isleme import maskeyi_28x28_yap

MODEL_KLASORU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")
YAPISIK_ESIGI = 0.9    # ikinci model bu kadar eminse parçada birbirine değen iki rakam var demektir

KAGIT_KERNELI = 61     # kâğıdın aydınlığını bulan closing'in boyu: en kalın yazıdan büyük olmalı (6 mm)
EN_COK_KAYIP_KUTU = 1  # bir kutunun çizgisi silik basılmış olabilir; daha fazlasında kâğıt çok kıvrıktır

# Kutunun içindeki parçalar için sınırlar (10 piksel = 1 mm)
EN_KUCUK_LEKE = 50     # alanı bundan küçük parça toz ya da gürültüdür (0,5 mm²)
EN_KALIN_CIZGI = 9     # köşeye uzanan ve bundan ince parça, kutunun basılı çizgisidir
EN_KISA_RAKAM = 22     # bundan kısa parça tek başına rakam olamaz: "–", virgül, leke (2,2 mm)
EN_AZ_ORTUSME = 0.4    # yatayda bu kadar üst üste duran iki parça aynı rakamındır
EN_COK_ARALIK = 5      # 5'in ayrı yazılmış üst çizgisi, gövdesinden en çok bu kadar uzakta olur (0,5 mm)


def modelleri_yukle() -> dict:
    """Okumada kullanılan iki CNN'i yükler:
    rakam: 0-9 hangi rakam?   yapisik: parça tek rakam mı, birbirine değen iki rakam mı?"""
    from tensorflow import keras  # TensorFlow yavaş açıldığı için yalnızca gerektiğinde yüklenir
    return {"rakam": keras.models.load_model(os.path.join(MODEL_KLASORU, "rakam_cnn_v2.keras")),
            "yapisik": keras.models.load_model(os.path.join(MODEL_KLASORU, "yapisik_cnn.keras"))}


# --- Tek kutu ---

def isigi_esitle(gri: np.ndarray) -> np.ndarray:
    """Gölgeyi ve karanlığı giderir: kâğıt her yerde beyaz, yazı koyu olur."""
    yumusak = cv2.GaussianBlur(gri, (5, 5), 0)

    # Hafta 4-5: closing, kendi boyundan ince olan koyu çizgileri siler; geriye kâğıdın aydınlığı kalır.
    # Görüntüyü ona bölünce gölgedeki kâğıt da ışıktaki kâğıt da 255 olur.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (KAGIT_KERNELI, KAGIT_KERNELI))
    kagit = cv2.morphologyEx(yumusak, cv2.MORPH_CLOSE, kernel)
    return cv2.divide(yumusak, kagit, scale=255)


def esikle(gri: np.ndarray) -> np.ndarray:
    """Işık farkını giderir ve eşikler: yazı beyaz, kâğıt siyah olur."""
    # Hafta 10: adaptive eşikleme (ayarlar on_isleme.py'dekiyle aynı)
    return cv2.adaptiveThreshold(isigi_esitle(gri), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY_INV, 75, 15)


def rakamlara_ayir(kutu: np.ndarray, tek_rakam: bool = False) -> tuple:
    """Eşiklenmiş kutudaki yazıyı rakamlara böler, soldan sağa sıralı maskeler döndürür.

    tek_rakam: öğrenci numarası kutusu gibi içinde tek rakam olan kutuda bütün parçalar birleştirilir.
    İkinci değer (iz_var), kutuda rakama benzemeyen bir iz kaldıysa True olur."""
    # Hafta 4-5: birbirine değen beyaz pikseller bir "parça" oluşturur
    adet, etiketler, olculer, _ = cv2.connectedComponentsWithStats(kutu)
    boy, en = kutu.shape

    parcalar = []
    for etiket in range(1, adet):  # 0 = arka plan
        x, y, w, h, alan = olculer[etiket]
        # Kutunun basılı çizgisinden kalan parça incedir ve hep kutunun köşesine kadar uzanır.
        # Kenara yapışık yazılmış ince bir "1" köşeye uzanmaz, bu yüzden silinmez.
        kosede = (x == 0 or x + w == en) and (y == 0 or y + h == boy)
        cizgi_kalintisi = kosede and min(w, h) <= EN_KALIN_CIZGI
        if alan >= EN_KUCUK_LEKE and not cizgi_kalintisi:
            parcalar.append({"sol": x, "sag": x + w, "ust": y, "alt": y + h, "boy": h, "etiketler": [etiket]})

    # Aynı rakamın kopuk parçalarını birleştir
    gruplar = []
    for parca in sorted(parcalar, key=lambda p: p["sol"]):
        if gruplar and (tek_rakam or ayni_rakam_mi(gruplar[-1], parca)):
            grup = gruplar[-1]
            grup["sag"] = max(grup["sag"], parca["sag"])
            grup["ust"] = min(grup["ust"], parca["ust"])
            grup["alt"] = max(grup["alt"], parca["alt"])
            grup["boy"] = max(grup["boy"], parca["boy"])
            grup["etiketler"] += parca["etiketler"]
        else:
            gruplar.append(parca)

    maskeler = [np.where(np.isin(etiketler, grup["etiketler"]), 255, 0).astype(np.uint8)
                for grup in gruplar if grup["boy"] >= EN_KISA_RAKAM]
    return maskeler, len(maskeler) < len(gruplar)


def ayni_rakam_mi(rakam: dict, parca: dict) -> bool:
    """Rakamın sağında bulunan kopuk parça da o rakama mı ait?"""
    # 1. durum: yatayda üst üste duruyorlar. (Örtüşme eksi çıkarsa aralarında boşluk var demektir.)
    parca_eni = parca["sag"] - parca["sol"]
    ortusme = min(rakam["sag"], parca["sag"]) - parca["sol"]
    if ortusme > EN_AZ_ORTUSME * min(rakam["sag"] - rakam["sol"], parca_eni):
        return True

    # 2. durum: 5'in ayrı yazılmış üst çizgisi. Kısa ve yatık; rakamın hemen sağında, üst kısmında.
    kisa_ve_yatik = parca["boy"] < EN_KISA_RAKAM and parca_eni > 1.5 * parca["boy"]
    parca_ortasi = (parca["ust"] + parca["alt"]) / 2
    ust_kisimda = parca_ortasi < rakam["ust"] + 0.35 * (rakam["alt"] - rakam["ust"])
    return kisa_ve_yatik and ust_kisimda and ortusme >= -EN_COK_ARALIK


# --- Bütün kâğıt ---

def kutulari_oku(duz_form: np.ndarray, soru_sayisi: int, hane_sayisi: int, modeller: dict) -> dict:
    """Düzeltilmiş formdaki bütün kutuları okur.

    Her kutu için: deger (okunan sayı ya da None), guven (en emin olunamayan rakamın olasılığı),
    iz_var, yapisik (birbirine değen rakam var mı), yer (formdaki yeri), goruntu (gri kesit),
    rakamlar (28x28'ler) ve olasiliklar (her rakam için 10 olasılık).
    Kâğıt, kutuları bulunamayacak kadar kıvrıksa FormBulunamadi hatası verir."""
    siyah_beyaz = esikle(duz_form)
    yerler = kutu_yerleri(soru_sayisi, hane_sayisi)

    def kutuyu_hazirla(yer, tek_rakam=False):
        yer = kutuyu_oturt(duz_form, yer)
        maskeler, iz_var = rakamlara_ayir(kutuyu_kes(siyah_beyaz, yer), tek_rakam)
        rakamlar = [maskeyi_28x28_yap(maske, ortala=True)["sonuc"] for maske in maskeler]
        return {"yer": yer, "goruntu": kutuyu_kes(duz_form, yer), "rakamlar": rakamlar, "iz_var": iz_var,
                "bulundu": cizgiler_yerinde_mi(duz_form, yer)}

    kutular = {"numara": [kutuyu_hazirla(yer, tek_rakam=True) for yer in yerler["numara"]],
               "puan": [kutuyu_hazirla(yer) for yer in yerler["puan"]],
               "toplam": kutuyu_hazirla(yerler["toplam"])}

    hepsi = kutular["numara"] + kutular["puan"] + [kutular["toplam"]]
    if sum(not kutu["bulundu"] for kutu in hepsi) > EN_COK_KAYIP_KUTU:
        raise FormBulunamadi("Kâğıt çok kıvrık. Düzleştirip yeniden çek.")

    # CNN'leri her rakam için ayrı ayrı değil, kâğıttaki bütün rakamlar için bir kez çalıştırıyoruz (hızlı)
    rakamlar = [rakam for kutu in hepsi for rakam in kutu["rakamlar"]]
    olasiliklar, yapisik = np.zeros((0, 10)), np.zeros((0, 1))
    if rakamlar:
        girdi = np.stack(rakamlar)[..., np.newaxis]
        # Birkaç rakam için modeli doğrudan çağırmak model.predict()'ten hızlı, sonuç aynı
        olasiliklar = np.asarray(modeller["rakam"](girdi))
        yapisik = np.asarray(modeller["yapisik"](girdi))

    baslangic = 0
    for kutu in hepsi:
        bitis = baslangic + len(kutu["rakamlar"])
        kutu["olasiliklar"] = olasiliklar[baslangic:bitis]
        kutu["yapisik"] = bool((yapisik[baslangic:bitis] > YAPISIK_ESIGI).any())
        baslangic = bitis
        if kutu["rakamlar"]:
            okunan = kutu["olasiliklar"].argmax(axis=1)               # her rakamın en olası değeri
            kutu["deger"] = int("".join(str(rakam) for rakam in okunan))  # [1, 8] -> 18
            kutu["guven"] = float(kutu["olasiliklar"].max(axis=1).min())
        else:
            kutu["deger"], kutu["guven"] = None, None
    return kutular


def kagidi_oku(gri: np.ndarray, en_yuksek: list, hane_sayisi: int, modeller: dict) -> dict:
    """Bir kâğıdın gri fotoğrafını okur ve kontrol eder.

    en_yuksek: sınavdaki her sorunun en yüksek puanı. Sonuçtaki "durum" kontrol.py'deki dört
    durumdan biridir; "Tamam" değilse "nedenler" öğretmene neye bakacağını söyler."""
    try:
        duz_form, soru_sayisi = formu_duzelt(gri)
        if soru_sayisi != len(en_yuksek):
            return {"durum": BASKA_FORM, "form": duz_form,
                    "nedenler": [f"Bu form {soru_sayisi} soruluk, seçilen sınav {len(en_yuksek)} soruluk"]}
        kutular = kutulari_oku(duz_form, soru_sayisi, hane_sayisi, modeller)
    except FormBulunamadi as hata:
        return {"durum": YENIDEN_CEK, "nedenler": [str(hata)]}

    puanlar = [kutu["deger"] for kutu in kutular["puan"]]
    sonuc = puanlari_kontrol_et(puanlar, kutular["toplam"]["deger"], en_yuksek)

    adlar = [f"Soru {i}" for i in range(1, soru_sayisi + 1)] + ["Toplam"]
    puan_satiri = kutular["puan"] + [kutular["toplam"]]

    # Toplam tutuyor, ama iki okuma hatası birbirini götürmüş olabilir mi?
    if sonuc["durum"] == TAMAM:
        ikili = supheli_ikili([kutu["olasiliklar"] for kutu in puan_satiri])
        if ikili:
            sonuc["nedenler"].append(
                f"Toplam tutuyor, ama {adlar[ikili[0]]} ile {adlar[ikili[1]]} yanlış okunmuş olabilir")
            sonuc["supheli_kutular"] += ikili

    # Görüntüde kalan işaretler: okunamayan izler, birbirine değen rakamlar ve numaradaki boş haneler
    for sira, (ad, kutu) in enumerate(zip(adlar, puan_satiri)):
        if kutu["iz_var"]:
            sonuc["nedenler"].append(f"{ad} kutusunda okunamayan bir iz var")
        if kutu["yapisik"]:
            sonuc["nedenler"].append(f"{ad} kutusunda rakamlar birbirine değiyor olabilir")
        if kutu["iz_var"] or kutu["yapisik"]:
            sonuc["supheli_kutular"].append(sira)

    haneler = [kutu["deger"] for kutu in kutular["numara"]]
    bos_haneler = [str(i) for i, hane in enumerate(haneler, start=1) if hane is None]
    if len(bos_haneler) == hane_sayisi:
        sonuc["nedenler"].append("Öğrenci numarası yazılmamış")
    elif bos_haneler:
        sonuc["nedenler"].append(f"Öğrenci numarasında okunamayan hane: {', '.join(bos_haneler)}")

    return {"durum": KONTROL_ET if sonuc["nedenler"] else TAMAM,
            "nedenler": sonuc["nedenler"],
            "supheli_kutular": sorted(set(sonuc["supheli_kutular"])),
            "ogrenci_no": None if bos_haneler else "".join(str(hane) for hane in haneler),
            "puanlar": puanlar,
            "yazilan_toplam": kutular["toplam"]["deger"],
            "hesaplanan_toplam": sonuc["hesaplanan_toplam"],
            "kutular": kutular,
            "form": duz_form}
