# Kâğıtları sınıf listesiyle eşleştirir ve öğretmenin kararlarını işler. Ekran ve Excel bu dosyayı kullanır.

import numpy as np

from kontrol import KONTROL_ET, TAMAM

# Öğretmen baktıktan sonra eklenen durumlar
ELLE_DUZELTILDI = "Elle düzeltildi"
TOPLAMA_HATASI = "Toplama hatası"
KAGIT_YOK = "Kâğıt yok"

BITTI = (TAMAM, ELLE_DUZELTILDI, TOPLAMA_HATASI)  # notu listeye yazılabilecek kâğıtlar

# Öğrencinin kesin sayılması için iki şart
EN_AZ_FARK = 55              # listedeki ikinci adaydan en az 55 kat daha olası
EN_AZ_HANE_OLASILIGI = 0.01  # model, numaranın her hanesine en az %1 ihtimal vermiş


def ogrenciyi_bul(olasiliklar: list, numaralar: list) -> tuple:
    """Kâğıttaki numaranın sınıf listesinde kime ait olduğunu bulur.

    Okunan numarayı listede düz aramıyoruz: aynı sınıfın numaraları çoğu zaman yalnızca son hanelerde
    farklıdır, tek yanlış rakam notu başkasına yazardı. Bunun yerine listedeki her öğrenci için
    "bu kâğıtta bu numara yazıyor olabilir mi?" diye bakıyoruz: modelin o numaranın hanelerine verdiği
    olasılıkları çarpıyoruz. En yüksek çarpım, en olası öğrencidir.

    olasiliklar: her hane için modelin 10 olasılığı (1 x 10); boş kutuda (0 x 10)
    En olası numarayı ve kesin olup olmadığını döndürür. Hiçbir hane okunamadıysa numara None'dır."""
    # Boş hanede hiçbir bilgimiz yok: her rakam eşit olası
    haneler = np.array([p[0] if len(p) else np.full(10, 0.1) for p in olasiliklar])
    adaylar = [no for no in numaralar if len(no) == len(haneler)]
    if not adaylar or not any(len(p) for p in olasiliklar):
        return None, False

    # hane_olasiliklari[i, j]: i. öğrencinin numarasındaki j. rakama modelin verdiği olasılık
    rakamlar = np.array([[int(rakam) for rakam in no] for no in adaylar])
    hane_olasiliklari = haneler[np.arange(len(haneler)), rakamlar]
    carpimlar = hane_olasiliklari.prod(axis=1)

    en_olasi = int(carpimlar.argmax())
    ikinci = np.delete(carpimlar, en_olasi).max(initial=0)
    kesin = (carpimlar[en_olasi] >= EN_AZ_FARK * ikinci
             and hane_olasiliklari[en_olasi].min() >= EN_AZ_HANE_OLASILIGI)
    return adaylar[en_olasi], bool(kesin)


# --- Bütün kâğıtlar ---

def kagitlari_degerlendir(kagitlar: list, soru_sayisi: int, liste: list) -> list:
    """Her kâğıdın son durumunu bulur: Excel'deki bir satır, bir kâğıttır.

    kagitlar: {"dosya", "okuma": kagidi_oku() sonucu, "karar": öğretmenin onayladığı değerler ya da None}
    liste: sınıf listesi, [{"no", "ad"}, ...]; yüklenmediyse boş"""
    adlar = {ogrenci["no"]: ogrenci["ad"] for ogrenci in liste}
    satirlar = []
    for kagit in kagitlar:
        satir = {"dosya": kagit["dosya"], "oneri": None, "not": "",
                 **okunan_degerler(kagit["okuma"], soru_sayisi, adlar)}
        if kagit["karar"]:
            satir.update(karar_sonucu(satir, kagit["karar"]))
        satir["ad"] = adlar.get(satir["ogrenci_no"], "")
        if satir["ogrenci_no"] and not satir["ad"]:
            satir["not"] = "listede yok" if liste else "numara doğrulanmadı"
        satirlar.append(satir)

    # Aynı öğrenciye iki kâğıt: hangisinin onun olduğunu yalnızca öğretmen bilebilir
    for satir, kagit in zip(satirlar, kagitlar):
        ayni = [(diger, k["karar"]) for diger, k in zip(satirlar, kagitlar)
                if diger is not satir and satir["ogrenci_no"] and diger["ogrenci_no"] == satir["ogrenci_no"]]
        if ayni and (not kagit["karar"] or any(karar for _, karar in ayni)):
            satir["durum"] = KONTROL_ET
            satir["nedenler"].append("Aynı öğrenciye denk gelen başka kâğıt var: "
                                     + ", ".join(diger["dosya"] for diger, _ in ayni)
                                     + ". Aynı kâğıt iki kez çekildiyse birini çıkar.")
    return satirlar


def okunan_degerler(okuma: dict, soru_sayisi: int, adlar: dict) -> dict:
    """Programın okuduğu değerler. Kâğıt okunamadıysa hepsi boş."""
    degerler = {"ogrenci_no": okuma.get("ogrenci_no"),
                "puanlar": okuma.get("puanlar", [None] * soru_sayisi),
                "yazilan_toplam": okuma.get("yazilan_toplam"),
                "hesaplanan_toplam": okuma.get("hesaplanan_toplam"),
                "durum": okuma["durum"], "nedenler": list(okuma["nedenler"])}

    if adlar and "kutular" in okuma:  # sınıf listesi var: numarayı listedeki öğrenciyle eşleştir
        no, kesin = ogrenciyi_bul([kutu["olasiliklar"] for kutu in okuma["kutular"]["numara"]], list(adlar))
        degerler["ogrenci_no"] = no if kesin else None
        if not kesin:
            degerler["durum"], degerler["oneri"] = KONTROL_ET, no
            degerler["nedenler"].append(f"Öğrenci kesinleşmedi: en yakını {no} {adlar[no]}" if no
                                        else "Öğrenci numarası listedekilerle eşleşmedi")
    return degerler


def karar_sonucu(okunan: dict, karar: dict) -> dict:
    """Öğretmenin onayladığı değerler. Listeye her zaman puanların kendi toplamı yazılır."""
    toplam = sum(karar["puanlar"])
    degisti = (karar["puanlar"] != okunan["puanlar"] or karar["yazilan_toplam"] != okunan["yazilan_toplam"]
               or karar["ogrenci_no"] != (okunan["ogrenci_no"] or okunan["oneri"]))
    if karar["yazilan_toplam"] not in (None, toplam):
        durum = TOPLAMA_HATASI
    else:
        durum = ELLE_DUZELTILDI if degisti else TAMAM
    return {**karar, "hesaplanan_toplam": toplam, "durum": durum, "nedenler": [], "oneri": None}


def karari_kontrol_et(karar: dict, en_yuksek: list, hane_sayisi: int, onaylananlar: dict) -> list:
    """Öğretmenin girdiği değerler kaydedilebilir mi? Eksikleri ve hataları döndürür.

    hane_sayisi: elle yazılan numaranın kaç rakam olması gerektiği; numara listeden seçildiyse None
    onaylananlar: daha önce onaylanmış öğrenciler, {numara: kâğıdın dosya adı}"""
    hatalar = []
    for sira, (puan, sinir) in enumerate(zip(karar["puanlar"], en_yuksek, strict=True), start=1):
        if puan is None:
            hatalar.append(f"Soru {sira} boş. Puan yoksa 0 yaz.")
        elif puan > sinir:
            hatalar.append(f"Soru {sira} en fazla {sinir} olabilir.")

    no = karar["ogrenci_no"]
    if not no:
        hatalar.append("Öğrenciyi seç ya da numarasını yaz.")
    elif hane_sayisi and (len(no) != hane_sayisi or not (no.isascii() and no.isdigit())):
        hatalar.append(f"Öğrenci numarası {hane_sayisi} rakam olmalı.")
    elif no in onaylananlar:
        hatalar.append(f"Bu öğrenci {onaylananlar[no]} kâğıdında onaylandı. Başka öğrenci seç ya da kâğıdı çıkar.")
    return hatalar


def eksik_ogrenciler(satirlar: list, liste: list) -> list:
    """Listede olup kâğıdı bulunmayan öğrencilerin satırları."""
    bulunan = {satir["ogrenci_no"] or satir["oneri"] for satir in satirlar}
    return [{"dosya": "", "ogrenci_no": ogrenci["no"], "oneri": None, "ad": ogrenci["ad"], "puanlar": [],
             "yazilan_toplam": None, "hesaplanan_toplam": None, "durum": KAGIT_YOK, "nedenler": [], "not": ""}
            for ogrenci in liste if ogrenci["no"] not in bulunan]


def durum_yazisi(satir: dict) -> str:
    """Excel'de ve ekranda görünen durum: "Toplama hatası: 63 → 68" gibi."""
    if satir["durum"] == TOPLAMA_HATASI:
        yazi = f"{TOPLAMA_HATASI}: {satir['yazilan_toplam']} → {satir['hesaplanan_toplam']}"
    elif satir["durum"] in BITTI or satir["durum"] == KAGIT_YOK:
        yazi = satir["durum"]
    else:
        return "Kontrol bekliyor: " + "; ".join(satir["nedenler"])
    return f"{yazi} ({satir['not']})" if satir["not"] else yazi
