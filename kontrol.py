# Kontrol kuralları
#
# Bu dosyada görüntü yok, yalnızca okunmuş sayılar var. Tek amacı: emin olunmayan hiçbir
# kâğıdın öğretmene gösterilmeden geçmemesi.

import numpy as np

# Programın kâğıt için verdiği durumlar
TAMAM = "Tamam"
KONTROL_ET = "Kontrol et"
YENIDEN_CEK = "Yeniden çek"
BASKA_FORM = "Başka form"
# Öğretmen baktıktan sonra eklenen durumlar
ELLE_DUZELTILDI = "Elle düzeltildi"
TOPLAMA_HATASI = "Toplama hatası"
KAGIT_YOK = "Kâğıt yok"

BITTI = (TAMAM, ELLE_DUZELTILDI, TOPLAMA_HATASI)  # notu listeye yazılabilecek kâğıtlar

# Toplamı tutturan başka bir okuma, yapılan okumanın en az 10.000'de 1'i kadar olasıysa öğretmene sorulur.
# (300.000 sanal kâğıtta: fark edilmeyen yanlışların yaklaşık %80'ini yakalıyor, %1-2 fazladan kontrol getiriyor)
EN_AZ_OLASILIK_ORANI = 1e-4

# Öğrencinin kesin sayılması için iki şart
EN_AZ_FARK = 55           # listedeki ikinci adaydan en az 55 kat daha olası
EN_AZ_HANE_OLASILIGI = 0.01  # model, numaranın her hanesine en az %1 ihtimal vermiş


def puanlari_kontrol_et(puanlar: list, yazilan_toplam, en_yuksek: list) -> dict:
    """Okunan puanları toplar ve kâğıtta yazan toplamla karşılaştırır.

    Boş kutu None olarak gelir. None ile 0 farklıdır: 0 öğretmenin verdiği puandır,
    None ise "bu kutuda ne yazdığını bilmiyoruz" demektir.

    supheli_kutular: ekranda işaretlenecek kutuların sırası (0 = Soru 1; en sondaki toplam kutusu)"""
    nedenler, supheli_kutular = [], []
    for sira, (puan, sinir) in enumerate(zip(puanlar, en_yuksek, strict=True), start=1):
        if puan is None:
            nedenler.append(f"Soru {sira} kutusunda rakam yok")
            supheli_kutular.append(sira - 1)
        elif puan > sinir:
            nedenler.append(f"Soru {sira}: {puan} okundu, en yüksek puan {sinir}")
            supheli_kutular.append(sira - 1)

    hesaplanan = None if None in puanlar else sum(puanlar)
    if yazilan_toplam is None:
        nedenler.append("Toplam kutusunda rakam yok")
        supheli_kutular.append(len(puanlar))
    elif hesaplanan is not None and hesaplanan != yazilan_toplam:
        nedenler.append(f"Toplam tutmuyor: puanların toplamı {hesaplanan}, kâğıtta yazan {yazilan_toplam}")
        supheli_kutular.append(len(puanlar))

    return {"durum": KONTROL_ET if nedenler else TAMAM,
            "nedenler": nedenler,
            "hesaplanan_toplam": hesaplanan,
            "supheli_kutular": supheli_kutular}


def supheli_ikili(kutular: list):
    """Toplam tuttuğu hâlde, birbirini götüren iki okuma hatası olabilir mi?

    Örnek: 15 + 3 = 18 okundu. Model 5 için "6 da olabilir", 8 için "9 da olabilir" diyorsa 16 + 3 = 19
    da toplamı tutturur. Hangisinin doğru olduğu toplamdan anlaşılmaz, öğretmen bakmalı.

    kutular: her kutu için, içindeki rakamların olasılıkları (rakam sayısı x 10). Son kutu toplamdır.
    En şüpheli iki kutunun sırasını döndürür, yoksa None."""
    # Tek bir rakam başka okunsaydı "puanlar - toplam" farkı ne kadar değişirdi, bu ne kadar olası?
    degisiklikler = []  # (kutu, farktaki değişim, olasılık oranı)
    for kutu, olasiliklar in enumerate(kutular):
        isaret = -1 if kutu == len(kutular) - 1 else 1       # toplam kutusu farkı ters yönde değiştirir
        for hane, p in enumerate(olasiliklar):
            basamak = 10 ** (len(olasiliklar) - 1 - hane)    # birler 1, onlar 10, yüzler 100
            okunan = int(p.argmax())
            for rakam in range(10):
                oran = float(p[rakam] / p[okunan])
                if rakam != okunan and oran >= EN_AZ_OLASILIK_ORANI:
                    degisiklikler.append((kutu, isaret * (rakam - okunan) * basamak, oran))

    # Farkı yine sıfır bırakan en olası ikili
    en_supheli, en_yuksek_oran = None, EN_AZ_OLASILIK_ORANI
    for i, (kutu_1, degisim_1, oran_1) in enumerate(degisiklikler):
        for kutu_2, degisim_2, oran_2 in degisiklikler[i + 1:]:
            if degisim_1 + degisim_2 == 0 and kutu_1 != kutu_2 and oran_1 * oran_2 >= en_yuksek_oran:
                en_supheli, en_yuksek_oran = (kutu_1, kutu_2), oran_1 * oran_2
    return en_supheli


# --- Öğrenci ---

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
