# form.py testleri: formun çizilmesi, fotoğrafta bulunması ve düzeltilmesi

import itertools

import cv2
import numpy as np
import pytest
from PIL import Image

import form
from testler.yapay_form import fotografla, sayfaya_koy, zorlastir


def butun_kutular(soru_sayisi, hane_sayisi=9):
    yerler = form.kutu_yerleri(soru_sayisi, hane_sayisi)
    return yerler["numara"] + yerler["puan"] + [yerler["toplam"]]


def cakisiyor(a, b):
    return (a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and
            a[1] < b[1] + b[3] and b[1] < a[1] + a[3])


def en_buyuk_kayma(duz, kutular):
    """Kutuların basılı sol ve üst çizgileri olması gereken yerden en çok kaç piksel uzakta?"""
    duz = cv2.copyMakeBorder(duz, 20, 20, 20, 20, cv2.BORDER_REPLICATE)  # kenardaki kutular taşmasın
    farklar = []
    for x, y, en, boy in kutular:
        x, y = x + 20, y + 20
        dikey = duz[y + 20:y + boy - 20, x - 20:x + 21].mean(axis=0)
        yatay = duz[y - 20:y + 21, x + 20:x + en - 20].mean(axis=1)
        farklar += [abs(int(dikey.argmin()) - 20), abs(int(yatay.argmin()) - 20)]
    return max(farklar)


# --- Formun ölçüleri ---

@pytest.mark.parametrize("hane", [4, 9, 12])
@pytest.mark.parametrize("soru", range(1, 11))
def test_kutular_forma_sigar_ve_cakismaz(soru, hane):
    isaretler = [(x, y, form.ISARET, form.ISARET) for x, y in form.KOSELER]
    kutular = butun_kutular(soru, hane)
    assert len(kutular) == hane + soru + 1
    for x, y, en, boy in kutular:
        assert 0 <= x and 0 <= y and x + en <= form.EN and y + boy <= form.BOY
    for a, b in itertools.combinations(isaretler + kutular, 2):
        assert not cakisiyor(a, b)


def test_kutu_olculeri_tasarimdaki_gibi():
    yerler = form.kutu_yerleri(5, 9)
    assert all((en, boy) == (100, 110) for _, _, en, boy in yerler["numara"])  # 10 x 11 mm
    assert all(en == 200 for _, _, en, _ in yerler["puan"])                    # en fazla 20 mm
    assert yerler["toplam"][2] == 300                                          # 1,5 kat


def test_form_cizilir():
    goruntu = form.form_ciz([20] * 5)
    assert goruntu.shape == (460, 1800)  # 46 x 180 mm
    assert goruntu.dtype == np.uint8


@pytest.mark.parametrize("en_yuksek, hane", [([], 9), ([10] * 11, 9), ([0], 9), ([10], 3), ([10], 13)])
def test_gecersiz_form_cizilmez(en_yuksek, hane):
    with pytest.raises(ValueError):
        form.form_ciz(en_yuksek, hane)


# --- Fotoğrafta bulma ve düzeltme ---

@pytest.mark.parametrize("soru", range(1, 11))
def test_form_egik_ve_golgeli_fotografta_bulunur(soru):
    foto = fotografla(sayfaya_koy(form.form_ciz([10] * soru)), np.random.default_rng(soru))
    duz, bulunan_soru = form.formu_duzelt(foto)
    assert bulunan_soru == soru
    assert duz.shape == (460, 1800)
    assert en_buyuk_kayma(duz, butun_kutular(soru)) < 10  # 1 mm'lik kırpma payından az


@pytest.mark.parametrize("yon", range(4))
def test_fotograf_hangi_yone_donuk_olursa_olsun_form_duz_cikar(yon):
    bos = form.form_ciz([20] * 5)
    duz, _ = form.formu_duzelt(fotografla(sayfaya_koy(bos), np.random.default_rng(3), yon=yon))
    # Sol üstte "Öğrenci no" yazısı, sağ altta toplam kutusunun boş zemini olmalı
    assert duz[60:110, 120:380].std() > 2 * duz[380:440, 1500:1700].std()
    assert en_buyuk_kayma(duz, butun_kutular(5)) < 10


@pytest.mark.parametrize("genislik", [1280, 4032])
def test_kucuk_ve_buyuk_fotografta_bulunur(genislik):
    foto = fotografla(sayfaya_koy(form.form_ciz([20] * 5)), np.random.default_rng(5), yon=0)
    oran = genislik / foto.shape[1]
    foto = cv2.resize(foto, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA if oran < 1 else cv2.INTER_CUBIC)
    duz, soru = form.formu_duzelt(foto)
    assert soru == 5
    assert en_buyuk_kayma(duz, butun_kutular(5)) < 10


def test_kivrik_kagitta_kutular_basili_cizgilerine_oturur():
    kutular = butun_kutular(5)
    once, sonra = [], []
    for tohum in range(8):  # kâğıdın ortası 3,5 mm'ye kadar kayıyor
        foto = fotografla(sayfaya_koy(form.form_ciz([20] * 5)), np.random.default_rng(tohum), kivrilma=35)
        duz, _ = form.formu_duzelt(foto)
        once.append(en_buyuk_kayma(duz, kutular))
        sonra.append(en_buyuk_kayma(duz, [form.kutuyu_oturt(duz, kutu) for kutu in kutular]))
    assert max(once) > 10   # düzeltilmezse kutu çizgisi görüntüye giriyor
    assert max(sonra) <= 5


def test_kalin_yazi_kutunun_cizgisi_sanilmaz():
    # Titrek fotoğrafta basılı çizgiler soluklaşır, kalın yazılmış 7'nin üst çizgisi onlardan koyu kalır
    dolu = form.form_ciz([20] * 5)
    for x, y, en, boy in form.kutu_yerleri(5)["numara"]:
        cv2.putText(dolu, "7", (x + 20, y + 86), cv2.FONT_HERSHEY_SIMPLEX, 3, 50, 18)
    kaymalar = []
    for tohum in range(8):
        rng = np.random.default_rng(tohum)
        foto = zorlastir(fotografla(sayfaya_koy(dolu), rng, kivrilma=0), "titreme", rng)
        try:
            duz, _ = form.formu_duzelt(foto)
        except form.FormBulunamadi:
            continue  # titreme bazen köşe işaretlerini de okunmaz yapıyor
        for x, y, en, boy in form.kutu_yerleri(5)["numara"]:
            yeni_x, yeni_y, _, _ = form.kutuyu_oturt(duz, (x, y, en, boy))
            kaymalar.append(max(abs(yeni_x - x), abs(yeni_y - y)))
    assert len(kaymalar) >= 45    # en az 5 fotoğraf
    assert max(kaymalar) <= 6     # kâğıt düz: kutular yerinden oynamamalı


def test_tek_cizgisi_basilmamis_kutu_yerinden_oynamaz():
    bos = form.form_ciz([20] * 5)
    x, y, en, boy = kutu = form.kutu_yerleri(5)["puan"][2]
    bos[y + boy - 4:y + boy + 5, x + 4:x + en - 4] = 255  # alt çizgi yok
    assert form.kutuyu_oturt(bos, kutu)[:2] == pytest.approx((x, y), abs=3)  # üst çizgi yeter


def test_kutunun_yanlis_yerde_arandigi_anlasilir():
    bos = form.form_ciz([20] * 5)
    for x, y, en, boy in butun_kutular(5):
        assert form.cizgiler_yerinde_mi(bos, (x, y, en, boy))
        assert not form.cizgiler_yerinde_mi(bos, (x, y + 15, en, boy))  # 1,5 mm aşağıda aranmış
        assert not form.cizgiler_yerinde_mi(bos, (x + 15, y, en, boy))  # 1,5 mm sağda aranmış


# --- Bulunamadığı durumlar ---

def test_bir_kose_kapaliysa_ne_yapilacagi_soylenir():
    bos = form.form_ciz([20] * 5)
    x, y = form.KOSELER[2]
    bos[y:y + form.ISARET, x:x + form.ISARET] = 255  # sağ alt işaret yok
    with pytest.raises(form.FormBulunamadi, match="dört köşesi"):
        form.formu_duzelt(fotografla(sayfaya_koy(bos), np.random.default_rng(1)))


def test_formsuz_fotograf():
    with pytest.raises(form.FormBulunamadi, match="dört köşesi"):
        form.formu_duzelt(np.full((1500, 2000), 200, np.uint8))


def test_iki_form_birlikte_cekilirse_okunmaz():
    ustteki, alttaki = form.form_ciz([20] * 5), form.form_ciz([20] * 5)
    sayfa = np.full((1250, 2100), 243, np.uint8)
    sayfa[80:540, 150:1950] = np.minimum(ustteki, 243)
    sayfa[640:1100, 150:1950] = np.minimum(alttaki, 243)
    with pytest.raises(form.FormBulunamadi, match="birden fazla form"):
        form.formu_duzelt(fotografla(sayfa, np.random.default_rng(2)))


def test_iki_kagidin_yarisi_tek_form_sayilmaz():
    # Kamera yan yana duran iki kâğıdın arasına bakıyor: soldakinin sağ, sağdakinin sol köşeleri görünüyor
    bos = np.minimum(form.form_ciz([20] * 5), 243)
    sayfa = np.full((1250, 2100), 243, np.uint8)
    sayfa[110:570, 0:1000] = bos[:, 800:]
    sayfa[110:570, 1100:2100] = bos[:, :1000]
    with pytest.raises(form.FormBulunamadi):
        form.formu_duzelt(fotografla(sayfa, np.random.default_rng(2)))


def test_yandaki_kagidin_bir_kosesi_gorunse_de_form_okunur():
    sayfa = sayfaya_koy(form.form_ciz([20] * 5))
    x, y = form.KOSELER[0]
    kose = form.form_ciz([20] * 5)[y - 20:y + 80, x - 20:x + 80]
    sayfa[1100:1200, 1900:2000] = np.minimum(kose, 243)  # başka bir formun sol üst köşesi
    duz, soru = form.formu_duzelt(fotografla(sayfa, np.random.default_rng(4)))
    assert soru == 5
    assert en_buyuk_kayma(duz, butun_kutular(5)) < 10


# --- Dosya okuma ve kaydetme ---

def test_turkce_adli_dosya_okunur(tmp_path):
    yol = tmp_path / "Görüntü Çözümleme ğüşıöç.png"
    yol.write_bytes(cv2.imencode(".png", np.full((20, 30), 90, np.uint8))[1].tobytes())
    assert form.fotograf_oku(yol).shape == (20, 30)


@pytest.mark.parametrize("icerik", [b"", b"bu bir fotograf degil"])
def test_acilamayan_dosyada_ne_yapilacagi_soylenir(tmp_path, icerik):
    yol = tmp_path / "foto.heic"
    yol.write_bytes(icerik)
    with pytest.raises(form.FormBulunamadi, match="JPEG"):
        form.fotograf_oku(yol)


def test_png_gercek_boyutunda_kaydedilir(tmp_path):
    form.png_kaydet(form.form_ciz([20] * 5), tmp_path / "form.png")
    with Image.open(tmp_path / "form.png") as resim:
        genislik_mm = resim.width / resim.info["dpi"][0] * 25.4
    assert genislik_mm == pytest.approx(180, abs=0.1)


def test_pdf_a4_boyutunda_kaydedilir(tmp_path):
    sayfa = form.a4_sayfasi(form.form_ciz([20] * 5))
    assert sayfa.shape == (2970, 2100)
    form.pdf_kaydet([sayfa, sayfa], tmp_path / "form.pdf")
    pdf = (tmp_path / "form.pdf").read_bytes()
    assert pdf.startswith(b"%PDF")
    assert b"595" in pdf and b"841" in pdf  # A4: 595 x 842 punto
    assert b"/Count 2" in pdf


def test_yuklenen_fotograf_dosyaya_yazilmadan_cozulur():
    fotograf = np.random.default_rng(0).integers(0, 255, (40, 60), np.uint8)
    veri = cv2.imencode(".png", fotograf)[1].tobytes()
    assert np.array_equal(form.fotograf_coz(veri), fotograf)
    for bozuk in (b"", b"HEIC degil"):
        with pytest.raises(form.FormBulunamadi, match="JPEG"):
            form.fotograf_coz(bozuk)
