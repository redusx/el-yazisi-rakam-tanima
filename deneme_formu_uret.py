# Deneme formu üretici
#
# Programı gerçek el yazısıyla denemek için yazdırılacak 5 formluk bir PDF ve bu formlara
# yazılacak doğru değerleri içeren bir CSV dosyası üretir. Bütün numara ve puanlar uydurmadır.
#
# Kullanım:  python deneme_formu_uret.py

import csv
import os

import numpy as np
from PIL import Image, ImageDraw

import form

KLASOR = "./ornekler/formlar"

# 4. formda toplam bilerek yanlış: öğretmenin toplama hatasının yakalandığını görmek için (doğrusu 76)
FORMLAR = [
    {"kalem": "mavi", "ogrenci_no": "210706014", "en_yuksek": [20] * 5,
     "puanlar": [12, 18, 7, 20, 11], "yazilan_toplam": 68},
    {"kalem": "kırmızı", "ogrenci_no": "210706038", "en_yuksek": [20] * 5,
     "puanlar": [15, 9, 20, 16, 13], "yazilan_toplam": 73},
    {"kalem": "siyah", "ogrenci_no": "210706052", "en_yuksek": [20] * 5,
     "puanlar": [0, 14, 8, 17, 6], "yazilan_toplam": 45},
    {"kalem": "kırmızı", "ogrenci_no": "210706069", "en_yuksek": [20] * 5,
     "puanlar": [19, 20, 14, 5, 18], "yazilan_toplam": 67},
    {"kalem": "mavi", "ogrenci_no": "210706097", "en_yuksek": [10] * 10,
     "puanlar": [7, 10, 4, 8, 0, 9, 6, 3, 10, 5], "yazilan_toplam": 62},
]


def sayfa_ciz(sira: int, bilgi: dict) -> np.ndarray:
    """A4 sayfası: üstte boş form, altta bu forma yazılacak değerler ve yapılacaklar."""
    resim = Image.fromarray(form.a4_sayfasi(form.form_ciz(bilgi["en_yuksek"], len(bilgi["ogrenci_no"]))))
    kalem = ImageDraw.Draw(resim)

    def yaz(x, y, metin, boyut=36):
        kalem.text((x, y), metin, font=form.yazi_tipi(boyut), fill=30)

    yaz(150, 760, f"Deneme formu {sira} / {len(FORMLAR)}", 54)
    yaz(150, 870, f"Yukarıdaki kutulara {bilgi['kalem']} kalemle, her zamanki yazınla şunları yaz:")
    yaz(190, 950, f"Öğrenci no:  {bilgi['ogrenci_no']}")
    for i, puan in enumerate(bilgi["puanlar"]):
        yaz(190 + 420 * (i // 5), 1020 + 60 * (i % 5), f"Soru {i + 1}:  {puan}")
    not_metni = ""
    if sum(bilgi["puanlar"]) != bilgi["yazilan_toplam"]:
        not_metni = "   (bilerek yanlış, aynen böyle yaz)"
    yaz(190, 1330, f"Toplam:  {bilgi['yazilan_toplam']}{not_metni}")

    yaz(150, 1460, "Sonra:", 42)
    yaz(190, 1540, "1. Kâğıdı düz bir yere koy, telefonla yukarıdaki formu çek.")
    yaz(190, 1600, "2. Dört köşedeki siyah-beyaz işaretlerin hepsi fotoğrafta görünsün.")
    yaz(190, 1660, f"3. Fotoğrafı form_{sira}.jpg adıyla ornekler/formlar klasörüne koy.")
    return np.array(resim)


def uret(klasor=KLASOR) -> None:
    os.makedirs(klasor, exist_ok=True)
    form.pdf_kaydet([sayfa_ciz(sira, bilgi) for sira, bilgi in enumerate(FORMLAR, start=1)],
                    os.path.join(klasor, "deneme_formlari.pdf"))
    with open(os.path.join(klasor, "dogru_degerler.csv"), "w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya)
        yazici.writerow(["form", "ogrenci_no", "en_yuksek", "puanlar", "yazilan_toplam"])
        for sira, bilgi in enumerate(FORMLAR, start=1):
            yazici.writerow([f"form_{sira}", bilgi["ogrenci_no"], " ".join(map(str, bilgi["en_yuksek"])),
                             " ".join(map(str, bilgi["puanlar"])), bilgi["yazilan_toplam"]])


if __name__ == "__main__":
    uret()
    print(f"{len(FORMLAR)} deneme formu '{KLASOR}/deneme_formlari.pdf' dosyasına kaydedildi.")
