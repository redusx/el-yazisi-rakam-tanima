# Kontrol: okunan sayılara güvenebilir miyiz?
#
# Bu dosyada görüntü yok, yalnızca sayılar var. Kural basit: emin değilsek öğretmene sorarız.

TAMAM = "Tamam"
KONTROL_ET = "Kontrol et"
YENIDEN_CEK = "Yeniden çek"
BASKA_FORM = "Başka form"


def puanlari_kontrol_et(puanlar, yazilan_toplam, en_yuksek):
    """Puanları toplar, kâğıtta yazan toplamla karşılaştırır.

    Boş kutu None'dır, 0 değildir: 0 öğretmenin verdiği puandır.
    Bulduğu sorunları ve şüpheli kutuların sırasını döndürür (en sondaki kutu toplamdır)."""
    nedenler, supheli_kutular = [], []
    for i, puan in enumerate(puanlar):
        if puan is None:
            nedenler.append(f"Soru {i + 1} kutusunda rakam yok")
            supheli_kutular.append(i)
        elif puan > en_yuksek[i]:
            nedenler.append(f"Soru {i + 1}: {puan} okundu, en yüksek puan {en_yuksek[i]}")
            supheli_kutular.append(i)

    if yazilan_toplam is None:
        nedenler.append("Toplam kutusunda rakam yok")
        supheli_kutular.append(len(puanlar))
    elif None not in puanlar and sum(puanlar) != yazilan_toplam:
        nedenler.append(f"Toplam tutmuyor: puanların toplamı {sum(puanlar)}, kâğıtta yazan {yazilan_toplam}")
        supheli_kutular.append(len(puanlar))
    return nedenler, supheli_kutular
