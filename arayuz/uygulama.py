# Sınav kâğıdı puan okuyucu: öğretmenin kullandığı ekran
#
# Açmak için baslat.command (Mac) ya da baslat.bat (Windows) dosyasına çift tıklanır.
# Elle:  python -m streamlit run arayuz/uygulama.py
#
# Bu dosyada görüntü işleme yok: kâğıdı ana klasördeki oku.py okur. Burası gösterir ve düğmeleri dinler.
#
# Streamlit'te her tıklamada bu dosya baştan sona yeniden çalışır. Unutulmaması gerekenler (okunmuş
# kâğıtlar, öğretmenin kararları) st.session_state'te, yani bellekte durur ve sayfa kapanınca silinir.

import hashlib
import io
import os
import re
import sys
import traceback

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageDraw

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # ana klasördeki oku.py bulunabilsin

import dosyalar
import form
import form_ciz
import oku
from kontrol import BASKA_FORM, TAMAM, YENIDEN_CEK
from ogrenci import BITTI, durum_yazisi, eksik_ogrenciler, kagitlari_degerlendir, karari_kontrol_et

FOTOGRAF_TURLERI = ["jpg", "jpeg", "png", "heic", "heif"]  # HEIC okunamaz, ama ne yapılacağı söylenir
YENI_SINAV = "Yeni sınav tanımla"
LISTEDE_YOK = "listede yok"
DUSUK_GUVEN = 0.8           # model bir rakamdan bu kadar emin değilse kutu fosforlu kalemle boyanır
KIRMIZI_KALEM = (200, 16, 46)
FOSFORLU_KALEM = (255, 229, 100)

STIL = """<style>
.block-container { max-width: 1120px; padding-top: 2.5rem; }
/* Puan kutuları kâğıttaki kutunun altında durur: büyük rakam, ortada, artı-eksi düğmesi yok.
   Streamlit'in 128 piksellik alt sınırını küçültüyoruz ki 10 soru yan yana sığsın */
[class*="st-key-puanlar_"] [data-testid="stColumn"] { min-width: 4rem; }
[class*="st-key-puanlar_"] [data-testid="stNumberInput"] input { font-size: 1.35rem; font-weight: 600; text-align: center; }
[class*="st-key-puanlar_"] [data-testid="stNumberInputClearButton"],
[class*="st-key-puanlar_"] [data-testid="stNumberInputStepDown"],
[class*="st-key-puanlar_"] [data-testid="stNumberInputStepUp"] { display: none; }
/* Streamlit'in çevrilemeyen İngilizce yazıları: gizle ya da yerine Türkçesini koy */
[data-testid="InputInstructions"], [data-testid="stElementToolbar"] { display: none; }
[data-testid="stFileUploaderDropzone"] button p, [data-testid="stFileUploaderDropzoneInstructions"] span { font-size: 0; }
[data-testid="stFileUploaderDropzone"] button p::after { content: "Dosya seç"; font-size: 1rem; }
[data-testid="stFileUploaderDropzoneInstructions"] span::after { content: "ya da buraya sürükle"; font-size: 0.9rem; }
</style>"""


def ekran() -> None:
    kose_isareti = Image.fromarray(cv2.aruco.generateImageMarker(form.SOZLUK, 16, 60))
    st.set_page_config(page_title="Puan okuyucu", page_icon=kose_isareti, layout="wide")
    st.html(STIL)
    st.title("Sınav kâğıdı puan okuyucu")

    sinavlar = {sinav["dosya"]: sinav for sinav in dosyalar.sinavlari_oku(dosyalar.SINAV_KLASORU)}
    sekmeler = ["Sınavdan önce: form hazırla", "Sınavdan sonra: kâğıtları oku"]
    once, sonra = st.tabs(sekmeler, default=sekmeler[1] if sinavlar else sekmeler[0])
    with once:
        form_hazirla(sinavlar)
    with sonra:
        if sinavlar:
            kagitlari_oku(sinavlar)
        else:
            st.info("Önce sınavını tanımla: soldaki sekmede sınavın adını ve soru puanlarını yaz.")


# --- Sınavdan önce: form ---

def form_hazirla(sinavlar: dict) -> None:
    if not sinavlar:
        yeni_sinav()
        return
    if st.session_state.get("hazirlanan") not in sinavlar:
        st.session_state.hazirlanan = YENI_SINAV
    secilen = st.selectbox("Sınav", [YENI_SINAV, *sinavlar], key="hazirlanan",
                           format_func=lambda dosya: YENI_SINAV if dosya == YENI_SINAV else sinavlar[dosya]["ad"])
    if secilen == YENI_SINAV:
        yeni_sinav()
    else:
        kayitli_sinav(sinavlar[secilen])


def yeni_sinav() -> None:
    sol, orta, sag = st.columns([2, 1, 1])
    sol.text_input("Sınavın adı", key="yeni_ad", placeholder="Örneğin: Görüntü İşleme Final 2026")
    soru_sayisi = orta.number_input("Soru sayısı", 1, form_ciz.EN_COK_SORU, 5, key="yeni_soru_sayisi")
    hane_sayisi = sag.number_input("Öğrenci numarası kaç hane?", 4, 12, 9, key="yeni_hane_sayisi")

    st.markdown("Her soru en fazla kaç puan?")
    with st.container(key="puanlar_yeni"):
        en_yuksek = [sutun.number_input(f"Soru {i + 1}", 1, 100, esit_pay(soru_sayisi, i),
                                        key=f"yeni_en_yuksek_{soru_sayisi}_{i}")
                     for i, sutun in enumerate(st.columns(soru_sayisi, gap="xsmall", wrap=False))]

    st.caption(f"Sınavın toplamı {sum(en_yuksek)} puan. Kâğıda basılacak form böyle görünür:")
    st.image(form_ciz.form_ciz(en_yuksek, hane_sayisi), width="stretch")
    st.button("Sınavı kaydet", type="primary", on_click=sinavi_kaydet)
    if hata := st.session_state.pop("sinav_hatasi", None):
        st.error(hata)


def esit_pay(soru_sayisi: int, i: int) -> int:
    """100 puanı sorulara böler: 3 soruda 34, 33, 33"""
    return 100 // soru_sayisi + (i < 100 % soru_sayisi)


def sinavi_kaydet() -> None:
    # Değerleri düğme çizilirken değil, basıldığı anda okuyoruz: öğretmen son puanı yazıp hemen basmış olabilir
    girilen = st.session_state
    soru_sayisi = girilen.yeni_soru_sayisi
    en_yuksek = [girilen.get(f"yeni_en_yuksek_{soru_sayisi}_{i}", esit_pay(soru_sayisi, i)) for i in range(soru_sayisi)]
    try:
        sinav = dosyalar.sinav_kaydet(girilen.yeni_ad, en_yuksek, girilen.yeni_hane_sayisi, dosyalar.SINAV_KLASORU)
    except dosyalar.DosyaHatasi as hata:
        st.session_state.sinav_hatasi = str(hata)
    else:
        st.session_state.hazirlanan = st.session_state.okunan = sinav["dosya"]  # iki sekmede de bu sınav seçilsin


def kayitli_sinav(sinav: dict) -> None:
    pdf, png = form_dosyalari(tuple(sinav["en_yuksek"]), sinav["hane_sayisi"])
    st.image(png, width="stretch")
    st.markdown("Formu sınavın **ilk sayfasının en başına** koy. Word'de Ekle, Resim ile ekleyebilirsin; boyutunu "
                "değiştirme. Numarayı öğrenci, puanları ve toplamı sen yazarsın.")
    with st.container(horizontal=True):
        st.download_button("Word için resmi indir (PNG)", png, f"{dosya_adi(sinav['ad'])} form.png", type="primary")
        st.download_button("Formu A4 sayfası olarak indir (PDF)", pdf, f"{dosya_adi(sinav['ad'])} form.pdf")
        with st.popover("Sınavı sil"):
            st.write("Sınavın tanımı silinir. Bastığın formları bu tanım olmadan okuyamazsın.")
            st.button("Evet, sil", on_click=dosyalar.sinav_sil, args=(sinav, dosyalar.SINAV_KLASORU))


@st.cache_data(show_spinner=False)
def form_dosyalari(en_yuksek: tuple, hane_sayisi: int) -> tuple:
    goruntu = form_ciz.form_ciz(list(en_yuksek), hane_sayisi)
    pdf, png = io.BytesIO(), io.BytesIO()
    form_ciz.pdf_kaydet([form_ciz.a4_sayfasi(goruntu)], pdf)
    form_ciz.png_kaydet(goruntu, png)
    return pdf.getvalue(), png.getvalue()


# --- Sınavdan sonra: kâğıtlar ---

def kagitlari_oku(sinavlar: dict) -> None:
    if st.session_state.get("okunan") not in sinavlar:
        st.session_state.okunan = next(iter(sinavlar))  # en yeni sınav
    secilen = st.selectbox("Sınav", list(sinavlar), key="okunan", format_func=lambda dosya: sinavlar[dosya]["ad"])
    sinav = sinavlar[secilen]
    kagitlar = st.session_state.setdefault("kagitlar", {}).setdefault(secilen, [])

    sol, sag = st.columns(2)
    with sol:
        fotograf_yukle(sinav, kagitlar)
    with sag:
        liste = liste_yukle(sinav["hane_sayisi"])
    if not kagitlar:
        st.caption("Her kâğıt için bir fotoğraf çek; formun dört köşesindeki kareler görünsün. Fotoğraflar, sınıf listesi "
                   "ve notlar bu bilgisayardan çıkmaz, sayfayı kapatınca silinir.")
        return

    satirlar = kagitlari_degerlendir(kagitlar, len(sinav["en_yuksek"]), liste)
    ozet_ve_excel(sinav, satirlar, liste)

    # Aynı anda tek kâğıt sorulur: öğretmenin "Düzelt" dediği ya da kontrol bekleyenlerin ilki
    ciftler = {kagit["kimlik"]: (kagit, satir) for kagit, satir in zip(kagitlar, satirlar)}
    ertelenen = st.session_state.setdefault("ertelenen", [])
    bekleyen = sorted((kimlik for kimlik, (_, satir) in ciftler.items() if satir["durum"] not in BITTI),
                      key=lambda kimlik: ertelenen.index(kimlik) if kimlik in ertelenen else -1)
    acik = st.session_state.get("acik")
    if acik not in ciftler:
        acik = bekleyen[0] if bekleyen else None
    if acik:
        onaylananlar = {k["karar"]["ogrenci_no"]: k["dosya"] for k in kagitlar if k["karar"] and k["kimlik"] != acik}
        kontrol_karti(*ciftler[acik], sinav, liste, onaylananlar, kagitlar, len(bekleyen))

    gecenler = [cift for kimlik, cift in ciftler.items() if cift[1]["durum"] in BITTI and kimlik != acik]
    if gecenler:
        gecenleri_goster(gecenler)


def fotograf_yukle(sinav: dict, kagitlar: list) -> None:
    # Okunan fotoğraflar yükleme alanından kaldırılır: alana her seferinde yeni bir ad (key) veriyoruz
    sira = st.session_state.setdefault("yukleme_sirasi", 0)
    yuklenenler = st.file_uploader("Fotoğraflar", FOTOGRAF_TURLERI, accept_multiple_files=True,
                                   key=f"fotograflar_{sinav['dosya']}_{sira}")
    if yuklenenler:
        st.session_state.zaten_ekli = fotograflari_ekle(yuklenenler, sinav, kagitlar)
        st.session_state.yukleme_sirasi += 1
        st.rerun()
    if zaten_ekli := st.session_state.pop("zaten_ekli", 0):
        st.info(f"{zaten_ekli} fotoğraf zaten ekliydi, ikinci kez eklenmedi.")


def fotograflari_ekle(yuklenenler: list, sinav: dict, kagitlar: list) -> int:
    """Yeni fotoğrafları okuyup listeye ekler. Daha önce eklenmiş olanların sayısını döndürür."""
    modeller = modelleri_hazirla()
    ilerleme = st.progress(0.0)
    zaten_ekli = 0
    for sira, dosya in enumerate(yuklenenler):
        ilerleme.progress(sira / len(yuklenenler), f"{sira + 1} / {len(yuklenenler)} okunuyor: {duz_yazi(dosya.name)}")
        veri = dosya.getvalue()
        kimlik = hashlib.sha256(veri).hexdigest()[:16]  # içeriği aynı olan fotoğrafın kimliği de aynıdır
        eski = next((kagit for kagit in kagitlar if kagit["kimlik"] == kimlik), None)
        if eski:
            zaten_ekli += eski["yukleme"] != dosya.file_id
            continue
        kagitlar.append({"kimlik": kimlik, "yukleme": dosya.file_id, "karar": None,
                         "dosya": benzersiz_ad(dosya.name, [kagit["dosya"] for kagit in kagitlar]),
                         **fotografi_oku(veri, sinav, modeller)})
    return zaten_ekli


@st.cache_resource(show_spinner="Program ilk kâğıt için hazırlanıyor, yaklaşık 10 saniye sürer.")
def modelleri_hazirla() -> dict:
    return oku.modelleri_yukle()


def fotografi_oku(veri: bytes, sinav: dict, modeller: dict) -> dict:
    """Bir fotoğrafı okur, ekranda gösterilecek görüntülerini hazırlar."""
    # Fotoğraf diske yazılmadan, bellekte gri görüntüye çevrilir
    gri = cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_GRAYSCALE) if veri else None
    if gri is None:
        neden = "Dosya açılamadı. Fotoğrafı JPEG olarak kaydedip yeniden yükle."
        return {"okuma": {"durum": YENIDEN_CEK, "nedenler": [neden]}, "resimler": {}}
    try:
        okuma = oku.kagidi_oku(gri, sinav["en_yuksek"], sinav["hane_sayisi"], modeller)
    except Exception:  # beklenmeyen bir hata tek kâğıtta kalsın, ötekileri durdurmasın
        traceback.print_exc()
        return {"okuma": {"durum": YENIDEN_CEK, "nedenler": ["Fotoğraf okunamadı. Yeniden çek."]}, "resimler": {}}
    if "kutular" in okuma:
        return {"okuma": okuma, "resimler": kagit_resimleri(okuma)}
    kucuk = cv2.resize(gri, None, fx=900 / gri.shape[1], fy=900 / gri.shape[1], interpolation=cv2.INTER_AREA)
    return {"okuma": okuma, "resimler": {"fotograf": jpeg(kucuk)}}


def benzersiz_ad(ad: str, kullanilanlar: list) -> str:
    """Telefon bütün fotoğraflara aynı adı vermiş olabilir: image.jpg, image (2).jpg, ..."""
    govde, uzanti = os.path.splitext(ad)
    sayi = 1
    while ad in kullanilanlar:
        sayi += 1
        ad = f"{govde} ({sayi}){uzanti}"
    return ad


def liste_yukle(hane_sayisi: int) -> list:
    dosya = st.file_uploader("Sınıf listesi (isteğe bağlı)", ["xlsx", "csv"], key="liste",
                             help="İlk sütun öğrenci numarası, ikinci sütun ad soyad")
    if not dosya:
        return []
    try:
        liste, uyarilar = dosyalar.sinif_listesi_oku(dosya.name, dosya.getvalue(), hane_sayisi)
    except dosyalar.DosyaHatasi as hata:
        st.error(str(hata))
        return []
    st.caption(f"{len(liste)} öğrenci okundu.")
    if uyarilar:
        st.warning("\n".join(f"- {duz_yazi(uyari)}" for uyari in uyarilar))
    return liste


def ozet_ve_excel(sinav: dict, satirlar: list, liste: list) -> None:
    bekleyen = sum(satir["durum"] not in BITTI for satir in satirlar)
    baska_form = sum(satir["durum"] == BASKA_FORM for satir in satirlar)
    eksikler = eksik_ogrenciler(satirlar, liste)

    # Excel satırları sınıf listesinin sırasıyla; öğrencisi belli olmayanlar ve kâğıdı olmayanlar sonda
    sira = {ogrenci["no"]: i for i, ogrenci in enumerate(liste)}
    tablo = sorted(satirlar, key=lambda satir: sira.get(satir["ogrenci_no"], len(sira))) + eksikler
    excel = dosyalar.excel_yap(tablo, len(sinav["en_yuksek"]))

    sol, sag = st.columns([3, 1], vertical_alignment="center")
    kalan = f"{bekleyen} kontrol bekliyor" if bekleyen else "hepsi tamam"
    sol.header(f"{len(satirlar)} kâğıt okundu, {kalan}")
    sag.download_button("Excel'i indir", excel, f"{dosya_adi(sinav['ad'])} notlar.xlsx", on_click="ignore",
                        type="secondary" if bekleyen else "primary", width="stretch")
    st.caption(("Kontrol bekleyenlerin toplamı Excel'de boş kalır. " if bekleyen else "")
               + "Sayfayı kapatmadan önce Excel'i indir, yoksa kontrol ettiklerin silinir.")
    if baska_form:
        st.warning(f"{baska_form} kâğıttaki form bu sınava ait değil. Doğru sınavı seçtiğinden emin ol.")
    if eksikler:
        with st.expander(f"Listede olup kâğıdı bulunmayan {len(eksikler)} öğrenci"):
            st.markdown("\n".join(f"- {duz_yazi(kisi(satir))}" for satir in eksikler))


# --- Kontrol: tek kâğıt ---

def kontrol_karti(kagit: dict, satir: dict, sinav: dict, liste: list, onaylananlar: dict, kagitlar: list,
                  bekleyen: int) -> None:
    """Öğretmenin baktığı kâğıt: kâğıttan kesilmiş kutular ve altlarında okunan değerler."""
    kimlik = kagit["kimlik"]
    duzeltiliyor = st.session_state.get("acik") == kimlik
    with st.container(border=True):
        st.subheader(duz_yazi(kagit["dosya"]))
        if satir["nedenler"]:
            st.markdown("\n".join(f"- {duz_yazi(neden)}" for neden in satir["nedenler"]))

        karar = None
        if satir["durum"] != BASKA_FORM:
            if "fotograf" in kagit["resimler"]:
                st.image(kagit["resimler"]["fotograf"], width=620)
            if satir["durum"] == YENIDEN_CEK:
                st.markdown("Yeni bir fotoğraf yükleyip bunu çıkar ya da puanları kâğıda bakarak buraya yaz.")
            no, listeden = ogrenci_sor(kagit, satir, liste)
            puanlar, yazilan_toplam = puanlari_sor(kagit, satir, sinav["en_yuksek"])
            karar = {"ogrenci_no": no, "puanlar": puanlar, "yazilan_toplam": yazilan_toplam}
            toplami_goster(karar)
            hane_sayisi = None if listeden else sinav["hane_sayisi"]

        with st.container(horizontal=True):
            if karar and onay_dugmesi(kimlik, karar):
                hatalar = karari_kontrol_et(karar, sinav["en_yuksek"], hane_sayisi, onaylananlar)
                if not hatalar:
                    kagit["karar"] = karar
                    karti_kapat()
            else:
                hatalar = []
            if duzeltiliyor and st.button("Vazgeç", key=f"vazgec_{kimlik}"):
                karti_kapat()
            if not duzeltiliyor and bekleyen > 1 and st.button("Sonra bak", key=f"sonra_{kimlik}"):
                ertelenen = st.session_state.ertelenen
                st.session_state.ertelenen = [k for k in ertelenen if k != kimlik] + [kimlik]
                karti_kapat()
            if st.button("Fotoğrafı çıkar", key=f"cikar_{kimlik}"):
                kagitlar.remove(kagit)
                karti_kapat()
        if hatalar:
            st.error("\n".join(f"- {duz_yazi(hata)}" for hata in hatalar))


def karti_kapat() -> None:
    st.session_state.acik = None
    st.rerun()


def ogrenci_sor(kagit: dict, satir: dict, liste: list) -> tuple:
    """Öğrenci numarasını sorar. Numarayı ve listeden seçilip seçilmediğini döndürür."""
    kimlik = kagit["kimlik"]
    if "numara" in kagit["resimler"]:
        resim, secim = st.columns([3, 2], vertical_alignment="center")
        resim.image(kagit["resimler"]["numara"], width="stretch")
    else:
        secim, _ = st.columns([2, 3])
    with secim:
        if liste:
            adlar = {ogrenci["no"]: f"{ogrenci['no']}  {ogrenci['ad']}" for ogrenci in liste}
            # En olası öğrenci listenin başında durur, ama kesin değilse seçili gelmez
            numaralar = sorted(adlar, key=lambda no: no != satir["oneri"]) + [LISTEDE_YOK]
            hazir = satir["ogrenci_no"] if satir["ogrenci_no"] in adlar else LISTEDE_YOK if satir["ogrenci_no"] else None
            secilen = st.selectbox("Öğrenci", numaralar, numaralar.index(hazir) if hazir else None, key=f"ogrenci_{kimlik}",
                                   format_func=lambda no: adlar.get(no, "Listede yok, numarasını yazacağım"),
                                   placeholder="Numaraya bakıp öğrenciyi seç")
            if secilen != LISTEDE_YOK:
                return secilen, True
        no = st.text_input("Öğrenci no", satir["ogrenci_no"] or okunan_numara(kagit["okuma"]), key=f"numara_{kimlik}")
        return no.strip(), False


def okunan_numara(okuma: dict) -> str:
    """Okunan haneler; okunamayan hanenin yerinde "?" durur."""
    if "kutular" not in okuma or all(kutu["deger"] is None for kutu in okuma["kutular"]["numara"]):
        return ""
    return "".join("?" if kutu["deger"] is None else str(kutu["deger"]) for kutu in okuma["kutular"]["numara"])


def puanlari_sor(kagit: dict, satir: dict, en_yuksek: list) -> tuple:
    """Her puanı, kâğıttan kesilmiş kutusunun hemen altında sorar. Puanları ve yazılan toplamı döndürür."""
    kimlik = kagit["kimlik"]
    basliklar = [f"Soru {i + 1}" for i in range(len(en_yuksek))] + ["Toplam"]
    resimler = kagit["resimler"].get("kutular")
    # Sütunların genişliği kâğıttaki kutularla aynı oranda; sondaki boşluk satırı formun genişliğine tamamlar
    yerler = form.kutu_yerleri(len(en_yuksek))
    genislikler = [kutu[2] + 8 for kutu in [*yerler["puan"], yerler["toplam"]]]
    bosluk = form.EN - sum(genislikler) - 200

    if resimler:
        st.markdown("Yanlış okunan sayıyı kutuya tıklayıp düzelt.")
    degerler = []
    with st.container(key=f"puanlar_{kimlik}"):
        sutunlar = st.columns(genislikler + ([bosluk] if bosluk > 60 else []), gap="xsmall", wrap=False)
        for i, (sutun, baslik, deger) in enumerate(zip(sutunlar, basliklar, satir["puanlar"] + [satir["yazilan_toplam"]])):
            if resimler:
                sutun.image(resimler[i], width="stretch")
            # Okunan değeri buradan veriyoruz: number_input'a verseydik, silinen kutuya kendiliğinden geri gelirdi
            anahtar = f"puan_{kimlik}_{i}"
            st.session_state.setdefault(anahtar, deger)
            degerler.append(sutun.number_input(baslik, 0, None, None, step=1, key=anahtar,
                                               label_visibility="collapsed" if resimler else "visible"))
    return degerler[:-1], degerler[-1]


def toplami_goster(karar: dict) -> None:
    """Kutulardaki sayıların toplamı; öğretmen bir puanı değiştirince bu satır da değişir."""
    puanlar, yazilan = karar["puanlar"], karar["yazilan_toplam"]
    if None in puanlar:
        return
    satir = f"{' + '.join(map(str, puanlar))} = **{sum(puanlar)}**"
    if yazilan is None:
        st.markdown(satir)
    elif yazilan == sum(puanlar):
        st.markdown(f"{satir}, kâğıttaki toplamla aynı.")
    else:
        st.markdown(f"{satir}, kâğıtta **{yazilan}** yazıyor. Sayılar kâğıttakiyle aynı mı? Değilse doğrusunu yaz.")


def onay_dugmesi(kimlik: str, karar: dict) -> bool:
    """Onay düğmesini çizer. Düğmeye basıldıysa True döndürür.

    Düğmenin adı (key) toplamları da içerir. Öğretmen bir puanı değiştirip hemen düğmeye basarsa toplam
    değişmiş, düğme de başka bir düğme olmuştur: basış sayılmaz, yeni toplamı görüp bir daha basması gerekir."""
    toplam = None if None in karar["puanlar"] else sum(karar["puanlar"])
    yazilan = karar["yazilan_toplam"]
    ad = f"onayla_{kimlik}_{toplam}_{yazilan}"
    if None in (toplam, yazilan) or toplam == yazilan:
        return st.button("Onayla", type="primary", key=ad)
    # Toplam tutmuyor: program yanlış okumuş olabilir. Düğme öne çıkmasın, öğretmen önce sayılara baksın.
    return st.button(f"Kâğıtta da böyle yazıyor, toplamı {toplam} olarak kaydet", key=ad)


# --- Geçen kâğıtlar ---

def gecenleri_goster(gecenler: list) -> None:
    """Geçen kâğıtlar da görüntüleriyle durur: öğretmen isterse göz atar, isterse düzeltir."""
    st.subheader(f"Tamam olanlar ({len(gecenler)})")
    for kagit, satir in gecenler:
        resim, bilgi, dugme = st.columns([5, 4, 1], vertical_alignment="center")
        for ad in ("serit", "fotograf"):
            if ad in kagit["resimler"]:
                resim.image(kagit["resimler"][ad], width="stretch")
        toplama = " + ".join(str(puan) for puan in satir["puanlar"])
        bilgi.markdown(f"**{duz_yazi(kisi(satir))}**  \n{toplama} = **{satir['hesaplanan_toplam']}**")
        ek = duz_yazi(satir["dosya"]) + ("" if satir["durum"] == TAMAM else f", {durum_yazisi(satir)}")
        bilgi.caption(ek)
        if dugme.button("Düzelt", key=f"duzelt_{kagit['kimlik']}"):
            st.session_state.acik = kagit["kimlik"]
            st.rerun()


# --- Görüntüler ---

def kagit_resimleri(okuma: dict) -> dict:
    """Ekranda gösterilecek kesitler: numara satırı, puan kutuları ve hepsinin olduğu şerit."""
    temiz = oku.isigi_esitle(okuma["form"])  # karanlık ya da gölgeli fotoğrafta da kâğıt beyaz görünsün
    sayfa = Image.fromarray(temiz).convert("RGB")
    kutular = okuma["kutular"]
    puan_satiri = kutular["puan"] + [kutular["toplam"]]

    for kutu in kutular["numara"] + puan_satiri:
        if any(p.max() < DUSUK_GUVEN for p in kutu["olasiliklar"]):
            fosforla(sayfa, kutu["yer"])
    for sira in okuma["supheli_kutular"]:
        daire_ciz(sayfa, puan_satiri[sira]["yer"])

    def kes(sol, ust, sag, alt):
        return jpeg(np.array(sayfa.crop((max(0, sol), max(0, ust), min(form.EN, sag), min(form.BOY, alt)))))

    son_x, son_y, son_en, son_boy = kutular["numara"][-1]["yer"]
    toplam_x, toplam_y, toplam_en, toplam_boy = kutular["toplam"]["yer"]
    return {"numara": kes(100, son_y - 14, son_x + son_en + 14, son_y + son_boy + 14),
            # 52 piksel yukarıdan kesiyoruz: kutunun başlığı da ("Soru 1 /20") görünsün
            "kutular": [kes(x - 4, y - 58, x + en + 4, y + boy + 6) for x, y, en, boy in (k["yer"] for k in puan_satiri)],
            "serit": kes(100, son_y - 14, max(son_x + son_en, toplam_x + toplam_en) + 14, toplam_y + toplam_boy + 14)}


def fosforla(sayfa: Image.Image, yer: tuple) -> None:
    """Kutuyu fosforlu kalemle boyar: kâğıt sarı olur, yazı koyu kalır."""
    x, y, en, boy = yer
    alan = (x, y, x + en, y + boy)
    kesit = np.array(sayfa.crop(alan)).astype(np.float32) * (np.array(FOSFORLU_KALEM) / 255)
    sayfa.paste(Image.fromarray(kesit.astype(np.uint8)), alan)


def daire_ciz(sayfa: Image.Image, yer: tuple) -> None:
    """Kutunun içini, öğretmenin yaptığı gibi kırmızı kalemle daire içine alır."""
    x, y, en, boy = yer
    # Elle çizilmiş gibi: daire kapanırken başladığı yeri biraz geçer ve hafifçe içeri kayar
    aci = np.linspace(-2.2, 2 * np.pi - 1.8, 90)
    kuculme = np.linspace(1, 0.93, 90)
    noktalar = np.stack([x + en / 2 + (en / 2 - 9) * kuculme * np.cos(aci),
                         y + boy / 2 + (boy / 2 - 8) * kuculme * np.sin(aci)], axis=1)
    ImageDraw.Draw(sayfa).line([tuple(nokta) for nokta in noktalar], fill=KIRMIZI_KALEM, width=5, joint="curve")


def jpeg(goruntu: np.ndarray) -> bytes:
    dosya = io.BytesIO()
    Image.fromarray(goruntu).save(dosya, format="JPEG", quality=88)
    return dosya.getvalue()


# --- Yazılar ---

def kisi(satir: dict) -> str:
    return f"{satir['ogrenci_no']} {satir['ad']}".strip()


def duz_yazi(metin: str) -> str:
    """Dosya ve öğrenci adındaki _ * [ gibi işaretler Streamlit'te biçim (kalın, eğik) sayılmasın."""
    return re.sub(r"([\\`*_\[\]$~<])", r"\\\1", metin)


def dosya_adi(metin: str) -> str:
    """Dosya adında olamayacak işaretleri çıkarır."""
    return re.sub(r'[\\/:*?"<>|]+', "-", metin)


ekran()
