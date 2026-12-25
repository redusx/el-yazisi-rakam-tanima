# kontrol.py testleri: hangi kâğıt "Tamam", hangisi "Kontrol et"?

import numpy as np
import pytest

from kontrol import KONTROL_ET, TAMAM, puanlari_kontrol_et, supheli_ikili

EN_YUKSEK = [20, 20, 20, 20, 20]


# --- Toplam kontrolü ---

def test_toplam_tutuyorsa_tamam():
    sonuc = puanlari_kontrol_et([12, 18, 7, 20, 11], 68, EN_YUKSEK)
    assert sonuc == {"durum": TAMAM, "nedenler": [], "hesaplanan_toplam": 68, "supheli_kutular": []}


def test_supheli_kutularin_sirasi_bildirilir():
    # Ekranda bu kutular daire içine alınır. Sıra: sorular, en sonda toplam (5)
    sonuc = puanlari_kontrol_et([12, None, 27, 20, 11], None, EN_YUKSEK)
    assert sonuc["supheli_kutular"] == [1, 2, 5]
    assert puanlari_kontrol_et([12, 18, 7, 20, 11], 63, EN_YUKSEK)["supheli_kutular"] == [5]


def test_sifir_puan_bos_kutu_sayilmaz():
    assert puanlari_kontrol_et([0, 0, 0, 0, 0], 0, EN_YUKSEK)["durum"] == TAMAM


def test_toplam_tutmuyorsa_iki_sayi_da_gosterilir():
    sonuc = puanlari_kontrol_et([12, 18, 7, 20, 11], 63, EN_YUKSEK)
    assert sonuc["durum"] == KONTROL_ET
    assert sonuc["hesaplanan_toplam"] == 68
    assert len(sonuc["nedenler"]) == 1
    assert "68" in sonuc["nedenler"][0] and "63" in sonuc["nedenler"][0]


def test_bos_puan_kutusunda_toplam_hesaplanmaz():
    sonuc = puanlari_kontrol_et([12, None, 7, 20, 11], 50, EN_YUKSEK)
    assert sonuc["durum"] == KONTROL_ET
    assert sonuc["hesaplanan_toplam"] is None
    assert sonuc["nedenler"] == ["Soru 2 kutusunda rakam yok"]


def test_bos_toplam_kutusu():
    sonuc = puanlari_kontrol_et([12, 18, 7, 20, 11], None, EN_YUKSEK)
    assert sonuc["durum"] == KONTROL_ET
    assert sonuc["hesaplanan_toplam"] == 68
    assert sonuc["nedenler"] == ["Toplam kutusunda rakam yok"]


def test_en_yuksek_puani_asan_puan_toplam_tutsa_bile_gecmez():
    sonuc = puanlari_kontrol_et([25, 18, 7, 20, 11], 81, EN_YUKSEK)
    assert sonuc["durum"] == KONTROL_ET
    assert "Soru 1" in sonuc["nedenler"][0] and "25" in sonuc["nedenler"][0]


def test_hic_doldurulmamis_form_sifir_almis_sayilmaz():
    sonuc = puanlari_kontrol_et([None] * 5, None, EN_YUKSEK)
    assert sonuc["durum"] == KONTROL_ET
    assert sonuc["hesaplanan_toplam"] is None
    assert len(sonuc["nedenler"]) == 6


def test_soru_sayisi_uyusmazsa_hata_verir():
    with pytest.raises(ValueError):
        puanlari_kontrol_et([12, 18], 30, EN_YUKSEK)


# --- Birbirini götüren iki okuma hatası ---

def rakam(okunan, ikinci=None, olasilik=0.0):
    """Modelin bir rakam için verdiği 10 olasılık: okunan rakam ve istenirse ikinci bir ihtimal"""
    p = np.full(10, 1e-9)
    p[okunan] = 1 - olasilik
    if ikinci is not None:
        p[ikinci] = olasilik
    return p


def kutu(*rakamlar):
    return np.stack(rakamlar)


def test_emin_okunan_kagitta_supheli_kutu_yok():
    # 12 + 7 = 19
    assert supheli_ikili([kutu(rakam(1), rakam(2)), kutu(rakam(7)), kutu(rakam(1), rakam(9))]) is None


def test_iki_puan_birbirini_goturuyorsa_bulunur():
    # 0 + 5 = 5 okundu; ama 5 + 0 = 5 de olabilir
    kutular = [kutu(rakam(0, ikinci=5, olasilik=0.3)), kutu(rakam(5, ikinci=0, olasilik=0.1)), kutu(rakam(5))]
    assert supheli_ikili(kutular) == (0, 1)


def test_puanla_birlikte_toplam_da_yanlis_okunmus_olabilir():
    # 15 + 3 = 18 okundu; ama 16 + 3 = 19 da olabilir
    kutular = [kutu(rakam(1), rakam(5, ikinci=6, olasilik=0.3)), kutu(rakam(3)),
               kutu(rakam(1), rakam(8, ikinci=9, olasilik=0.1))]
    assert supheli_ikili(kutular) == (0, 2)


def test_tek_supheli_rakam_yetmez():
    # 5'in 6 olma ihtimali yüksek, ama o zaman toplam tutmazdı: toplamın tutması 5'i doğruluyor
    kutular = [kutu(rakam(1), rakam(5, ikinci=6, olasilik=0.45)), kutu(rakam(3)), kutu(rakam(1), rakam(8))]
    assert supheli_ikili(kutular) is None


def test_farkli_basamaklar_birbirini_goturmez():
    # Puanın birler basamağı +1, toplamın onlar basamağı +1: fark 1'e karşı 10
    kutular = [kutu(rakam(5, ikinci=6, olasilik=0.4)), kutu(rakam(8)),
               kutu(rakam(1, ikinci=2, olasilik=0.4), rakam(3))]
    assert supheli_ikili(kutular) is None


def test_birden_cok_ikili_varsa_en_olasisi_verilir():
    kutular = [kutu(rakam(0, ikinci=5, olasilik=0.05)), kutu(rakam(5, ikinci=0, olasilik=0.3)),
               kutu(rakam(0, ikinci=5, olasilik=0.4)), kutu(rakam(5))]
    assert supheli_ikili(kutular) == (1, 2)
