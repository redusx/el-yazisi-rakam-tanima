# Sentetik (yapay) test görüntüsü üretici
#
# Gerçek el yazısı fotoğrafları gelene kadar ön işleme adımlarını denemek için,
# "kağıda yazılmış rakam fotoğrafına" benzeyen yapay görüntüler üretir.
#
# Gerçek bir fotoğraftaki zorlukları taklit eder:
#   - Kağıt tam beyaz değildir ve üzerine düşen ışık her yerde aynı değildir (gölge)
#   - Fotoğrafta sensör gürültüsü vardır
#   - Kağıtta küçük lekeler / noktalar olabilir
#   - Rakam tam ortada ve düz durmayabilir
#
# Kullanım:  python yapay_ornek/sentetik_ornek_uret.py

import os

import cv2
import numpy as np

KLASOR = "./ornekler/sentetik"
YUKSEKLIK, GENISLIK = 400, 300

os.makedirs(KLASOR, exist_ok=True)
rng = np.random.default_rng(42)  # her çalıştırmada aynı görüntüler çıksın diye sabit tohum

for rakam in range(10):
    # 1) Açık gri bir "kağıt" (tam beyaz değil)
    kagit = np.full((YUKSEKLIK, GENISLIK), 225, dtype=np.float32)

    # 2) Köşeden köşeye koyulaşan gölge: ışık eşit dağılmıyor
    #    (sol üst aydınlık, sağ alt karanlık; yön her görüntüde biraz değişir)
    yy, xx = np.mgrid[0:YUKSEKLIK, 0:GENISLIK].astype(np.float32)
    egim = rng.uniform(0.3, 1.0)
    golge = (xx / GENISLIK + egim * yy / YUKSEKLIK) / (1 + egim)
    kagit = kagit - 150 * golge

    # 3) Rakamı ayrı bir siyah tuvale beyaz olarak çiz, sonra döndür
    tuval = np.zeros((YUKSEKLIK, GENISLIK), dtype=np.uint8)
    # El yazısına benzeyen "script" yazı tipi, kalem kalınlığında çizgi
    if rakam == 0:
        # Yazı tipindeki 0'ın ortasında eğik çizgi var (MNIST'te yok), elips çiziyoruz
        cv2.ellipse(tuval, (150, 200), (55, 85), 0, 0, 360, 255,
                    thickness=12, lineType=cv2.LINE_AA)
    else:
        cv2.putText(tuval, str(rakam), (60, 290), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX,
                    8, 255, thickness=12, lineType=cv2.LINE_AA)
    aci = rng.uniform(-12, 12)
    donme = cv2.getRotationMatrix2D((GENISLIK / 2, YUKSEKLIK / 2), aci, 1.0)
    tuval = cv2.warpAffine(tuval, donme, (GENISLIK, YUKSEKLIK))

    # 4) Mürekkebi kağıda uygula: mürekkep kağıttan ~110 birim daha koyu
    #    (sabit bir renk değil; gölgeli bölgede mürekkep de koyulaşır)
    murekkep_orani = tuval.astype(np.float32) / 255.0
    kagit = kagit - 110 * murekkep_orani

    # 5) Kağıtta rastgele küçük koyu lekeler
    for _ in range(25):
        y, x = rng.integers(0, YUKSEKLIK), rng.integers(0, GENISLIK)
        cv2.circle(kagit, (int(x), int(y)), int(rng.integers(1, 3)), float(kagit[y, x] - 100), -1)

    # 6) Fotoğraf gürültüsü
    kagit = kagit + rng.normal(0, 8, kagit.shape)

    goruntu = np.clip(kagit, 0, 255).astype(np.uint8)
    cv2.imwrite(f"{KLASOR}/rakam_{rakam}.png", goruntu)

print(f"10 sentetik görüntü '{KLASOR}' klasörüne kaydedildi.")
