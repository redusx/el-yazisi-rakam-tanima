# Dosya işleri: sınav tanımı, sınıf listesi ve Excel
#
# Diske yalnızca sınav tanımı yazılır (adı, soru puanları, hane sayısı); içinde öğrenci bilgisi yoktur.
# Sınıf listesi bellekte okunur, Excel bellekte hazırlanır. İkisi de öğretmenin bilgisayarına yazılmaz,
# Excel'i öğretmen kendisi indirir.

import csv
import datetime
import io
import json
import os

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from ogrenci import BITTI, KAGIT_YOK, TOPLAMA_HATASI, durum_yazisi

PROJE_KLASORU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SINAV_KLASORU = os.path.join(PROJE_KLASORU, "sinavlar")


class DosyaHatasi(Exception):
    """Dosya okunamadı ya da kaydedilemedi. Mesajı, öğretmene ne yapması gerektiğini söyler."""


# --- Sınav tanımı ---

def sinavlari_oku(klasor=SINAV_KLASORU) -> list:
    """Kayıtlı sınavları okur, en yeni sınav başta. Bozuk dosyayı atlar."""
    sinavlar = []
    for dosya in sorted(os.listdir(klasor), reverse=True) if os.path.isdir(klasor) else []:
        try:
            with open(os.path.join(klasor, dosya), encoding="utf-8") as acik:
                bilgi = json.load(acik)
            sinavlar.append({"ad": bilgi["ad"], "en_yuksek": bilgi["en_yuksek"],
                             "hane_sayisi": bilgi["hane_sayisi"], "dosya": dosya})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sinavlar


def sinav_kaydet(ad: str, en_yuksek: list, hane_sayisi: int, klasor=SINAV_KLASORU) -> dict:
    ad = ad.strip()
    if not ad:
        raise DosyaHatasi("Sınava bir ad yaz.")
    if ad.casefold() in [sinav["ad"].casefold() for sinav in sinavlari_oku(klasor)]:
        raise DosyaHatasi(f"“{ad}” adında bir sınav var. Başka bir ad yaz.")

    # Dosya adı olarak kayıt anını kullanıyoruz: sınav adında "/" gibi, dosya adında olamayan işaretler
    # bulunabilir. Böylece ada göre sıralamak, tarihe göre sıralamak demektir.
    dosya = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f.json")
    sinav = {"ad": ad, "en_yuksek": list(en_yuksek), "hane_sayisi": hane_sayisi}
    os.makedirs(klasor, exist_ok=True)
    with open(os.path.join(klasor, dosya), "w", encoding="utf-8") as acik:
        json.dump(sinav, acik, ensure_ascii=False, indent=2)
    return {**sinav, "dosya": dosya}


def sinav_sil(sinav: dict, klasor=SINAV_KLASORU) -> None:
    os.remove(os.path.join(klasor, sinav["dosya"]))


# --- Sınıf listesi ---

def sinif_listesi_oku(dosya_adi: str, veri: bytes, hane_sayisi: int) -> tuple:
    """Excel ya da CSV'den sınıf listesini okur. İlk sütun numara, ikinci sütun ad soyad.

    Listeyi ([{"no", "ad"}, ...]) ve öğretmenin bilmesi gereken uyarıları döndürür."""
    uzanti = os.path.splitext(dosya_adi)[1].lower()
    if uzanti == ".xlsx":
        satirlar = excel_satirlari(veri)
    elif uzanti == ".csv":
        satirlar = csv_satirlari(veri)
    else:
        raise DosyaHatasi("Sınıf listesi .xlsx ya da .csv dosyası olmalı. Excel'de Farklı Kaydet ile .xlsx seç.")

    liste, uyarilar, gorulen = [], [], {}
    for satir in satirlar:
        no, ad = (hucre_metni(hucre) for hucre in [*satir, None, None][:2])
        if not (no.isascii() and no.isdigit()):
            if liste and (no or ad):  # ilk öğrenciden önceki satırlar başlıktır, onları bildirmiyoruz
                uyarilar.append(f"Numarası okunamayan satır atlandı: {f'{no} {ad}'.strip()}")
        elif no in gorulen:
            uyarilar.append(f"{no} listede birden fazla kez var, ilki alındı: {gorulen[no]}")
        else:
            gorulen[no] = ad
            liste.append({"no": no, "ad": ad})

    if not liste:
        raise DosyaHatasi("Listede öğrenci bulunamadı. İlk sütun öğrenci numarası, ikinci sütun ad soyad olmalı.")
    farkli = [ogrenci for ogrenci in liste if len(ogrenci["no"]) != hane_sayisi]
    if len(farkli) == len(liste):
        raise DosyaHatasi(f"Listedeki numaraların hiçbiri {hane_sayisi} haneli değil. "
                          "İlk sütun öğrenci numarası, ikinci sütun ad soyad olmalı.")
    for ogrenci in farkli:
        kim = f"{ogrenci['no']} {ogrenci['ad']}".strip()
        uyarilar.append(f"{hane_sayisi} haneli olmayan numara: {kim}. "
                        "Kâğıdı kendiliğinden eşleşmez, elle seçmen gerekir.")
    return liste, uyarilar


def excel_satirlari(veri: bytes) -> list:
    try:
        kitap = openpyxl.load_workbook(io.BytesIO(veri), read_only=True, data_only=True)
        return list(kitap.worksheets[0].iter_rows(values_only=True))
    except Exception as hata:  # openpyxl bozuk dosyada birçok farklı hata türü veriyor
        raise DosyaHatasi("Liste açılamadı. Dosyayı Excel'de açıp Farklı Kaydet ile .xlsx olarak kaydet.") from hata


def csv_satirlari(veri: bytes) -> list:
    try:
        metin = veri.decode("utf-8-sig")
    except UnicodeDecodeError:
        metin = veri.decode("cp1254", errors="replace")  # Türkçe Windows'ta Excel'in kaydettiği CSV
    ayirici = max(";\t,", key=metin.count)  # en çok geçen işaret sütunları ayırıyordur
    return list(csv.reader(io.StringIO(metin, newline=""), delimiter=ayirici))


def hucre_metni(hucre) -> str:
    """Excel numarayı sayı olarak da saklayabilir: 210706014.0 -> "210706014" """
    if isinstance(hucre, float) and hucre.is_integer():
        hucre = int(hucre)
    return "" if hucre is None else " ".join(str(hucre).split())


# --- Excel ---

def excel_yap(satirlar: list, soru_sayisi: int) -> bytes:
    """Not listesini Excel dosyası olarak hazırlar.

    Kontrol edilmemiş kâğıtta hesaplanan toplam boş bırakılır: yanlış olabilecek bir not, farkında
    olmadan not sistemine kopyalanamasın."""
    kitap = openpyxl.Workbook()
    sayfa = kitap.active
    sayfa.title = "Notlar"
    sayfa.append(["Öğrenci no", "Ad soyad", *[f"S{i + 1}" for i in range(soru_sayisi)],
                  "Hesaplanan toplam", "Kâğıttaki toplam", "Durum", "Fotoğraf"])

    for satir in satirlar:
        bitti = satir["durum"] in BITTI
        puanlar = satir["puanlar"] or [None] * soru_sayisi
        sayfa.append([satir["ogrenci_no"], satir["ad"] or None, *puanlar,
                      satir["hesaplanan_toplam"] if bitti else None, satir["yazilan_toplam"],
                      durum_yazisi(satir), satir["dosya"] or None])

        sira = sayfa[sayfa.max_row]
        for hucre in (sira[0], sira[1], sira[-2], sira[-1]):
            if hucre.value is not None:
                hucre.data_type = "s"  # yazı: baştaki sıfır kaybolmaz, "=" ile başlayan ad formül olmaz
        if satir["durum"] == KAGIT_YOK:
            boya(sira, "EEEEEE")
        elif not bitti:
            boya(sira, "FFF2B3")       # sarı: öğretmenin bakması gereken kâğıt
        elif satir["durum"] == TOPLAMA_HATASI:
            sira[-2].font = Font(color="C8102E", bold=True)

    for hucre in sayfa[1]:
        hucre.font = Font(bold=True)
        hucre.alignment = Alignment(wrap_text=True, vertical="center")
    genislikler = [14, 28, *[6] * soru_sayisi, 12, 12, 48, 22]
    for sutun, genislik in zip(sayfa.columns, genislikler, strict=True):
        sayfa.column_dimensions[sutun[0].column_letter].width = genislik
    sayfa.freeze_panes = "C2"  # aşağı ve sağa kaydırınca başlık ile ad soyad yerinde kalır

    dosya = io.BytesIO()
    kitap.save(dosya)
    return dosya.getvalue()


def boya(hucreler, renk: str) -> None:
    for hucre in hucreler:
        hucre.fill = PatternFill("solid", fgColor=renk)
