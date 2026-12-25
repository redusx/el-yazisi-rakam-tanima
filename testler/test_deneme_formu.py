# deneme_formu_uret.py testleri: yazdırılacak deneme formları ve doğru değerleri

import csv

import pytest

import deneme_formu_uret
import form


@pytest.fixture(scope="module")
def satirlar(tmp_path_factory):
    klasor = tmp_path_factory.mktemp("formlar")
    deneme_formu_uret.uret(klasor)
    assert b"/Count 5" in (klasor / "deneme_formlari.pdf").read_bytes()  # 5 sayfa
    with open(klasor / "dogru_degerler.csv", encoding="utf-8") as dosya:
        return list(csv.DictReader(dosya))


def test_degerler_forma_yazilabilir(satirlar):
    assert [s["form"] for s in satirlar] == ["form_1", "form_2", "form_3", "form_4", "form_5"]
    for s in satirlar:
        puanlar, en_yuksek = s["puanlar"].split(), s["en_yuksek"].split()
        assert len(s["ogrenci_no"]) == 9
        assert all(0 <= int(p) <= int(sinir) for p, sinir in zip(puanlar, en_yuksek, strict=True))


def test_yalnizca_bir_formda_toplam_bilerek_yanlis(satirlar):
    yanlislar = [s["form"] for s in satirlar
                 if sum(int(p) for p in s["puanlar"].split()) != int(s["yazilan_toplam"])]
    assert yanlislar == ["form_4"]


def test_her_rakam_en_az_iki_kez_yaziliyor(satirlar):
    puan_rakamlari = "".join(s["puanlar"].replace(" ", "") + s["yazilan_toplam"] for s in satirlar)
    assert all(puan_rakamlari.count(str(rakam)) >= 2 for rakam in range(10))


def test_sayfadaki_form_programin_okudugu_formdur():
    for sira, bilgi in enumerate(deneme_formu_uret.FORMLAR, start=1):
        _, soru_sayisi = form.formu_duzelt(deneme_formu_uret.sayfa_ciz(sira, bilgi))
        assert soru_sayisi == len(bilgi["en_yuksek"])
