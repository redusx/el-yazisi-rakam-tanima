# uygulama.py testleri: öğretmenin ekranda yaptığı işler, gerçek modeller ve yapay kâğıtlarla
#
# Streamlit'in test aracı (AppTest) ekranı tarayıcı açmadan çalıştırır; düğmelere basıp kutulara yazabiliriz.

import os

import cv2
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import dosyalar
from kontrol import BASKA_FORM, ELLE_DUZELTILDI, KAGIT_YOK, KONTROL_ET, TAMAM, TOPLAMA_HATASI, YENIDEN_CEK
from testler.yapay_form import mnist_rakamlari, rastgele_kagit

UYGULAMA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uygulama.py")


@pytest.fixture(scope="module")
def rakamlar():
    return mnist_rakamlari("test")


@pytest.fixture(scope="module")
def kagitlar(rakamlar):
    """Kâğıtların fotoğraf dosyaları ve üzerlerinde yazan doğru değerler."""
    def uret(tohum, soru=5, **ayar):
        foto, gercek = rastgele_kagit(soru, np.random.default_rng(tohum), rakamlar, **ayar)
        return cv2.imencode(".jpg", foto)[1].tobytes(), gercek
    return {"sorunsuz": uret(1), "ikinci": uret(0), "yanlis_toplam": uret(1, toplam_farki=-5), "10 soruluk": uret(3, 10),
            "bos": (cv2.imencode(".jpg", np.full((900, 1200), 200, np.uint8))[1].tobytes(), None)}


class Ekran:
    """Öğretmenin gördüğü ekran. Yapılan her işten sonra hata çıkmadığını da kontrol eder."""

    def __init__(self):
        self.at = AppTest.from_file(UYGULAMA, default_timeout=90)
        self.satirlar = None  # Excel'e giden son satırlar
        self.calistir()

    def calistir(self):
        self.satirlar = None
        self.at.run()
        assert not self.at.exception, self.at.exception

    def bas(self, yazi):
        [dugme] = [d for d in self.at.button if yazi in d.label]
        dugme.click()
        self.calistir()

    def dugmeler(self):
        return [d.label for d in self.at.button]

    def yukle(self, *dosyalar_):
        [alan] = [a for a in self.at.file_uploader if a.label == "Fotoğraflar"]
        alan.set_value([(ad, veri, "image/jpeg") for ad, veri in dosyalar_])
        self.calistir()

    def liste_yukle(self, *ogrenciler):
        [alan] = [a for a in self.at.file_uploader if "Sınıf listesi" in a.label]
        alan.set_value(("liste.csv", "\n".join(f"{no};{ad}" for no, ad in ogrenciler).encode(), "text/csv"))
        self.calistir()

    def yazilar(self):
        turler = ("markdown", "caption", "info", "warning", "error", "success", "header", "subheader", "title")
        return "\n".join(str(oge.value) for tur in turler for oge in getattr(self.at, tur))

    def puan_kutulari(self):
        return [k for k in self.at.number_input if (k.key or "").startswith("puan_")]


@pytest.fixture
def ekran(tmp_path, monkeypatch):
    monkeypatch.setattr(dosyalar, "SINAV_KLASORU", str(tmp_path / "sinavlar"))
    excel_yap = dosyalar.excel_yap

    def yakala(satirlar, soru_sayisi):
        acik.satirlar = satirlar
        return excel_yap(satirlar, soru_sayisi)
    monkeypatch.setattr(dosyalar, "excel_yap", yakala)
    acik = Ekran()
    return acik


@pytest.fixture
def sinavli(ekran):
    """5 soruluk, soru başına 20 puanlık sınavı tanımlanmış ekran."""
    ekran.at.text_input(key="yeni_ad").set_value("Vize")
    ekran.bas("Sınavı kaydet")
    return ekran


# --- Sınavdan önce ---

def test_ilk_acilista_once_sinav_tanimlanir(ekran):
    assert "Sınavı kaydet" in ekran.dugmeler()
    assert "Önce sınavını tanımla" in ekran.yazilar()
    assert ekran.at.file_uploader.len == 0  # sınav yokken fotoğraf istenmez


def test_sinav_kaydedilir_ve_form_iner(ekran):
    ekran.at.text_input(key="yeni_ad").set_value("Görüntü İşleme Final")
    ekran.at.number_input(key="yeni_soru_sayisi").set_value(4)
    ekran.calistir()
    for i, puan in enumerate((10, 20, 30, 40)):
        ekran.at.number_input(key=f"yeni_en_yuksek_4_{i}").set_value(puan)
    ekran.bas("Sınavı kaydet")
    [sinav] = dosyalar.sinavlari_oku(dosyalar.SINAV_KLASORU)
    assert (sinav["ad"], sinav["en_yuksek"], sinav["hane_sayisi"]) == ("Görüntü İşleme Final", [10, 20, 30, 40], 9)
    assert len([d for d in ekran.at.get("download_button") if "Form" in d.label or "Word" in d.label]) == 2


def test_adsiz_sinav_kaydedilmez(ekran):
    ekran.bas("Sınavı kaydet")
    assert "Sınava bir ad yaz." in ekran.yazilar()
    assert dosyalar.sinavlari_oku(dosyalar.SINAV_KLASORU) == []


def test_sinav_silinir(sinavli):
    sinavli.bas("Evet, sil")
    assert dosyalar.sinavlari_oku(dosyalar.SINAV_KLASORU) == []
    assert "Önce sınavını tanımla" in sinavli.yazilar()


# --- Kâğıtları okuma ---

def test_sorunsuz_kagit_kendiliginden_gecer(sinavli, kagitlar):
    veri, gercek = kagitlar["sorunsuz"]
    sinavli.yukle(("IMG_01.jpg", veri))
    [satir] = sinavli.satirlar
    assert (satir["durum"], satir["puanlar"], satir["not"]) == (TAMAM, gercek["puanlar"], "numara doğrulanmadı")
    assert sinavli.puan_kutulari() == []  # öğretmene soru sorulmuyor


def test_toplama_hatasi_onaylanir(sinavli, kagitlar):
    veri, gercek = kagitlar["yanlis_toplam"]
    toplam = sum(gercek["puanlar"])
    sinavli.yukle(("IMG_01.jpg", veri))
    assert sinavli.satirlar[0]["durum"] == KONTROL_ET
    assert [k.value for k in sinavli.puan_kutulari()] == gercek["puanlar"] + [toplam - 5]
    # Program yanlış okumuş da olabilir: önce soru sorulur, düğme mavi olup acele ettirmez
    assert f"kâğıtta **{toplam - 5}** yazıyor. Sayılar kâğıttakiyle aynı mı?" in sinavli.yazilar()
    [dugme] = [d for d in sinavli.at.button if "olarak kaydet" in d.label]
    assert dugme.proto.type == "secondary"
    sinavli.bas(f"Sayılar aynı, toplama hatası var: {toplam} olarak kaydet")
    [satir] = sinavli.satirlar
    assert (satir["durum"], satir["hesaplanan_toplam"], satir["yazilan_toplam"]) == (TOPLAMA_HATASI, toplam, toplam - 5)


def test_yanlis_okunan_puan_duzeltilir(sinavli, kagitlar):
    veri, gercek = kagitlar["yanlis_toplam"]  # öğretmen Soru 1'e bakıp puanı 5 eksiltiyor: toplam tutuyor
    sinavli.yukle(("IMG_01.jpg", veri))
    buyuk = int(np.argmax(gercek["puanlar"]))
    sinavli.puan_kutulari()[buyuk].set_value(gercek["puanlar"][buyuk] - 5)
    sinavli.calistir()
    [dugme] = [d for d in sinavli.at.button if d.label == "Onayla"]
    assert dugme.proto.type == "primary"
    assert f"= **{gercek['yazilan_toplam']}**, kâğıttaki toplamla aynı" in sinavli.yazilar()
    sinavli.bas("Onayla")
    [satir] = sinavli.satirlar
    assert satir["durum"] == ELLE_DUZELTILDI
    assert satir["hesaplanan_toplam"] == satir["yazilan_toplam"] == sum(gercek["puanlar"]) - 5


def test_hatali_deger_kaydedilmez(sinavli, kagitlar):
    sinavli.yukle(("IMG_01.jpg", kagitlar["yanlis_toplam"][0]))
    sinavli.puan_kutulari()[1].set_value(21)
    sinavli.calistir()
    sinavli.bas("olarak kaydet")
    assert "Soru 2 en fazla 20 olabilir." in sinavli.yazilar()
    assert sinavli.satirlar[0]["durum"] == KONTROL_ET


def test_puani_degistirip_hemen_basinca_gorulmeyen_toplam_kaydedilmez(sinavli, kagitlar):
    # Düğmede "37 olarak kaydet" yazarken öğretmen bir puanı değiştirdi ve bastı. Yeni toplamı henüz görmedi.
    sinavli.yukle(("IMG_01.jpg", kagitlar["yanlis_toplam"][0]))
    sinavli.puan_kutulari()[0].set_value(0)
    sinavli.bas("olarak kaydet")
    assert sinavli.satirlar[0]["durum"] == KONTROL_ET
    sinavli.bas("olarak kaydet")  # yeni toplamı gördü, bir daha bastı
    assert sinavli.satirlar[0]["durum"] == TOPLAMA_HATASI and sinavli.satirlar[0]["puanlar"][0] == 0


def test_okunamayan_kagit_elle_girilir(sinavli, kagitlar):
    sinavli.yukle(("IMG_01.jpg", kagitlar["bos"][0]))
    assert sinavli.satirlar[0]["durum"] == YENIDEN_CEK
    assert "dört köşesi" in sinavli.yazilar()
    kutular = sinavli.puan_kutulari()
    assert [k.value for k in kutular] == [None] * 6
    for kutu, puan in zip(kutular, (12, 18, 7, 20, 11, 68)):
        kutu.set_value(puan)
    [numara] = [t for t in sinavli.at.text_input if t.label == "Öğrenci no"]
    numara.set_value("210706014")
    sinavli.calistir()
    sinavli.bas("Onayla")
    [satir] = sinavli.satirlar
    assert (satir["durum"], satir["ogrenci_no"], satir["hesaplanan_toplam"]) == (ELLE_DUZELTILDI, "210706014", 68)


def test_acilamayan_dosya_otekileri_durdurmaz(sinavli, kagitlar):
    sinavli.yukle(("IMG_01.heic", b"heic"), ("IMG_02.jpg", kagitlar["sorunsuz"][0]))
    assert [s["durum"] for s in sinavli.satirlar] == [YENIDEN_CEK, TAMAM]
    assert "JPEG" in sinavli.yazilar()


def test_ayni_fotograf_bir_kez_eklenir_ayni_adlilar_ayrilir(sinavli, kagitlar):
    a, b = kagitlar["sorunsuz"][0], kagitlar["ikinci"][0]
    sinavli.yukle(("image.jpg", a), ("image.jpg", b))
    sinavli.yukle(("image.jpg", a))
    assert [s["dosya"] for s in sinavli.satirlar] == ["image.jpg", "image (2).jpg"]
    assert "zaten" in sinavli.yazilar()


def test_fotograf_cikarilir(sinavli, kagitlar):
    sinavli.yukle(("a.jpg", kagitlar["bos"][0]), ("b.jpg", kagitlar["sorunsuz"][0]))
    sinavli.bas("Fotoğrafı çıkar")
    assert [s["dosya"] for s in sinavli.satirlar] == ["b.jpg"]
    sinavli.yukle(("a.jpg", kagitlar["bos"][0]))  # yanlışlıkla çıkarıldıysa yeniden eklenebilir
    assert len(sinavli.satirlar) == 2


def test_sonra_bak_siradaki_kagidi_getirir(sinavli, kagitlar):
    assert "Sonra bak" not in sinavli.dugmeler()
    sinavli.yukle(("a.jpg", kagitlar["bos"][0]), ("b.jpg", kagitlar["yanlis_toplam"][0]))
    assert [k.value for k in sinavli.puan_kutulari()] == [None] * 6
    sinavli.bas("Sonra bak")
    assert None not in [k.value for k in sinavli.puan_kutulari()]
    sinavli.bas("Sonra bak")
    assert [k.value for k in sinavli.puan_kutulari()] == [None] * 6


def test_gecmis_kagit_yeniden_duzeltilebilir(sinavli, kagitlar):
    veri, gercek = kagitlar["sorunsuz"]
    sinavli.yukle(("a.jpg", veri))
    sinavli.bas("Düzelt")
    kutular = sinavli.puan_kutulari()
    kucuk = int(np.argmin(gercek["puanlar"]))
    kutular[kucuk].set_value(gercek["puanlar"][kucuk] + 1)
    kutular[-1].set_value(gercek["yazilan_toplam"] + 1)
    sinavli.calistir()
    sinavli.bas("Onayla")
    assert sinavli.satirlar[0]["hesaplanan_toplam"] == sum(gercek["puanlar"]) + 1
    assert sinavli.puan_kutulari() == []


def test_baska_sinavin_kagitlari_soylenir(sinavli, kagitlar):
    sinavli.yukle(("a.jpg", kagitlar["10 soruluk"][0]))
    assert sinavli.satirlar[0]["durum"] == BASKA_FORM
    assert "Doğru sınavı seçtiğinden emin ol" in sinavli.yazilar()
    assert sinavli.puan_kutulari() == []  # başka sınavın puanı bu listeye elle de girilmez


# --- Sınıf listesi ---

def komsu(no):
    """Aynı sınıftan, numarası son hanede farklı biri."""
    return no[:-1] + str((int(no[-1]) + 5) % 10)


def test_ogrenci_listeden_bulunur(sinavli, kagitlar):
    veri, gercek = kagitlar["sorunsuz"]
    no = gercek["ogrenci_no"]
    sinavli.yukle(("a.jpg", veri))
    sinavli.liste_yukle((komsu(no), "Mehmet Deneme"), (no, "Ayşe Örnek"))
    assert [(s["ad"], s["durum"]) for s in sinavli.satirlar] == [("Ayşe Örnek", TAMAM), ("Mehmet Deneme", KAGIT_YOK)]


def test_satirlar_liste_sirasiyla_dizilir(sinavli, kagitlar):
    (a, gercek_a), (b, gercek_b) = kagitlar["sorunsuz"], kagitlar["ikinci"]
    sinavli.yukle(("a.jpg", a), ("b.jpg", b))
    sinavli.liste_yukle(("111111111", "Gelmeyen"), (gercek_b["ogrenci_no"], "İkinci"), (gercek_a["ogrenci_no"], "Birinci"))
    assert [s["ad"] for s in sinavli.satirlar] == ["İkinci", "Birinci", "Gelmeyen"]


def test_listede_olmayan_ogrenci_listeden_secilir(sinavli, kagitlar):
    veri, gercek = kagitlar["sorunsuz"]
    sinavli.liste_yukle(("111111111", "Ayşe Örnek"), ("111111112", "Mehmet Deneme"))
    sinavli.yukle(("a.jpg", veri))
    assert sinavli.satirlar[0]["durum"] == KONTROL_ET
    [secim] = [s for s in sinavli.at.selectbox if s.label == "Öğrenci"]
    assert secim.value is None  # kesinleşmeyen öğrenci seçili gelmez
    sinavli.bas("Onayla")
    assert "Öğrenciyi seç" in sinavli.yazilar()
    [secim] = [s for s in sinavli.at.selectbox if s.label == "Öğrenci"]
    secim.set_value("111111112")
    sinavli.calistir()
    sinavli.bas("Onayla")
    assert [(s["ad"], s["durum"]) for s in sinavli.satirlar] == [("Mehmet Deneme", ELLE_DUZELTILDI), ("Ayşe Örnek", KAGIT_YOK)]


def test_listede_olmayan_ogrenci_numarasi_yazilarak_onaylanir(sinavli, kagitlar):
    veri, gercek = kagitlar["sorunsuz"]
    sinavli.liste_yukle(("111111111", "Ayşe Örnek"))
    sinavli.yukle(("a.jpg", veri))
    [secim] = [s for s in sinavli.at.selectbox if s.label == "Öğrenci"]
    secim.set_value("listede yok")
    sinavli.calistir()
    [numara] = [t for t in sinavli.at.text_input if t.label == "Öğrenci no"]
    assert numara.value == gercek["ogrenci_no"]  # okunan numara hazır gelir
    sinavli.bas("Onayla")
    satir = sinavli.satirlar[0]
    assert (satir["ogrenci_no"], satir["not"], satir["ad"]) == (gercek["ogrenci_no"], "listede yok", "")


def test_bozuk_liste_ekrani_durdurmaz(sinavli, kagitlar):
    sinavli.yukle(("a.jpg", kagitlar["sorunsuz"][0]))
    sinavli.liste_yukle(("Ayşe", "210706014"))
    assert "öğrenci bulunamadı" in sinavli.yazilar()
    assert sinavli.satirlar[0]["durum"] == TAMAM
