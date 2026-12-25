# Tekstur antarmuka bergaya "surat utang" - Menjelang Fajar (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Membuat empat gambar kecil yang direntangkan Godot sebagai StyleBoxTexture:
# sudutnya tetap, sedangkan sisi dan tengahnya diulang. Karena itu serat dan
# tepi sobeknya dibuat berulang tepat sepanjang bagian tengah.
#
# Cara pakai: python tools/ui/buat_tekstur_ui.py   (tidak perlu pustaka lain)

import math
import os
import random
import struct
import zlib

KELUAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "ui")
KERTAS = (0.90, 0.81, 0.62)
TINTA = (0.20, 0.12, 0.08)
KAYU = (0.27, 0.145, 0.065)
EMAS = (0.80, 0.60, 0.25)
MERAH = (0.66, 0.11, 0.08)


def halus(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def campur(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


class Derau:
    """Derau halus -1..1 yang berulang setiap `px` x `py` piksel."""

    def __init__(self, benih, px, py, sel_x, sel_y):
        acak = random.Random(benih)
        self.nx, self.ny = max(1, round(px / sel_x)), max(1, round(py / sel_y))
        self.sx, self.sy = px / self.nx, py / self.ny
        self.v = [[acak.uniform(-1, 1) for _ in range(self.nx)] for _ in range(self.ny)]

    def __call__(self, x, y=0.0):
        gx, gy = x / self.sx, y / self.sy
        ix, iy = math.floor(gx), math.floor(gy)
        tx, ty = halus(0, 1, gx - ix), halus(0, 1, gy - iy)

        def di(i, j):
            return self.v[j % self.ny][i % self.nx]
        atas = di(ix, iy) + (di(ix + 1, iy) - di(ix, iy)) * tx
        bawah = di(ix, iy + 1) + (di(ix + 1, iy + 1) - di(ix, iy + 1)) * tx
        return atas + (bawah - atas) * ty


def simpan(nama, lebar, tinggi, warna):
    baris = bytearray()
    for y in range(tinggi):
        baris.append(0)
        for x in range(lebar):
            baris += bytes(max(0, min(255, round(k * 255))) for k in warna(x + 0.5, y + 0.5))

    def potong(jenis, isi):
        return struct.pack(">I", len(isi)) + jenis + isi + struct.pack(">I", zlib.crc32(jenis + isi))
    png = b"\x89PNG\r\n\x1a\n" + potong(b"IHDR", struct.pack(">2I5B", lebar, tinggi, 8, 6, 0, 0, 0))
    png += potong(b"IDAT", zlib.compress(bytes(baris), 9)) + potong(b"IEND", b"")
    with open(os.path.join(KELUAR, nama), "wb") as f:
        f.write(png)
    print(nama, lebar, "x", tinggi)


def lembar(lebar, tinggi, margin, benih, sobek, garis):
    """Kertas tua: tepi sobek, serat, noda di pinggir, dan garis tinta."""
    px, py = lebar - 2 * margin, tinggi - 2 * margin
    tepi_x, tepi_y = Derau(benih, px, 1, 7, 1), Derau(benih + 1, py, 1, 7, 1)
    serat, noda = Derau(benih + 2, px, py, 2, 2), Derau(benih + 3, px, py, 26, 26)
    pudar = Derau(benih + 4, px, py, 5, 5)

    def warna(x, y):
        tegak = min(y - sobek * (1 + tepi_x(x)), tinggi - y - sobek * (1 + tepi_x(x + 40)))
        datar = min(x - sobek * (1 + tepi_y(y)), lebar - x - sobek * (1 + tepi_y(y + 40)))
        d = min(tegak, datar)
        w = tuple(k + 0.022 * serat(x, y) + 0.028 * noda(x, y) for k in KERTAS)
        w = campur((0.60, 0.42, 0.24), w, 0.35 + 0.65 * halus(-1, 11, d))
        lurus = min(x, y, lebar - x, tinggi - y)
        for jarak, tebal, kuat in garis:
            isi = 1 - halus(tebal / 2 - 0.4, tebal / 2 + 0.6, abs(lurus - jarak))
            w = campur(w, TINTA, isi * kuat * (0.86 + 0.14 * pudar(x, y)))
        return (*w, halus(-0.6, 0.8, d))
    return warna


def bingkai(lebar, tinggi, margin, tebal):
    """Bingkai kayu jati berpaku kuningan, dengan kertas di tengahnya."""
    isi = lembar(lebar, tinggi, margin, 30, 0.0, [(tebal + 9, 2.0, 0.75), (tebal + 13, 1.0, 0.55)])
    px, py = lebar - 2 * margin, tinggi - 2 * margin
    urat_x, urat_y = Derau(41, px, 64, 34, 2.2), Derau(42, 64, py, 2.2, 34)

    def warna(x, y):
        dx, dy = min(x, lebar - x), min(y, tinggi - y)
        d = min(dx, dy)
        if d >= tebal:
            w = isi(x, y)[:3]
            return (*campur(campur(w, TINTA, 0.55), w, halus(0, 7, d - tebal)), 1.0)   # bayangan bingkai
        urat = urat_x(x, y) if dy < dx else urat_y(x, y)
        w = tuple(k * (1 + 0.30 * urat) for k in KAYU)
        w = campur(w, (0.52, 0.31, 0.15), 0.55 * (1 - halus(1.0, 3.0, abs(d - 4))))     # pinggiran terang
        w = campur(w, (0.08, 0.04, 0.02), 0.8 * (1 - halus(0.3, 1.6, abs(dx - dy) / 1.4)))   # sambungan sudut
        w = campur(w, (0.06, 0.03, 0.015), 0.85 * (1 - halus(0, 2.2, min(d, tebal - d))))
        r = math.hypot(dx - tebal / 2, dy - tebal / 2)
        cahaya = 1.15 - 0.09 * (math.hypot(dx - tebal / 2 + 1.5, dy - tebal / 2 + 1.5))
        w = campur(tuple(k * cahaya for k in EMAS), w, halus(4.6, 5.8, r))
        return (*w, halus(0, 1, d))
    return warna


def stempel(lebar, tinggi, margin):
    """Kotak cap tinta merah yang tidak rata, tengahnya kosong."""
    px, py = lebar - 2 * margin, tinggi - 2 * margin
    kasar, besar = Derau(51, px, py, 1.8, 1.8), Derau(52, px, py, 9, 9)

    def warna(x, y):
        d = min(x, y, lebar - x, tinggi - y)
        a = max(1 - halus(1.3, 2.3, abs(d - 3.5)), 0.85 * (1 - halus(0.4, 1.4, abs(d - 8.5))))
        return (*MERAH, a * halus(-0.95, -0.25, kasar(x, y) * 0.6 + besar(x, y) * 0.5))
    return warna


if __name__ == "__main__":
    os.makedirs(KELUAR, exist_ok=True)
    simpan("kertas.png", 192, 192, lembar(192, 192, 28, 1, 1.7, [(9, 1.6, 0.6)]))
    simpan("tombol.png", 192, 72, lembar(192, 72, 20, 11, 0.9, [(6, 1.8, 0.8), (9.5, 0.9, 0.55)]))
    simpan("bingkai.png", 256, 256, bingkai(256, 256, 48, 20))
    simpan("stempel.png", 128, 80, stempel(128, 80, 16))
