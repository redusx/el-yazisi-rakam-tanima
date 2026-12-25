# on_isleme.py testleri
#
# Bütün testleri çalıştırmak için proje klasöründe:  pytest

import glob
import os

import cv2
import numpy as np
from tensorflow import keras

from on_isleme import maskeyi_28x28_yap, rakami_hazirla

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def l_harfi():
    """Ağırlığı sol altta toplanmış bir şekil: kutusunun ortası ile ağırlık merkezi farklı yerde."""
    maske = np.zeros((120, 100), np.uint8)
    maske[20:100, 20:34] = 255   # dik çizgi
    maske[86:100, 20:80] = 255   # alttaki yatay çizgi
    return maske


def agirlik_merkezi(goruntu):
    m = cv2.moments(goruntu)
    return m["m10"] / m["m00"], m["m01"] / m["m00"]


def test_ortalama_agirlik_merkezini_mnistteki_yere_getirir():
    # MNIST'te ağırlık merkezi 14. piksel, en fazla yarım piksel oynuyor (60.000 görüntüden ölçüldü)
    x, y = agirlik_merkezi(maskeyi_28x28_yap(l_harfi(), ortala=True)["8_mnist_28x28"])
    assert abs(x - 14) <= 0.6
    assert abs(y - 14) <= 0.6


def test_ortalama_rakami_bozmaz_yalnizca_kaydirir():
    ortasiz = maskeyi_28x28_yap(l_harfi())["8_mnist_28x28"]
    ortali = maskeyi_28x28_yap(l_harfi(), ortala=True)["8_mnist_28x28"]
    assert not np.array_equal(ortasiz, ortali)
    assert sorted(ortasiz[ortasiz > 0]) == sorted(ortali[ortali > 0])


def test_ilk_asamanin_sonucu_degismedi():
    # 03_tahmin.ipynb'de yayımlanan sonuç: 10 gerçek fotoğrafın 9'u doğru
    model = keras.models.load_model(f"{KOK}/model/rakam_cnn.keras")
    fotograflar = [cv2.imread(yol, 0) for yol in sorted(glob.glob(f"{KOK}/ornekler/gercek/rakam_*.jpg"))]
    girdi = np.stack([rakami_hazirla(foto)["sonuc"] for foto in fotograflar])[..., np.newaxis]
    tahminler = model.predict(girdi, verbose=0).argmax(axis=1).tolist()
    assert tahminler == [0, 1, 2, 3, 6, 5, 6, 7, 8, 9]
