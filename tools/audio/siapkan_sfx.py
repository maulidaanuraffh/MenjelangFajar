# Menyiapkan efek suara - Menjelang Fajar (Tubes Komgraf 3D)
#
# Rekaman mentah dipotong bagian sunyinya, disamakan kerasnya, lalu disimpan sebagai OGG.
# Rekaman mentahnya tidak disimpan di repo, sumbernya dicatat di assets/audio/KREDIT_AUDIO.md.
# Memakai modul aud dan numpy bawaan Blender, jadi tidak perlu memasang program lain:
#   blender --background --python tools/audio/siapkan_sfx.py -- <folder rekaman mentah>

import aud
import numpy as np
import os
import sys

LAJU = 44100
KELUAR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "audio", "sfx"))

# hasil: (rekaman, mulai detik, sampai detik, keras rata-rata dB)
POTONGAN = {
    "pintu_buka": ("477787__astounded__pintu-terbuka.mp3", 0.92, 2.25, -20),
    "pintu_terkunci": ("477787__astounded__pintu-terkunci.mp3", 0.80, 2.10, -20),
    "laci_buka": ("667278__alegemaate__drawer-open.mp3", 0.35, 0.95, -19),
    "uang_sajen": ("735168__irolan__item-pickup-chime(sajen).wav", 0.0, 1.95, -21),
    "ketuk_lemari": ("lv2pocong_553297_sukondi_knock-on-doorwood.wav", 0.28, 1.00, -17),
    "kait_jendela": ("lv3Jendela_564390__valentinpetiteau__latch-door-close-metal.mp3", 0.0, 1.15, -21),
    "kokok_ayam": ("391313__cabled_mess__rooster-crowing_27112016-processed.wav", 0.0, 2.25, -17),
    "dengkuran": ("739758__dmsoler__man-snoring.mp3", 0.55, 10.35, -22),
}
JANGKRIK = ("244764__plymrphx__bali-night-insects-geckos-frogs3.wav", 1.9, 14.1, 1.2, -24)
RUMPUT = ("764531__chloepieterse__footsteps-on-grass.wav", 5, 0.34, -22)


def baca(folder, nama):
    suara = aud.Sound(os.path.join(folder, nama)).resample(LAJU, True)
    data = suara.data()
    return data.mean(axis=1) if data.ndim > 1 else data


def saring_rendah(x, batas):
    """Buang gemuruh di bawah batas frekuensi."""
    f = np.fft.rfft(x)
    hz = np.fft.rfftfreq(len(x), 1 / LAJU)
    f *= 1 / (1 + (batas / np.maximum(hz, 1e-3)) ** 6)
    return np.fft.irfft(f, len(x))


def samakan(x, target):
    """Keras rata-rata dihitung dari bagian yang berbunyi saja, dengan puncak dibatasi -1 dB."""
    n = int(LAJU * 0.02)
    e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-12)
    berbunyi = e[e > e.max() * 10 ** (-25 / 20)]
    x = x * 10 ** (target / 20) / np.sqrt((berbunyi ** 2).mean())
    puncak = 10 ** (-1 / 20)
    lutut = 0.6 * puncak  # puncak yang tajam dilunakkan supaya tidak pecah
    besar = np.abs(x) > lutut
    x[besar] = np.sign(x[besar]) * (lutut + (puncak - lutut) * np.tanh((np.abs(x[besar]) - lutut) / (puncak - lutut)))
    return x


def pudar(x, masuk=0.004, keluar=0.05):
    a, b = int(LAJU * masuk), int(LAJU * keluar)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


def simpan(nama, x):
    suara = aud.Sound.buffer(x.astype(np.float32).reshape(-1, 1), LAJU)
    suara.write(os.path.join(KELUAR, nama + ".ogg"), LAJU, 1, aud.FORMAT_S16, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 128000)
    print("SFX %-18s %.2f dtk  rata %.1f dB  puncak %.1f dB" % (
        nama, len(x) / LAJU, 20 * np.log10(np.sqrt((x ** 2).mean())), 20 * np.log10(np.abs(x).max())))


def buat(folder):
    os.makedirs(KELUAR, exist_ok=True)
    for nama, (berkas, mulai, sampai, target) in POTONGAN.items():
        x = saring_rendah(baca(folder, berkas), 45)[int(mulai * LAJU):int(sampai * LAJU)]
        simpan(nama, pudar(samakan(x, target)))

    # Jangkrik: ujung akhir dilebur ke awal supaya pengulangannya tidak terdengar.
    berkas, mulai, sampai, lebur, target = JANGKRIK
    x = saring_rendah(baca(folder, berkas), 90)[int(mulai * LAJU):int(sampai * LAJU)]
    n = int(lebur * LAJU)
    t = np.linspace(0, np.pi / 2, n)
    x[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    simpan("jangkrik", samakan(x[:-n], target))

    # Langkah rumput: ambil langkah yang paling jelas dari rekaman panjang.
    berkas, jumlah, lama, target = RUMPUT
    x = saring_rendah(baca(folder, berkas), 220)
    n = int(LAJU * 0.02)
    e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    e = np.convolve(e, np.ones(4) / 4, "same")
    pilihan = []
    for i in np.argsort(-e):
        if 5 < i < len(e) - 25 and all(abs(i - j) > 25 for j in pilihan):
            pilihan.append(i)
        if len(pilihan) == jumlah:
            break
    for k, i in enumerate(sorted(pilihan), 1):
        a = max(0, i * n - int(0.07 * LAJU))
        simpan("langkah_rumput_%d" % k, pudar(samakan(x[a:a + int(lama * LAJU)].copy(), target), 0.03, 0.14))
        print("   menonjol %.1f dB di atas rekaman" % (20 * np.log10(e[i] / np.median(e))))


if __name__ == "__main__":
    buat(sys.argv[sys.argv.index("--") + 1])
