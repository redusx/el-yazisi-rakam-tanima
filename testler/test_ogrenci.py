# kontrol.py testleri: kâğıt hangi öğrencinin, son durumu ne?

import numpy as np

from kontrol import (BASKA_FORM, ELLE_DUZELTILDI, KAGIT_YOK, KONTROL_ET, TAMAM, TOPLAMA_HATASI, YENIDEN_CEK,
                     eksik_ogrenciler, kagitlari_degerlendir, karari_kontrol_et, ogrenciyi_bul)

EN_YUKSEK = [20, 20, 20]
LISTE = [{"no": "210706014", "ad": "Ayşe Örnek"},
         {"no": "210706017", "ad": "Mehmet Deneme"},
         {"no": "210706052", "ad": "Zeynep Uydurma"}]
NUMARALAR = [ogrenci["no"] for ogrenci in LISTE]


def olasiliklar(okunan, **hane):
    """Modelin numara için verdiği olasılıklar. "." boş kutudur.

    hane: örneğin h9={9: 0.6, 4: 0.39} -> 9. hanede model 9'a %60, 4'e %39 vermiş"""
    satirlar = []
    for sira, rakam in enumerate(okunan, start=1):
        if rakam == ".":
            satirlar.append(np.zeros((0, 10)))
            continue
        p = np.full(10, 1e-6)
        p[int(rakam)] = 1.0
        for aday, olasilik in hane.get(f"h{sira}", {}).items():
            p[aday] = olasilik
        satirlar.append(p[np.newaxis])
    return satirlar


# --- Listedeki öğrenciyi bulma ---

def test_dogru_okunan_numara_ogrencisini_bulur():
    assert ogrenciyi_bul(olasiliklar("210706014"), NUMARALAR) == ("210706014", True)


def test_tek_hanesi_yanlis_okunan_numara_listedeki_dogru_ogrenciye_gider():
    # 4, "9" diye okunmuş ama model 4'e de %30 vermiş. Listede ...19 yok, ...14 var.
    p = olasiliklar("210706019", h9={9: 0.69, 4: 0.30})
    assert ogrenciyi_bul(p, NUMARALAR) == ("210706014", True)


def test_iki_ogrenci_birbirine_yakinsa_kesin_degildir():
    # Son hane 4 mü 7 mi belli değil: iki öğrenci de listede var
    p = olasiliklar("210706014", h9={4: 0.9, 7: 0.1})
    assert ogrenciyi_bul(p, NUMARALAR) == ("210706014", False)


def test_ikinciden_55_kat_olasi_ogrenci_kesindir():
    assert ogrenciyi_bul(olasiliklar("210706014", h9={4: 0.9, 7: 0.9 / 56}), NUMARALAR)[1]
    assert not ogrenciyi_bul(olasiliklar("210706014", h9={4: 0.9, 7: 0.9 / 54}), NUMARALAR)[1]


def test_listede_olmayan_numara_en_yakin_ogrenciye_yazilmaz():
    # ...82 listede yok. ...52 en yakını, ama model 8. hanede 5'e neredeyse hiç ihtimal vermiyor.
    assert ogrenciyi_bul(olasiliklar("210706082"), NUMARALAR) == ("210706052", False)


def test_her_haneye_en_az_yuzde_bir_verilmis_olmali():
    assert ogrenciyi_bul(olasiliklar("210706082", h8={8: 0.98, 5: 0.011}), NUMARALAR)[1]
    assert not ogrenciyi_bul(olasiliklar("210706082", h8={8: 0.98, 5: 0.009}), NUMARALAR)[1]


def test_bos_hane_oteki_hanelerden_tamamlanir():
    assert ogrenciyi_bul(olasiliklar("2107060.2"), NUMARALAR) == ("210706052", True)
    assert not ogrenciyi_bul(olasiliklar("21070601."), NUMARALAR)[1]  # ...14 mü ...17 mi?


def test_hic_yazilmamis_numara_kimseye_verilmez():
    assert ogrenciyi_bul(olasiliklar("........."), NUMARALAR) == (None, False)


def test_tek_ogrencilik_liste():
    assert ogrenciyi_bul(olasiliklar("210706014"), ["210706014"]) == ("210706014", True)
    assert not ogrenciyi_bul(olasiliklar("999999999"), ["210706014"])[1]


def test_hane_sayisi_farkli_numaralar_atlanir():
    assert ogrenciyi_bul(olasiliklar("210706014"), ["21070601", "210706014"]) == ("210706014", True)
    assert ogrenciyi_bul(olasiliklar("210706014"), ["21070601"]) == (None, False)


# --- Kâğıdın son durumu ---

def kagit(dosya, no="210706014", puanlar=(12, 18, 7), yazilan=None, nedenler=(), karar=None, **hane):
    yazilan = sum(puanlar) if yazilan is None else yazilan
    nedenler = list(nedenler)
    if sum(puanlar) != yazilan:
        nedenler.append("Toplam tutmuyor")
    return {"dosya": dosya, "karar": karar,
            "okuma": {"durum": KONTROL_ET if nedenler else TAMAM, "nedenler": nedenler,
                      "ogrenci_no": None if "." in no else no, "puanlar": list(puanlar),
                      "yazilan_toplam": yazilan, "hesaplanan_toplam": sum(puanlar),
                      "kutular": {"numara": [{"olasiliklar": p} for p in olasiliklar(no, **hane)]}}}


def okunamayan_kagit(dosya, durum=YENIDEN_CEK, karar=None):
    return {"dosya": dosya, "karar": karar, "okuma": {"durum": durum, "nedenler": ["Formun dört köşesi ..."]}}


def karar(no="210706014", puanlar=(12, 18, 7), yazilan=37):
    return {"ogrenci_no": no, "puanlar": list(puanlar), "yazilan_toplam": yazilan}


def degerlendir(*kagitlar, liste=LISTE):
    return kagitlari_degerlendir(list(kagitlar), 3, liste)


def test_sorunsuz_kagit_ogrencinin_adiyla_gecer():
    [satir] = degerlendir(kagit("a.jpg"))
    assert satir == {"dosya": "a.jpg", "ogrenci_no": "210706014", "oneri": None, "ad": "Ayşe Örnek", "puanlar": [12, 18, 7],
                     "yazilan_toplam": 37, "hesaplanan_toplam": 37, "durum": TAMAM, "nedenler": [], "not": ""}


def test_toplami_tutmayan_kagit_kontrol_bekler():
    [satir] = degerlendir(kagit("a.jpg", yazilan=32))
    assert satir["durum"] == KONTROL_ET and satir["nedenler"] == ["Toplam tutmuyor"]


def test_ogrencisi_kesinlesmeyen_kagit_kontrole_duser():
    [satir] = degerlendir(kagit("a.jpg", h9={4: 0.9, 7: 0.1}))
    assert satir["durum"] == KONTROL_ET
    # Tahmin yalnızca öneridir; öğretmen onaylamadan kimsenin adı yazılmaz
    assert (satir["ogrenci_no"], satir["ad"], satir["oneri"]) == (None, "", "210706014")
    assert satir["nedenler"] == ["Öğrenci kesinleşmedi: en yakını 210706014 Ayşe Örnek"]


def test_listede_kimseye_benzemeyen_numara():
    [satir] = degerlendir(kagit("a.jpg", no="........."))
    assert satir["durum"] == KONTROL_ET and satir["ogrenci_no"] is None and satir["oneri"] is None


def test_onerilen_ogrenci_onaylaninca_elle_duzeltilmis_sayilmaz():
    [satir] = degerlendir(kagit("a.jpg", h9={4: 0.9, 7: 0.1}, karar=karar()))
    assert (satir["durum"], satir["ogrenci_no"], satir["oneri"]) == (TAMAM, "210706014", None)


def test_liste_yoksa_numara_dogrulanmadi_diye_isaretlenir():
    [satir] = degerlendir(kagit("a.jpg"), liste=[])
    assert (satir["durum"], satir["ogrenci_no"], satir["ad"]) == (TAMAM, "210706014", "")
    assert satir["not"] == "numara doğrulanmadı"


def test_ayni_ogrenciye_denk_gelen_iki_kagit_kontrole_duser():
    a, b, c = degerlendir(kagit("a.jpg"), kagit("b.jpg"), kagit("c.jpg", no="210706052"))
    assert a["durum"] == b["durum"] == KONTROL_ET and c["durum"] == TAMAM
    assert a["nedenler"] == ["Aynı öğrenciye denk gelen başka kâğıt var: b.jpg. Aynı kâğıt iki kez çekildiyse birini çıkar."]
    assert "a.jpg" in b["nedenler"][0]


def test_ikisinden_biri_onaylaninca_oteki_kontrolde_kalir():
    a, b = degerlendir(kagit("a.jpg", karar=karar()), kagit("b.jpg"))
    assert a["durum"] == TAMAM and b["durum"] == KONTROL_ET


def test_liste_yokken_de_ayni_numara_yakalanir():
    a, b = degerlendir(kagit("a.jpg"), kagit("b.jpg"), liste=[])
    assert a["durum"] == b["durum"] == KONTROL_ET


def test_okunamayan_kagidin_satiri_bostur():
    [satir] = degerlendir(okunamayan_kagit("a.jpg"))
    assert (satir["durum"], satir["ogrenci_no"], satir["puanlar"]) == (YENIDEN_CEK, None, [None] * 3)
    assert degerlendir(okunamayan_kagit("a.jpg", BASKA_FORM))[0]["durum"] == BASKA_FORM


# --- Öğretmenin kararı ---

def test_ogretmen_ayni_degerleri_onaylarsa_tamam():
    [satir] = degerlendir(kagit("a.jpg", nedenler=["Soru 1 kutusunda okunamayan bir iz var"], karar=karar()))
    assert satir["durum"] == TAMAM and satir["nedenler"] == [] and satir["hesaplanan_toplam"] == 37


def test_onaylanan_toplama_hatasinda_iki_toplam_da_durur():
    [satir] = degerlendir(kagit("a.jpg", yazilan=32, karar=karar(yazilan=32)))
    assert satir["durum"] == TOPLAMA_HATASI
    assert (satir["yazilan_toplam"], satir["hesaplanan_toplam"]) == (32, 37)


def test_puani_duzeltilen_kagit():
    [satir] = degerlendir(kagit("a.jpg", puanlar=(12, 13, 7), yazilan=37, karar=karar()))
    assert satir["durum"] == ELLE_DUZELTILDI
    assert satir["puanlar"] == [12, 18, 7] and satir["hesaplanan_toplam"] == 37


def test_ogrencisi_degistirilen_kagit():
    [satir] = degerlendir(kagit("a.jpg", karar=karar(no="210706017")))
    assert (satir["durum"], satir["ad"]) == (ELLE_DUZELTILDI, "Mehmet Deneme")


def test_okunamayan_kagit_elle_girilebilir():
    [satir] = degerlendir(okunamayan_kagit("a.jpg", karar=karar()))
    assert (satir["durum"], satir["ad"], satir["hesaplanan_toplam"]) == (ELLE_DUZELTILDI, "Ayşe Örnek", 37)


def test_toplami_yazilmamis_kagit_onaylanabilir():
    [satir] = degerlendir(kagit("a.jpg", karar=karar(yazilan=None)))
    assert satir["durum"] == ELLE_DUZELTILDI and satir["yazilan_toplam"] is None


def test_ogretmenin_listede_olmayan_ogrencisi():
    [satir] = degerlendir(kagit("a.jpg", karar=karar(no="210706099")))
    assert (satir["durum"], satir["ad"], satir["not"]) == (ELLE_DUZELTILDI, "", "listede yok")


def test_eksik_ve_hatali_degerler_onaylanmaz():
    hatalar = karari_kontrol_et(karar(puanlar=(12, None, 27)), EN_YUKSEK, 9, {})
    assert hatalar == ["Soru 2 boş. Puan yoksa 0 yaz.", "Soru 3 en fazla 20 olabilir."]


def test_onayda_ogrenci_numarasi_gerekir():
    assert karari_kontrol_et(karar(no=""), EN_YUKSEK, 9, {}) == ["Öğrenciyi seç ya da numarasını yaz."]
    for no in ("21070601", "2107060140", "21070601x", "21070 014"):
        assert karari_kontrol_et(karar(no=no), EN_YUKSEK, 9, {}) == ["Öğrenci numarası 9 rakam olmalı."]


def test_ayni_ogrenci_iki_kez_onaylanamaz():
    [hata] = karari_kontrol_et(karar(), EN_YUKSEK, 9, {"210706014": "b.jpg"})
    assert "b.jpg" in hata
    assert karari_kontrol_et(karar(), EN_YUKSEK, 9, {"210706052": "b.jpg"}) == []


# --- Kâğıdı olmayan öğrenciler ---

def test_kagidi_olmayan_ogrenciler():
    satirlar = degerlendir(kagit("a.jpg"))
    eksikler = eksik_ogrenciler(satirlar, LISTE)
    assert [(e["ogrenci_no"], e["ad"], e["durum"]) for e in eksikler] == [
        ("210706017", "Mehmet Deneme", KAGIT_YOK), ("210706052", "Zeynep Uydurma", KAGIT_YOK)]


def test_kontrol_bekleyen_kagidin_ogrencisi_henuz_kagidi_yok_sayilmaz():
    # Öğrenci tahmini kesin değil: hem "kontrol bekliyor" hem "kâğıt yok" satırında görünmesin
    satirlar = degerlendir(kagit("a.jpg", h9={4: 0.9, 7: 0.1}))
    assert "210706014" not in [e["ogrenci_no"] for e in eksik_ogrenciler(satirlar, LISTE)]


def test_listeden_secilen_numaranin_hanesi_sayilmaz():
    # Listede numarası eksik yazılmış öğrenci de seçilebilmeli
    assert karari_kontrol_et(karar(no="21070601"), EN_YUKSEK, None, {}) == []
