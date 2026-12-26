#!/bin/bash
# Puan okuyucuyu açar. Mac'te bu dosyaya çift tıklamak yeterli.
# İlk açılışta gereken paketleri bu klasördeki .ortam klasörüne kurar; sonraki açılışlarda internet gerekmez.

cd "$(dirname "$0")" || exit 1
export TF_CPP_MIN_LOG_LEVEL=2   # TensorFlow'un bilgi satırlarını gizle

dur() {
    echo
    echo "$1"
    read -r -p "Kapatmak için Enter'a bas. "
    exit 1
}

# Projenin conda ortamı bu bilgisayarda varsa yeniden kurulum yapmaya gerek yok
conda_ortami() {
    local klasor
    for klasor in "$HOME"/{miniforge3,miniconda3,anaconda3} /opt/{miniforge3,miniconda3,anaconda3}; do
        if "$klasor/envs/dgc_proje/bin/python" -c "
import importlib.util as i
raise SystemExit(not all(i.find_spec(p) for p in ('streamlit', 'openpyxl', 'tensorflow', 'cv2', 'PIL')))" 2>/dev/null; then
            echo "$klasor/envs/dgc_proje/bin/python"
            return
        fi
    done
}

# TensorFlow 2.22'nin Mac paketi: Apple işlemci ve Python 3.10 - 3.13
uygun_python() {
    local surum klasor
    for surum in 3.10 3.11 3.12 3.13; do
        for klasor in "" /opt/homebrew/bin/ "/Library/Frameworks/Python.framework/Versions/$surum/bin/" /usr/local/bin/; do
            if "${klasor}python$surum" -c "
import ensurepip, platform, venv
raise SystemExit(platform.system() == 'Darwin' and platform.machine() != 'arm64')" 2>/dev/null; then
                echo "${klasor}python$surum"
                return
            fi
        done
    done
}

# Kurulum yarım kaldıysa ya da requirements.txt değiştiyse bu dosya tutmaz, kurulum yeniden yapılır
kurulan=.ortam/kurulan.txt

if cmp -s requirements.txt "$kurulan"; then
    python=.ortam/bin/python
else
    python=$(conda_ortami)
fi

if [ -z "$python" ]; then
    kuran=$(uygun_python)
    [ -n "$kuran" ] || dur "Python bulunamadı. python.org adresinden Python 3.12'yi kur, sonra bu dosyayı yeniden aç.
(Apple işlemcili bir Mac gerekir: M1 ve sonrası.)"
    echo "İlk kurulum yapılıyor. İnternet gerekir ve birkaç dakika sürebilir, pencereyi kapatma."
    python=.ortam/bin/python
    "$kuran" -m venv --clear .ortam &&
        "$python" -m pip install --quiet --disable-pip-version-check -r requirements.txt &&
        cp requirements.txt "$kurulan" ||
        dur "Kurulum tamamlanamadı. İnternet bağlantını kontrol edip bu dosyayı yeniden aç."
fi

echo "Puan okuyucu tarayıcıda açılıyor. İşin bitince bu pencereyi kapat."
"$python" -m streamlit run arayuz/uygulama.py || dur "Araç açılamadı. Yukarıdaki hata satırlarına bak."
