# dosyalar.py testleri: sınav tanımı, sınıf listesi, Excel

import io

import openpyxl
import pytest

import dosyalar
from dosyalar import DosyaHatasi, sinav_kaydet, sinav_sil, sinavlari_oku, sinif_listesi_oku

# --- Sınav tanımı ---

def test_kaydedilen_sinav_geri_okunur(tmp_path):
    sinav = sinav_kaydet("Görüntü İşleme / Final", [20, 30, 50], 9, tmp_path)
    assert sinavlari_oku(tmp_path) == [sinav]
    assert (sinav["ad"], sinav["en_yuksek"], sinav["hane_sayisi"]) == ("Görüntü İşleme / Final", [20, 30, 50], 9)


def test_en_yeni_sinav_basta(tmp_path):
    for ad in ("Vize", "Final", "Bütünleme"):
        sinav_kaydet(ad, [50, 50], 9, tmp_path)
    assert [sinav["ad"] for sinav in sinavlari_oku(tmp_path)] == ["Bütünleme", "Final", "Vize"]


@pytest.mark.parametrize("ad", ["", "   ", "vize", " Vize "])
def test_adsiz_ya_da_ayni_adli_sinav_kaydedilmez(tmp_path, ad):
    sinav_kaydet("Vize", [50, 50], 9, tmp_path)
    with pytest.raises(DosyaHatasi):
        sinav_kaydet(ad, [20, 20], 9, tmp_path)
    assert len(sinavlari_oku(tmp_path)) == 1


def test_sinav_silinir(tmp_path):
    vize = sinav_kaydet("Vize", [50, 50], 9, tmp_path)
    final = sinav_kaydet("Final", [50, 50], 9, tmp_path)
    sinav_sil(vize, tmp_path)
    assert sinavlari_oku(tmp_path) == [final]


def test_bozuk_dosya_oteki_sinavlari_etkilemez(tmp_path):
    sinav = sinav_kaydet("Vize", [50, 50], 9, tmp_path)
    (tmp_path / "bozuk.json").write_text("{yarım", encoding="utf-8")
    (tmp_path / "eksik.json").write_text('{"ad": "x"}', encoding="utf-8")
    (tmp_path / "liste.json").write_text("[1]", encoding="utf-8")
    assert sinavlari_oku(tmp_path) == [sinav]


def test_klasor_yoksa_sinav_yoktur(tmp_path):
    assert sinavlari_oku(tmp_path / "yok") == []


# --- Sınıf listesi ---

BEKLENEN = [{"no": "210706014", "ad": "Ayşe Örnek"}, {"no": "210706017", "ad": "İğdır Şöğüt"}]


def excel(*satirlar):
    kitap = openpyxl.Workbook()
    for satir in satirlar:
        kitap.active.append(satir)
    dosya = io.BytesIO()
    kitap.save(dosya)
    return dosya.getvalue()


@pytest.mark.parametrize("satirlar", [
    [("Öğrenci No", "Ad Soyad"), ("210706014", "Ayşe Örnek"), ("210706017", "İğdır Şöğüt")],
    [("2026 Güz Dönemi", None), ("No", "Ad"), (210706014, "Ayşe Örnek"), (210706017.0, " İğdır  Şöğüt ")],
    [(210706014, "Ayşe Örnek", "2. sınıf"), (None, None), ("210706017 ", "İğdır Şöğüt", None)],
], ids=["başlıklı", "sayı olarak, iki başlık satırı", "başlıksız, boş satırlı"])
def test_excel_listesi(satirlar):
    assert sinif_listesi_oku("liste.xlsx", excel(*satirlar), 9) == (BEKLENEN, [])


@pytest.mark.parametrize("ayirici", [";", ",", "\t"])
@pytest.mark.parametrize("kodlama", ["utf-8", "utf-8-sig", "cp1254"])
def test_csv_listesi(ayirici, kodlama):
    metin = "\r\n".join(ayirici.join(satir) for satir in
                        [("Öğrenci No", "Ad Soyad"), ("210706014", "Ayşe Örnek"), ("210706017", "İğdır Şöğüt")])
    assert sinif_listesi_oku("liste.CSV", metin.encode(kodlama), 9) == (BEKLENEN, [])


def test_numarada_bastaki_sifir_korunur():
    assert sinif_listesi_oku("a.csv", "012345678;Ayşe Örnek".encode(), 9)[0][0]["no"] == "012345678"


def test_hane_sayisi_tutmayan_numara_bildirilir_ama_listede_kalir():
    liste, uyarilar = sinif_listesi_oku("a.csv", "210706014;Ayşe\n21070601;Mehmet\n210706017;Zeynep".encode(), 9)
    assert [ogrenci["no"] for ogrenci in liste] == ["210706014", "21070601", "210706017"]
    assert uyarilar == ["9 haneli olmayan numara: 21070601 Mehmet. Kâğıdı kendiliğinden eşleşmez, elle seçmen gerekir."]


def test_ayni_numara_iki_kez_yazilmissa_ilki_alinir():
    liste, uyarilar = sinif_listesi_oku("a.csv", "210706014;Ayşe\n210706014;Mehmet".encode(), 9)
    assert liste == [{"no": "210706014", "ad": "Ayşe"}]
    assert uyarilar == ["210706014 listede birden fazla kez var, ilki alındı: Ayşe"]


def test_ortadaki_numarasiz_satir_bildirilir():
    liste, uyarilar = sinif_listesi_oku("a.csv", "No;Ad\n210706014;Ayşe\n;Mehmet\n210706017;Zeynep".encode(), 9)
    assert len(liste) == 2
    assert uyarilar == ["Numarası okunamayan satır atlandı: Mehmet"]


@pytest.mark.parametrize("dosya_adi, veri, mesajda", [
    ("a.xlsx", b"excel degil", "açılamadı"),
    ("a.csv", b"", "öğrenci bulunamadı"),
    ("a.csv", "Ad;No\nAyşe;210706014".encode(), "öğrenci bulunamadı"),
    ("a.csv", "1;210706014;Ayşe\n2;210706017;Mehmet".encode(), "hiçbiri 9 haneli değil"),
    ("a.pdf", b"%PDF", "xlsx"),
])
def test_okunamayan_liste_ne_yapilacagini_soyler(dosya_adi, veri, mesajda):
    with pytest.raises(DosyaHatasi, match=mesajda):
        sinif_listesi_oku(dosya_adi, veri, 9)


# --- Excel çıktısı ---

def satir(**degisen):
    return {"dosya": "IMG_07.jpg", "ogrenci_no": "210706014", "oneri": None, "ad": "Ayşe Örnek", "puanlar": [12, 18, 7],
            "yazilan_toplam": 37, "hesaplanan_toplam": 37, "durum": "Tamam", "nedenler": [], "not": "", **degisen}


def tablo(satirlar, soru_sayisi=3):
    sayfa = openpyxl.load_workbook(io.BytesIO(dosyalar.excel_yap(satirlar, soru_sayisi))).active
    return [[hucre.value for hucre in sira] for sira in sayfa.iter_rows()]


def test_excel_sutunlari():
    assert tablo([satir()]) == [
        ["Öğrenci no", "Ad soyad", "S1", "S2", "S3", "Hesaplanan toplam", "Kâğıttaki toplam", "Durum", "Fotoğraf"],
        ["210706014", "Ayşe Örnek", 12, 18, 7, 37, 37, "Tamam", "IMG_07.jpg"]]


def test_kontrol_edilmemis_satirda_hesaplanan_toplam_bos_kalir():
    for durum in ("Kontrol et", "Yeniden çek", "Başka form"):
        [_, s] = tablo([satir(durum=durum, nedenler=["Bir neden", "Başka neden"])])
        assert s[5] is None
        assert s[7] == "Kontrol bekliyor: Bir neden; Başka neden"


def test_toplama_hatasinda_eski_ve_yeni_toplam_yazilir():
    [_, s] = tablo([satir(durum="Toplama hatası", yazilan_toplam=32)])
    assert s[5:8] == [37, 32, "Toplama hatası: 32 → 37"]


def test_dogrulanmamis_numara_durumda_belirtilir():
    assert tablo([satir(**{"not": "numara doğrulanmadı", "ad": ""})])[1][7] == "Tamam (numara doğrulanmadı)"


def test_kagidi_olmayan_ogrencinin_puanlari_bostur():
    s = tablo([satir(durum="Kâğıt yok", puanlar=[], yazilan_toplam=None, hesaplanan_toplam=None, dosya="")])[1]
    assert s == ["210706014", "Ayşe Örnek", None, None, None, None, None, "Kâğıt yok", None]


def test_sifir_puan_bos_gorunmez():
    assert tablo([satir(puanlar=[0, 0, 0], yazilan_toplam=0, hesaplanan_toplam=0)])[1][2:7] == [0] * 5


def test_metinler_formul_ya_da_sayi_olmaz():
    # Baştaki sıfır kaybolmamalı; "=" ile başlayan ad, Excel'de çalışan bir formüle dönüşmemeli
    veri = dosyalar.excel_yap([satir(ogrenci_no="012345678", ad="=1+1", dosya="=a.jpg")], 3)
    hucreler = openpyxl.load_workbook(io.BytesIO(veri)).active[2]
    assert [(hucreler[i].value, hucreler[i].data_type) for i in (0, 1, 8)] == [
        ("012345678", "s"), ("=1+1", "s"), ("=a.jpg", "s")]
