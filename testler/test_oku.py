# oku.py testleri: kutudaki sayının rakamlara ayrılması ve bütün kâğıdın okunması

import os

import cv2
import numpy as np
import pytest

import form
import oku
from kontrol import BASKA_FORM, KONTROL_ET, TAMAM, YENIDEN_CEK
from on_isleme import rakami_hazirla
from testler.yapay_form import fotografla, mnist_rakamlari, rastgele_kagit, sayfaya_koy, zorlastir


# --- Eşikleme: ışık ---

def kagit_ve_yazi(aydinlik):
    """Aydınlığı verilen haritaya göre değişen kâğıtta kalem çizgisi. Mürekkep, kâğıdın %35'i kadar ışık yansıtır."""
    yansitma = np.ones((460, 1800), np.float32)
    for x in range(100, 1800, 200):
        cv2.line(yansitma, (x, 180), (x + 40, 280), 0.35, 7)
    cizgiler = yansitma < 0.5
    return cv2.GaussianBlur(yansitma * aydinlik, (5, 5), 0).astype(np.uint8), cizgiler


def test_keskin_golgenin_kenari_yazi_sanilmaz():
    aydinlik = np.full((460, 1800), 220, np.float32)
    aydinlik[:, 860:] *= 0.45  # elin gölgesi: kenarı iki çizginin arasından geçiyor
    foto, cizgiler = kagit_ve_yazi(cv2.GaussianBlur(aydinlik, (0, 0), 6))
    beyaz = oku.esikle(foto) == 255
    assert not beyaz[:, 800:890].any()       # gölgenin kenarı boş kalmalı
    assert beyaz[cizgiler].mean() > 0.95     # gölgedeki ve ışıktaki çizgiler bulunmalı


def test_karanlik_fotografta_yazi_bulunur():
    foto, cizgiler = kagit_ve_yazi(np.full((460, 1800), 45, np.float32))
    beyaz = oku.esikle(foto) == 255
    assert beyaz[cizgiler].mean() > 0.95


def test_kalin_kalemle_ici_dolmus_rakam_silinmez():
    foto = np.full((300, 300), 215, np.uint8)
    cv2.ellipse(foto, (150, 150), (24, 40), 0, 0, 360, 70, -1)  # ortası mürekkeple dolmuş, 5 mm genişliğinde bir 0
    dolu = foto == 70
    beyaz = oku.esikle(cv2.GaussianBlur(foto, (5, 5), 0)) == 255
    assert beyaz[dolu].mean() > 0.85


# --- Kutudaki sayıyı rakamlara ayırma ---
# Buradaki kutular eşiklenmiş görüntülerdir: siyah zemin (0), beyaz yazı (255)

def kutu(*cizgiler, kalinlik=7):
    """180 x 124 piksellik boş kutuya verilen çizgileri çizer. Çizgi: noktaların listesi."""
    goruntu = np.zeros((124, 180), np.uint8)
    for noktalar in cizgiler:
        cv2.polylines(goruntu, [np.int32(noktalar)], False, 255, kalinlik)
    return goruntu


def yazi(metin):
    goruntu = np.zeros((124, 180), np.uint8)
    cv2.putText(goruntu, metin, (12, 92), cv2.FONT_HERSHEY_SIMPLEX, 2.4, 255, 6)
    return goruntu


def test_bos_kutu():
    maskeler, iz_var = oku.rakamlara_ayir(kutu())
    assert maskeler == [] and not iz_var


@pytest.mark.parametrize("sayi", ["7", "42", "100"])
def test_sayi_rakamlarina_ayrilir(sayi):
    maskeler, iz_var = oku.rakamlara_ayir(yazi(sayi))
    assert len(maskeler) == len(sayi) and not iz_var
    sollar = [np.where(m.any(axis=0))[0][0] for m in maskeler]
    assert sollar == sorted(sollar)  # soldan sağa sıralı


def test_ust_cizgisi_kopuk_5_tek_rakamdir():
    govde = [(60, 50), (58, 65), (90, 70), (92, 95), (60, 105)]
    ust_cizgi = [(66, 32), (105, 28)]
    maskeler, iz_var = oku.rakamlara_ayir(kutu(govde, ust_cizgi))
    assert len(maskeler) == 1 and not iz_var


def test_saga_kaymis_ust_cizgi_5e_aittir():
    # 5'in üst çizgisi çoğu zaman ayrı ve gövdenin sağına doğru yazılır: gövdeyle üst üste gelmez
    govde = [(62, 40), (56, 62), (80, 72), (78, 95), (50, 98)]
    ust_cizgi = [(92, 34), (125, 30)]
    maskeler, iz_var = oku.rakamlara_ayir(kutu(govde, ust_cizgi))
    assert len(maskeler) == 1 and not iz_var
    assert maskeler[0][34, 100] == 255  # çizgi rakamın maskesinde


def test_rakamin_yanindaki_kisa_cizgi_rakama_katilmaz():
    # "8-" gibi: çizgi rakamın üstünde değil ortasında
    maskeler, iz_var = oku.rakamlara_ayir(kutu([(40, 30), (70, 30), (70, 95), (40, 95), (40, 30)], [(84, 62), (112, 62)]))
    assert len(maskeler) == 1 and iz_var


@pytest.mark.parametrize("kenar", [np.s_[:5, :], np.s_[-5:, :], np.s_[:, :4], np.s_[:, -4:]],
                         ids=["ust", "alt", "sol", "sag"])
def test_kutu_cizgisinin_kalintisi_rakam_sayilmaz(kenar):
    goruntu = yazi("8")
    goruntu[kenar] = 255
    maskeler, iz_var = oku.rakamlara_ayir(goruntu)
    assert len(maskeler) == 1 and not iz_var
    assert not maskeler[0][kenar].any()


def test_kutunun_ustune_tasan_1_silinmez():
    maskeler, _ = oku.rakamlara_ayir(kutu([(90, 0), (90, 80)], kalinlik=6))
    assert len(maskeler) == 1


@pytest.mark.parametrize("sol", [0, 176])
def test_kutunun_yan_kenarina_yapisik_yazilan_1_silinmez(sol):
    # 1 mm içeriden kestiğimiz için, çizginin dibine yazılmış ince bir 1 kesimin kenarına değer.
    # Kutu çizgisinin kalıntısından farkı: çizgi kutunun köşesine kadar uzanır, 1 uzanmaz.
    goruntu = kutu([(sol, 28), (sol, 98)], [(90, 30), (120, 95)])
    maskeler, iz_var = oku.rakamlara_ayir(goruntu)
    assert len(maskeler) == 2 and not iz_var


def test_sifir_yerine_konan_kisa_cizgi_rakam_sayilmaz_ama_fark_edilir():
    maskeler, iz_var = oku.rakamlara_ayir(kutu([(70, 60), (105, 60)]))
    assert maskeler == [] and iz_var


def test_bucuklu_puandaki_virgul_fark_edilir():
    yedi, virgul = [(20, 30), (55, 30), (35, 95)], [(75, 92), (70, 104)]
    bes = [(125, 30), (98, 32), (96, 58), (122, 66), (120, 92), (92, 95)]
    maskeler, iz_var = oku.rakamlara_ayir(kutu(yedi, virgul, bes))
    assert len(maskeler) == 2 and iz_var


def test_toz_ve_gurultu_onemsenmez():
    goruntu = yazi("6")
    goruntu[10:14, 150:154] = 255
    maskeler, iz_var = oku.rakamlara_ayir(goruntu)
    assert len(maskeler) == 1 and not iz_var


def test_numara_kutusunda_butun_parcalar_tek_rakamdir():
    kopuk_4 = kutu([(30, 30), (30, 65), (50, 65)], [(70, 20), (70, 105)])
    assert len(oku.rakamlara_ayir(kopuk_4)[0]) == 2
    assert len(oku.rakamlara_ayir(kopuk_4, tek_rakam=True)[0]) == 1


# --- Bütün kâğıt ---

@pytest.fixture(scope="module")
def modeller():
    return oku.modelleri_yukle()


@pytest.fixture(scope="module")
def rakamlar():
    return mnist_rakamlari("test")


def test_gercek_el_yazisi_rakamlar_okunur(modeller):
    # İlk aşamadan kalan, kâğıda elle yazılmış 10 rakamın fotoğrafı: rakam_0.jpg ... rakam_9.jpg
    klasor = os.path.join(os.path.dirname(oku.__file__), "ornekler", "gercek")
    fotograflar = [form.fotograf_oku(os.path.join(klasor, f"rakam_{i}.jpg")) for i in range(10)]
    girdi = np.stack([rakami_hazirla(foto, ortala=True)["sonuc"] for foto in fotograflar])[..., np.newaxis]
    assert modeller["rakam"].predict(girdi, verbose=0).argmax(axis=1).tolist() == list(range(10))
    assert not (modeller["yapisik"].predict(girdi, verbose=0) > oku.YAPISIK_ESIGI).any()  # hepsi tek rakam


def test_dolu_kagit_okunur(modeller, rakamlar):
    foto, gercek = rastgele_kagit(5, np.random.default_rng(1), rakamlar)
    sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
    assert sonuc["puanlar"] == gercek["puanlar"]
    assert sonuc["yazilan_toplam"] == gercek["yazilan_toplam"] == sonuc["hesaplanan_toplam"]
    assert sonuc["ogrenci_no"] == gercek["ogrenci_no"]
    assert (sonuc["durum"], sonuc["nedenler"], sonuc["supheli_kutular"]) == (TAMAM, [], [])


def test_kutunun_formdaki_yeri_bildirilir(modeller, rakamlar):
    # Ekranda kutu, kenarına taşan yazı da görünsün diye çizgileriyle birlikte gösterilir
    foto, gercek = rastgele_kagit(5, np.random.default_rng(1), rakamlar)
    sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
    beklenen = form.kutu_yerleri(5, 9)
    kutular = sonuc["kutular"]
    for kutu, yer in zip(kutular["numara"] + kutular["puan"] + [kutular["toplam"]],
                         beklenen["numara"] + beklenen["puan"] + [beklenen["toplam"]], strict=True):
        assert np.abs(np.subtract(kutu["yer"], yer)).max() <= form.ARAMA
        assert np.array_equal(form.kutuyu_kes(sonuc["form"], kutu["yer"]), kutu["goruntu"])


def test_ogretmenin_toplama_hatasi_yakalanir(modeller, rakamlar):
    foto, gercek = rastgele_kagit(5, np.random.default_rng(1), rakamlar, toplam_farki=-5)
    sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
    assert sonuc["durum"] == KONTROL_ET
    assert sonuc["hesaplanan_toplam"] == sum(gercek["puanlar"])
    assert "Toplam tutmuyor" in sonuc["nedenler"][0]
    assert sonuc["supheli_kutular"] == [5]


def test_birbirine_degen_18_ogretmenin_elde_hatasiyla_cakissa_bile_gecmez(modeller, rakamlar):
    # 600 kâğıtlık ölçümde bulunan hata: 18'in 1'i 8'e değiyor, program 8 okuyor (10 eksik).
    # Öğretmen de toplarken eldeyi unutup 10 eksik yazmış: toplam tutuyor ve kâğıt "Tamam" sayılıyordu.
    rng = np.random.default_rng([77, 505])
    rng.integers(1, 11), rng.random()  # ölçümde bu iki sayı toplama hatasını seçmek için çekilmişti
    foto, gercek = rastgele_kagit(5, rng, rakamlar, toplam_farki=-10)
    assert gercek["puanlar"] == [10, 17, 0, 1, 18] and gercek["yazilan_toplam"] == 36
    sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
    assert sonuc["durum"] == KONTROL_ET
    assert "Soru 5 kutusunda rakamlar birbirine değiyor olabilir" in sonuc["nedenler"]
    assert 4 in sonuc["supheli_kutular"]


def test_rakamlari_sik_yazilmis_kagitlar_sessizce_gecmez(modeller, rakamlar):
    uyarilan = 0
    for tohum in range(8):
        foto, gercek = rastgele_kagit(5, np.random.default_rng(600 + tohum), rakamlar, aralik=(-14, -4))
        sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
        okunan = sonuc["puanlar"] + [sonuc["yazilan_toplam"]]
        assert sonuc["durum"] != TAMAM or okunan == gercek["puanlar"] + [gercek["yazilan_toplam"]]
        uyarilan += any("birbirine değiyor" in neden for neden in sonuc["nedenler"])
    assert uyarilan >= 5


class KararsizModel:
    """Gerçek modelin cevabını verir, ama seçilen rakamlarda ikinci bir ihtimal daha görür."""

    def __init__(self, model, ikinci_ihtimaller):  # {kâğıttaki kaçıncı rakam: ikinci ihtimal}
        self.model, self.ikinci_ihtimaller = model, ikinci_ihtimaller

    def __call__(self, girdi):
        olasiliklar = np.array(self.model(girdi))
        for sira, rakam in self.ikinci_ihtimaller.items():
            olasiliklar[sira] *= 0.7
            olasiliklar[sira, rakam] += 0.3
        return olasiliklar


def test_toplam_tutsa_bile_iki_supheli_kutu_ogretmene_sorulur(modeller, rakamlar):
    foto, gercek = rastgele_kagit(5, np.random.default_rng(0), rakamlar)  # puanlar 17, 13, 10, 5, 6
    assert oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)["durum"] == TAMAM

    # Soru 1'in son rakamı 1 fazla, Soru 2'nin son rakamı 1 eksik de olabilir: toplam yine tutar
    ilk_puanlar = [str(puan) for puan in gercek["puanlar"][:2]]
    son_1 = 9 + len(ilk_puanlar[0]) - 1                 # önce 9 numara hanesi gelir
    son_2 = son_1 + len(ilk_puanlar[1])
    kararsiz = KararsizModel(modeller["rakam"], {son_1: int(ilk_puanlar[0][-1]) + 1, son_2: int(ilk_puanlar[1][-1]) - 1})
    sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, {**modeller, "rakam": kararsiz})
    assert sonuc["puanlar"] == gercek["puanlar"]        # okunan değerler değişmedi
    assert sonuc["durum"] == KONTROL_ET
    assert sonuc["nedenler"] == ["Toplam tutuyor, ama Soru 1 ile Soru 2 yanlış okunmuş olabilir"]
    assert sonuc["supheli_kutular"] == [0, 1]


def test_doldurulmamis_formda_hicbir_sey_okunmaz(modeller):
    foto = fotografla(sayfaya_koy(form.form_ciz([20] * 5)), np.random.default_rng(0))
    sonuc = oku.kagidi_oku(foto, [20] * 5, 9, modeller)
    assert sonuc["puanlar"] == [None] * 5
    assert sonuc["yazilan_toplam"] is None and sonuc["ogrenci_no"] is None
    assert sonuc["durum"] == KONTROL_ET
    assert "Öğrenci numarası yazılmamış" in sonuc["nedenler"]


def test_form_yoksa_yeniden_cek(modeller):
    sonuc = oku.kagidi_oku(np.full((1500, 2000), 200, np.uint8), [20] * 5, 9, modeller)
    assert sonuc["durum"] == YENIDEN_CEK
    assert "dört köşesi" in sonuc["nedenler"][0]


def test_baska_sinavin_formu(modeller):
    foto = fotografla(sayfaya_koy(form.form_ciz([10] * 10)), np.random.default_rng(0))
    sonuc = oku.kagidi_oku(foto, [20] * 5, 9, modeller)
    assert sonuc["durum"] == BASKA_FORM
    assert "10" in sonuc["nedenler"][0] and "5" in sonuc["nedenler"][0]


@pytest.mark.parametrize("soru", [5, 10])
def test_on_kagitta_basari_ve_sessiz_hata(modeller, rakamlar, soru):
    dogru = toplam = 0
    for tohum in range(10):
        foto, gercek = rastgele_kagit(soru, np.random.default_rng(100 * soru + tohum), rakamlar)
        sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
        okunan = sonuc["puanlar"] + [sonuc["yazilan_toplam"]]
        yazan = gercek["puanlar"] + [gercek["yazilan_toplam"]]
        dogru += sum(a == b for a, b in zip(okunan, yazan, strict=True))
        toplam += len(yazan)
        if sonuc["durum"] == TAMAM:
            assert okunan == yazan  # "Tamam" denen kâğıtta yanlış puan olamaz
    assert dogru / toplam >= 0.90


def test_kivrik_kagit_okunur(modeller, rakamlar):
    dogru = toplam = 0
    for tohum in range(10):
        foto, gercek = rastgele_kagit(5, np.random.default_rng(900 + tohum), rakamlar, kivrilma=35)
        sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
        dogru += sum(a == b for a, b in zip(sonuc["puanlar"], gercek["puanlar"], strict=True))
        toplam += 5
    assert dogru / toplam >= 0.90


def test_cok_kivrik_kagit_ya_dogru_okunur_ya_yeniden_cekilir(modeller, rakamlar):
    # Kâğıdın ortası 4,5 mm'den çok kayınca kutular bulunamıyor ve okunan sayılar anlamsızlaşıyordu
    geri_cevrilen = dogru = toplam = 0
    for tohum in range(12):
        foto, gercek = rastgele_kagit(5, np.random.default_rng(950 + tohum), rakamlar, kivrilma=100)  # en çok 10 mm
        sonuc = oku.kagidi_oku(foto, gercek["en_yuksek"], 9, modeller)
        if sonuc["durum"] == YENIDEN_CEK:
            assert "kıvrık" in sonuc["nedenler"][0]
            geri_cevrilen += 1
        else:
            dogru += sum(a == b for a, b in zip(sonuc["puanlar"], gercek["puanlar"], strict=True))
            toplam += 5
    assert geri_cevrilen >= 4
    assert dogru / toplam >= 0.90


@pytest.mark.parametrize("silinen, okunur", [([2], True), ([0, 2], False)])
def test_tek_kutunun_cizgisi_silikse_kagit_geri_cevrilmez(modeller, silinen, okunur):
    bos = form.form_ciz([20] * 5)
    for i in silinen:  # alt çizgisi basılmamış kutular
        x, y, en, boy = form.kutu_yerleri(5)["puan"][i]
        bos[y + boy - 4:y + boy + 5, x + 4:x + en - 4] = 255
    if okunur:
        assert len(oku.kutulari_oku(bos, 5, 9, modeller)["puan"]) == 5
    else:
        with pytest.raises(form.FormBulunamadi, match="kıvrık"):
            oku.kutulari_oku(bos, 5, 9, modeller)


@pytest.mark.parametrize("kosul", ["keskin gölge", "karanlık", "WhatsApp"])
def test_zor_fotograf_okunur(modeller, rakamlar, kosul):
    dogru = toplam = 0
    for tohum in range(4):
        rng = np.random.default_rng(300 + tohum)
        foto, gercek = rastgele_kagit(5, rng, rakamlar)
        sonuc = oku.kagidi_oku(zorlastir(foto, kosul, rng), gercek["en_yuksek"], 9, modeller)
        okunan = sonuc["puanlar"] + [sonuc["yazilan_toplam"]]
        yazan = gercek["puanlar"] + [gercek["yazilan_toplam"]]
        dogru += sum(a == b for a, b in zip(okunan, yazan))
        toplam += len(yazan)
        assert sonuc["durum"] != TAMAM or okunan == yazan
    assert dogru / toplam >= 0.9
