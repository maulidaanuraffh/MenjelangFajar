# C-04 Sapu lidi - Menjelang Fajar (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# 205 batang lidi melengkung menyebar dari satu selongsong magenta dengan bibir
# gading. Dipakai di level 3 untuk menyapu tumpukan kacang hijau di depan panel
# lemari arsip.
#
# Cara pakai: Blender 3.6 atau 4.x > Scripting > Open sapu.py > Run Script.
# Hasil: assets/models/sapu.glb. Satuan meter, sapu berdiri, titik asal di lantai.

import bpy
import os
import random
from math import cos, sin, sqrt, tau

JUMLAH_LIDI = 205
LEBAR = 0.305        # lebar sebaran ujung bawah
TINGGI = 0.892       # tinggi total
PANGKAL_Z = 0.797    # tinggi pangkal lidi, di dalam selongsong
BIBIT = 35           # bibit acak tetap supaya bentuknya sama setiap dijalankan

# nama, warna sRGB, kekasaran
BAHAN = [
    ("Aren", "8A512C", 0.82),
    ("Kayu", "AF713E", 0.82),
    ("Madu", "C78C50", 0.82),
    ("Jerami", "DFAD70", 0.82),
    ("Magenta", "AC0956", 0.48),
    ("Gading", "F8E6CF", 0.82),
]
MAGENTA, GADING = 4, 5

# posisi sepanjang lidi (1 = ujung bawah, 0 = pangkal) dan skala tebalnya
PROFIL_LIDI = [(1, 0.14), (0.93, 0.41), (0.79, 0.64), (0.55, 0.83), (0.27, 0.96), (0, 1)]

# (tinggi, jari-jari) selongsong dan bibir penutupnya
SELONGSONG = [(0.796, 0.0224), (0.797, 0.023), (0.800, 0.023), (0.801, 0.0225),
              (0.873, 0.0216), (0.884, 0.0222), (0.886, 0.0217)]
BIBIR = [(0.885, 0.0215), (0.886, 0.0219), (0.889, 0.0216), (0.891, 0.0202), (0.892, 0.018)]


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def ke_linear(v):
    """Nilai warna sRGB 0-255 menjadi linear 0-1."""
    v /= 255
    return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92


def bahan(nama, heksa, kasar):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    warna = (*(ke_linear(v) for v in bytes.fromhex(heksa)), 1.0)
    masukan = m.node_tree.nodes.get("Principled BSDF").inputs
    masukan["Base Color"].default_value = warna
    masukan["Roughness"].default_value = kasar
    # nama masukan ini berbeda di Blender 3.6 dan 4.x
    kilap = "Specular IOR Level" if "Specular IOR Level" in masukan else "Specular"
    masukan[kilap].default_value = 0.18
    m.diffuse_color = warna
    return m


class Jala:
    """Penampung titik dan sisi untuk satu mesh gabungan."""

    def __init__(self):
        self.titik, self.sisi, self.bahan = [], [], []

    def tabung(self, cincin, segi, mat, putar=0.0):
        """Tabung bersegi `segi` melalui daftar cincin (x, y, z, jari-jari)."""
        awal = len(self.titik)
        for i, (x, y, z, r) in enumerate(cincin):
            mulai = len(self.titik)
            for j in range(segi):
                a = tau * j / segi + putar
                self.titik.append((x + r * cos(a), y + r * sin(a), z))
            if i:
                for j in range(segi):
                    a, b = mulai + j, mulai + (j + 1) % segi
                    self.sisi.append((a - segi, b - segi, b, a))
                    self.bahan.append(mat)
        self.sisi.append(tuple(reversed(range(awal, awal + segi))))
        self.sisi.append(tuple(range(mulai, mulai + segi)))
        self.bahan += [mat, mat]


def tambah_lidi(jala, acak, i):
    u = acak.uniform
    sudut = i * 2.399963                       # sudut emas: sebaran merata
    jauh = sqrt((i + 0.5) / JUMLAH_LIDI)
    x, y = jauh * cos(sudut), jauh * sin(sudut)
    ujung_z = u(0.003, 0.082) + 0.033 * jauh * jauh
    tebal = u(0.00165, 0.00228)
    dx, dy = u(-0.021, 0.021), u(-0.016, 0.016)    # simpangan ujung
    bx, by = u(-0.012, 0.012), u(-0.009, 0.009)    # lengkung tengah
    cincin = []
    for t, skala in PROFIL_LIDI:
        mekar = t ** 1.09
        px = x * (0.019 + (LEBAR / 2 - 0.019) * mekar) + dx * t * t + bx * sin(t * 3.14)
        py = y * (0.019 + 0.062 * mekar) + dy * t * t + by * sin(t * 3.14)
        z = PANGKAL_Z * (1 - t) + ujung_z * t
        cincin.append((px + u(-0.003, 0.003) * t ** 4, py + u(-0.004, 0.004) * t ** 4,
                       z, tebal * skala))
    jala.tabung(cincin, 4, acak.choice([0, 1, 1, 2, 2, 3]), sudut)


def buat_sapu():
    acak = random.Random(BIBIT)
    jala = Jala()
    for i in range(JUMLAH_LIDI):
        tambah_lidi(jala, acak, i)
    for profil, mat in ((SELONGSONG, MAGENTA), (BIBIR, GADING)):
        jala.tabung([(0, 0, z, r) for z, r in profil], 32, mat)

    # ujung lidi terendah diturunkan tepat ke lantai, tinggi total tetap
    bawah = min(v[2] for v in jala.titik)
    titik = [(x, y, (z - bawah) * TINGGI / (TINGGI - bawah)) for x, y, z in jala.titik]

    mesh = bpy.data.meshes.new("SapuLidi")
    mesh.from_pydata(titik, [], jala.sisi)
    for b in BAHAN:
        mesh.materials.append(bahan(*b))
    for sisi, mat in zip(mesh.polygons, jala.bahan):
        sisi.material_index = mat
        sisi.use_smooth = len(sisi.vertices) == 4 and mat >= MAGENTA
    mesh.update()
    sapu = bpy.data.objects.new("SapuLidi", mesh)
    bpy.context.scene.collection.objects.link(sapu)
    bpy.context.view_layer.update()
    return sapu


def folder_skrip():
    try:
        f = os.path.abspath(__file__)
        if os.path.isfile(f):
            return os.path.dirname(f)
    except NameError:
        pass
    sd = getattr(bpy.context, "space_data", None)
    teks = getattr(sd, "text", None)
    if teks is not None and teks.filepath:
        return os.path.dirname(bpy.path.abspath(teks.filepath))
    for t in bpy.data.texts:
        if t.filepath:
            return os.path.dirname(bpy.path.abspath(t.filepath))
    return os.path.expanduser("~")


def ekspor(nama_berkas):
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    jalur = os.path.join(keluar, nama_berkas)
    bpy.ops.export_scene.gltf(filepath=jalur, export_format='GLB')
    print("Diekspor:", jalur)


if __name__ == "__main__":
    kosongkan_adegan()
    s = buat_sapu()
    print("  %-10s dimensi %s" % (s.name, tuple(round(v, 3) for v in s.dimensions)))
    ekspor("sapu.glb")
