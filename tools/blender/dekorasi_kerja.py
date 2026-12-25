# C-06 Dekorasi ruang kerja - Menjelang Fajar (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Isi ruang kerja Juragan Broto: tempat menagih utang, memajang diri, dan
# menimbun barang sitaan warga. Satu fungsi membuat satu benda, dan setiap
# benda diekspor ke berkasnya sendiri di assets/models/.
#
# Cara pakai: Blender > Scripting > Open dekorasi_kerja.py > Run Script.
# Satuan meter. Benda lantai dan meja: titik asal di tengah alas.
# Benda dinding: titik asal di tengah sisi belakang yang menempel ke dinding.
# Depan benda menghadap +Y Blender = -Z Godot.

import bpy
import math
import os
from mathutils import Matrix

PI = math.pi


# ---------------- alat bantu ----------------
def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def bahan(nama, warna, logam=0.0, kasar=0.7):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Metallic"].default_value = logam
    bsdf.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*warna, 1.0)
    return m


def dari_titik(titik, muka, mat, posisi=(0, 0, 0), putar=(0, 0, 0), halus=False):
    """Objek dari daftar titik dan muka, dengan arah muka dirapikan ke luar."""
    me = bpy.data.meshes.new("bagian")
    me.from_pydata(titik, [], muka)
    me.materials.append(mat)
    ob = bpy.data.objects.new("bagian", me)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in me.polygons:
        p.use_smooth = halus and len(p.vertices) == 4
    ob.location = posisi
    ob.rotation_euler = putar
    return ob


def balok(ukuran, posisi, mat, putar=(0, 0, 0)):
    x, y, z = (u / 2 for u in ukuran)
    titik = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    muka = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    return dari_titik(titik, muka, mat, posisi, putar)


def bubut(profil, mat, sisi=16, posisi=(0, 0, 0), putar=(0, 0, 0), halus=True, gelombang=None):
    """Putar profil [(jari, tinggi), ...] mengelilingi sumbu Z, seperti alat bubut."""
    titik, muka = [], []
    for r, z in profil:
        for i in range(sisi):
            a = 2 * PI * i / sisi
            rr = r * (gelombang(a, z) if gelombang else 1.0)
            titik.append((rr * math.cos(a), rr * math.sin(a), z))
    for k in range(len(profil) - 1):
        for i in range(sisi):
            j = (i + 1) % sisi
            muka.append((k * sisi + i, k * sisi + j, (k + 1) * sisi + j, (k + 1) * sisi + i))
    muka.append(tuple(range(sisi)))
    muka.append(tuple(range((len(profil) - 1) * sisi, len(profil) * sisi)))
    return dari_titik(titik, muka, mat, posisi, putar, halus)


def cakram(jari, tebal, posisi, mat, sisi=20):
    """Silinder pipih yang menghadap +Y."""
    return bubut([(jari, -tebal / 2), (jari, tebal / 2)], mat, sisi, posisi, (PI / 2, 0, 0), False)


def lempeng(garis, tebal, y, mat, posisi=(0, 0), miring=0.0):
    """Poligon (x, z) yang ditebalkan ke arah +Y mulai dari y."""
    n = len(garis)
    titik = [(x, 0, z) for x, z in garis] + [(x, tebal, z) for x, z in garis]
    muka = [tuple(range(n)), tuple(range(n, 2 * n))]
    muka += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return dari_titik(titik, muka, mat, (posisi[0], y, posisi[1]), (0, miring, 0))


def oval(rx, rz, sisi=20, x=0, z=0):
    return [(x + rx * math.cos(2 * PI * i / sisi), z + rz * math.sin(2 * PI * i / sisi)) for i in range(sisi)]


def teks(isi, ukuran, posisi, mat, datar=False):
    """Tulisan tipis. Berdiri menghadap +Y, atau rebah menghadap ke atas."""
    bpy.ops.object.text_add(location=posisi, rotation=(0, 0, PI) if datar else (PI / 2, 0, PI))
    ob = bpy.context.active_object
    ob.data.body = isi
    ob.data.size = ukuran
    ob.data.align_x = 'CENTER'
    ob.data.align_y = 'CENTER'
    ob.data.resolution_u = 2
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.active_object
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def gabung(bagian, nama, poros=(0, 0, 0), putar=(0, 0, 0)):
    """Satukan bagian. Titik asal objek diletakkan di `poros`."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in bagian:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = nama
    ob.data.transform(Matrix.Translation([-p for p in poros]))
    ob.location = poros
    ob.rotation_euler = putar
    return ob


# ---------------- perabot ----------------
def rak_buku():
    """Rak kosong 1,0 x 0,3 x 1,8 m. Bukunya disusun di Godot dari buku_rak_*.glb."""
    kayu = bahan("Kayu_Jati", (0.30, 0.16, 0.07), kasar=0.55)
    tua = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    b = [balok((0.04, 0.30, 1.76), (x, 0, 0.88), kayu) for x in (-0.48, 0.48)]
    b.append(balok((0.92, 0.02, 1.70), (0, -0.14, 0.90), tua))
    b += [balok((0.92, 0.28, 0.03), (0, 0.01, z), kayu) for z in (0.085, 0.505, 0.925, 1.345, 1.735)]
    b.append(balok((0.92, 0.02, 0.07), (0, 0.13, 0.035), tua))
    b.append(balok((1.08, 0.35, 0.04), (0, 0.015, 1.78), tua))
    mahkota = [(-0.50, 0), (0.50, 0), (0.42, 0.05), (0.20, 0.07), (0.0, 0.15), (-0.20, 0.07), (-0.42, 0.05)]
    b.append(lempeng(mahkota, 0.03, 0.13, kayu, (0, 1.80)))
    return gabung(b, "RakBuku")


def kursi_kerja():
    kayu = bahan("Kayu_Jati", (0.30, 0.16, 0.07), kasar=0.55)
    tua = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    kain = bahan("Kain_Marun", (0.38, 0.05, 0.07), kasar=0.9)
    emas = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)
    b = [balok((0.50, 0.48, 0.05), (0, 0, 0.42), kayu), balok((0.44, 0.42, 0.05), (0, 0.01, 0.465), kain)]
    for x in (-0.22, 0.22):
        b.append(bubut([(0.02, 0), (0.03, 0.10), (0.022, 0.20), (0.03, 0.40)], kayu, 8, (x, 0.20, 0)))
        b.append(balok((0.045, 0.045, 1.10), (x, -0.22, 0.55), kayu))
        b.append(bubut([(0.01, 0), (0.03, 0.02), (0.03, 0.05), (0.004, 0.08)], emas, 10, (x, -0.22, 1.10)))
        b.append(balok((0.05, 0.46, 0.035), (x * 1.08, 0.0, 0.68), kayu))
        b.append(balok((0.035, 0.035, 0.24), (x * 1.08, 0.18, 0.55), tua))
    b += [balok((0.40, 0.03, 0.05), (0, 0.20, 0.18), tua), balok((0.40, 0.03, 0.05), (0, -0.22, 0.18), tua)]
    b.append(balok((0.34, 0.05, 0.40), (0, -0.215, 0.80), kain))
    b.append(balok((0.40, 0.035, 0.05), (0, -0.22, 0.57), kayu))
    puncak = [(-0.21, 0), (0.21, 0), (0.21, 0.06), (0.10, 0.09), (0, 0.16), (-0.10, 0.09), (-0.21, 0.06)]
    b.append(lempeng(puncak, 0.035, -0.237, kayu, (0, 1.02)))
    return gabung(b, "KursiKerja")


def karpet():
    """Karpet 2,2 x 1,5 m setebal 1 cm. Lapisan motif naik 1 mm supaya tidak berkedip."""
    marun = bahan("Karpet_Marun", (0.33, 0.04, 0.06), kasar=0.95)
    krem = bahan("Karpet_Krem", (0.78, 0.62, 0.38), kasar=0.95)
    biru = bahan("Karpet_Biru", (0.05, 0.10, 0.24), kasar=0.95)
    b = [balok((2.2, 1.5, 0.006), (0, 0, 0.003), marun), balok((2.04, 1.34, 0.001), (0, 0, 0.0065), krem),
         balok((1.98, 1.28, 0.001), (0, 0, 0.0075), biru), balok((1.70, 1.00, 0.001), (0, 0, 0.0085), krem),
         balok((1.66, 0.96, 0.001), (0, 0, 0.0095), marun)]

    def ketupat(x, y, rx, ry, z, mat):
        t = [(x + rx, y, z), (x, y + ry, z), (x - rx, y, z), (x, y - ry, z)]
        b.append(dari_titik(t, [(0, 1, 2, 3)], mat))

    for k, (rx, mat) in enumerate([(0.62, krem), (0.56, biru), (0.34, krem), (0.28, marun), (0.10, krem)]):
        ketupat(0, 0, rx, rx * 0.62, 0.0105 + k * 0.0006, mat)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ketupat(sx * 0.62, sy * 0.33, 0.13, 0.10, 0.0105, krem)
            ketupat(sx * 0.62, sy * 0.33, 0.07, 0.054, 0.0111, biru)
    for i in range(13):
        for sy in (-1, 1):
            ketupat(-0.90 + i * 0.15, sy * 0.57, 0.05, 0.05, 0.0085, krem)
    for i in range(7):
        for sx in (-1, 1):
            ketupat(sx * 0.92, -0.42 + i * 0.14, 0.05, 0.05, 0.0085, krem)
    for i in range(30):
        for sx in (-1, 1):
            b.append(balok((0.07, 0.018, 0.004), (sx * 1.13, -0.725 + i * 0.05, 0.002), krem))
    return gabung(b, "Karpet")


# ---------------- hiasan dinding ----------------
def potret_juragan():
    emas = bahan("Emas_Tua", (0.62, 0.42, 0.12), logam=0.6, kasar=0.4)
    latar = bahan("Kanvas_Hijau", (0.05, 0.13, 0.10), kasar=0.9)
    kulit = bahan("Kulit", (0.62, 0.38, 0.24), kasar=0.8)
    kulit_tua = bahan("Kulit_Tua", (0.50, 0.28, 0.17), kasar=0.8)
    hitam = bahan("Hitam", (0.02, 0.02, 0.025), kasar=0.7)
    putih = bahan("Putih_Gading", (0.88, 0.84, 0.74), kasar=0.8)
    batik = bahan("Batik_Coklat", (0.26, 0.12, 0.05), kasar=0.85)
    krem = bahan("Karpet_Krem", (0.78, 0.62, 0.38), kasar=0.95)
    merah = bahan("Batu_Merah", (0.60, 0.03, 0.04), kasar=0.3)
    b = [balok((0.80, 0.02, 1.00), (0, 0.01, 0), latar)]
    for x in (-0.41, 0.41):
        b.append(balok((0.09, 0.06, 1.18), (x, 0.03, 0), emas))
    for z in (-0.545, 0.545):
        b.append(balok((0.80, 0.055, 0.09), (0, 0.0275, z), emas))
    for x in (-0.41, 0.41):
        for z in (-0.545, 0.545):
            b.append(cakram(0.065, 0.075, (x, 0.0375, z), emas, 12))

    badan = [(-0.36, -0.49), (0.36, -0.49), (0.36, -0.30), (0.30, -0.17), (0.12, -0.10), (-0.12, -0.10), (-0.30, -0.17), (-0.36, -0.30)]
    b.append(lempeng(badan, 0.008, 0.02, hitam))
    b.append(lempeng([(-0.08, -0.09), (0.08, -0.09), (0, -0.30)], 0.003, 0.028, putih))
    b.append(lempeng([(-0.07, -0.16), (0.07, -0.16), (0.08, 0.0), (-0.08, 0.0)], 0.006, 0.028, kulit_tua))
    for i in range(3):
        b.append(cakram(0.012, 0.006, (0, 0.031, -0.34 - i * 0.055), emas, 10))
    for s in (-1, 1):                                            # telinga
        b.append(lempeng(oval(0.035, 0.05, 12, s * 0.175, 0.07), 0.006, 0.026, kulit_tua))
    b.append(lempeng(oval(0.175, 0.205, 24, 0, 0.06), 0.010, 0.030, kulit))
    b.append(lempeng(oval(0.085, 0.045, 16, 0, -0.105), 0.004, 0.040, kulit_tua))   # dagu berlipat
    blangkon = [(-0.185, 0.13), (-0.10, 0.165), (0, 0.18), (0.10, 0.165), (0.185, 0.13), (0.19, 0.22), (0.13, 0.31), (0, 0.345), (-0.13, 0.31), (-0.19, 0.22)]
    b.append(lempeng(blangkon, 0.012, 0.036, batik))
    for i in range(-2, 3):                                       # lipatan blangkon bermotif
        z = 0.245 - abs(i) * 0.012
        b.append(lempeng([(0.022, 0), (0, 0.028), (-0.022, 0), (0, -0.028)], 0.002, 0.048, krem, (i * 0.062, z)))
    for s in (-1, 1):
        b.append(lempeng(oval(0.034, 0.018, 14, s * 0.07, 0.075), 0.002, 0.040, putih))
        b.append(lempeng(oval(0.013, 0.015, 10, s * 0.07 + 0.008, 0.073), 0.002, 0.042, hitam))
        b.append(balok((0.085, 0.006, 0.018), (s * 0.072, 0.043, 0.118), hitam, (0, -s * 0.30, 0)))   # alis galak
        kumis = [(0, 0), (s * 0.05, 0.012), (s * 0.11, -0.005), (s * 0.145, 0.045), (s * 0.12, -0.03), (s * 0.05, -0.035)]
        b.append(lempeng(kumis, 0.006, 0.043, hitam, (0, -0.025)))
    b.append(lempeng(oval(0.034, 0.028, 14, 0, 0.018), 0.012, 0.040, kulit_tua))
    b.append(balok((0.075, 0.004, 0.012), (0, 0.042, -0.072), merah))
    for i in range(9):                                           # kalung emas
        a = PI * (i + 1) / 10
        b.append(cakram(0.012, 0.006, (0.16 * math.cos(a), 0.034, -0.13 - 0.12 * math.sin(a)), emas, 8))
    b.append(cakram(0.030, 0.008, (0, 0.036, -0.268), emas, 14))
    b.append(cakram(0.016, 0.010, (0, 0.038, -0.268), merah, 10))
    return gabung(b, "PotretJuragan")


def jam_dinding():
    """Jarum dan bandul adalah objek terpisah, titik asalnya di poros putar."""
    kayu = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    terang = bahan("Kayu_Jati", (0.30, 0.16, 0.07), kasar=0.55)
    gading = bahan("Putih_Gading", (0.88, 0.84, 0.74), kasar=0.8)
    hitam = bahan("Hitam", (0.02, 0.02, 0.025), kasar=0.7)
    emas = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)
    zm = 0.18   # tinggi pusat muka jam
    b = [balok((0.36, 0.02, 0.86), (0, 0.01, 0), hitam)]
    for x in (-0.18, 0.18):
        b.append(balok((0.04, 0.15, 0.90), (x, 0.075, 0), kayu))
    for z, t in ((-0.45, 0.06), (0.45, 0.05), (-0.04, 0.03)):
        b.append(balok((0.42, 0.16, t), (0, 0.08, z), kayu))
    b.append(balok((0.32, 0.09, 0.42), (0, 0.045, zm + 0.02), terang))
    b.append(lempeng([(-0.24, 0), (0.24, 0), (0.12, 0.07), (0, 0.17), (-0.12, 0.07)], 0.05, 0.10, terang, (0, 0.475)))
    b.append(lempeng([(-0.13, 0), (0.13, 0), (0.05, -0.05), (0, -0.11), (-0.05, -0.05)], 0.05, 0.08, terang, (0, -0.48)))
    b.append(cakram(0.155, 0.02, (0, 0.10, zm), emas, 28))
    b.append(cakram(0.138, 0.02, (0, 0.105, zm), gading, 28))
    for i in range(12):
        a = 2 * PI * i / 12
        p = 0.030 if i % 3 == 0 else 0.016
        b.append(balok((0.010 if i % 3 == 0 else 0.006, 0.003, p),
                       (0.115 * math.sin(a), 0.1165, zm + 0.115 * math.cos(a)), hitam, (0, a, 0)))
    badan = gabung(b, "Jam")
    pendek = gabung([lempeng([(-0.008, -0.02), (0.008, -0.02), (0.010, 0.05), (0, 0.075), (-0.010, 0.05)], 0.003, 0.119, hitam, (0, zm))],
                    "Jam_Jarum_Pendek", (0, 0.119, zm))
    panjang = gabung([lempeng([(-0.005, -0.03), (0.005, -0.03), (0.005, 0.09), (0, 0.112), (-0.005, 0.09)], 0.003, 0.123, hitam, (0, zm)),
                      cakram(0.012, 0.006, (0, 0.127, zm), emas, 10)], "Jam_Jarum_Panjang", (0, 0.123, zm))
    bandul = gabung([balok((0.010, 0.006, 0.27), (0, 0.07, -0.195), emas), cakram(0.052, 0.018, (0, 0.07, -0.335), emas, 20)],
                    "Jam_Bandul", (0, 0.07, -0.06))
    for o in (pendek, panjang, bandul):
        o.parent = badan
    return badan


def papan_utang():
    """Papan tagihan 1,3 x 0,9 m: lembar tunggakan warga yang dihubungkan benang merah."""
    kayu = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    gabus = bahan("Gabus", (0.50, 0.33, 0.17), kasar=0.95)
    kertas = bahan("Kertas", (0.86, 0.79, 0.62), kasar=0.9)
    tua = bahan("Kertas_Tua", (0.74, 0.62, 0.42), kasar=0.9)
    tinta = bahan("Tinta", (0.10, 0.08, 0.10), kasar=0.9)
    merah = bahan("Merah_Stempel", (0.62, 0.05, 0.05), kasar=0.8)
    krem = bahan("Karpet_Krem", (0.78, 0.62, 0.38), kasar=0.95)
    b = [balok((1.26, 0.02, 0.86), (0, 0.01, 0), gabus)]
    for x in (-0.64, 0.64):
        b.append(balok((0.05, 0.045, 0.95), (x, 0.0225, 0), kayu))
    for z in (-0.45, 0.45):
        b.append(balok((1.24, 0.045, 0.05), (0, 0.0225, z), kayu))
    b.append(balok((0.62, 0.015, 0.11), (0, 0.0275, 0.35), kayu))
    b.append(teks("DAFTAR UTANG", 0.075, (0, 0.036, 0.35), krem))

    letak = [(-0.46, 0.13, 4), (-0.16, 0.15, -3), (0.15, 0.12, 5), (0.45, 0.14, -4),
             (-0.44, -0.23, -5), (-0.13, -0.21, 3), (0.17, -0.24, -2), (0.46, -0.22, 6)]
    paku = []
    for i, (x, z, sudut) in enumerate(letak):
        a = math.radians(sudut)

        def di(dx, dz):
            return x + dx * math.cos(a) + dz * math.sin(a), z - dx * math.sin(a) + dz * math.cos(a)
        b.append(balok((0.20, 0.002, 0.27), (x, 0.022, z), kertas if i % 3 else tua, (0, a, 0)))
        for k in range(5):
            panjang = (0.14, 0.12, 0.15, 0.10, 0.13)[(i + k) % 5]
            px, pz = di((0.15 - panjang) / 2, 0.055 - k * 0.030)
            b.append(balok((panjang, 0.001, 0.007), (px, 0.0236, pz), tinta, (0, a, 0)))
        if i in (0, 3, 5, 6):                                    # silang merah: sudah disita
            for s in (-1, 1):
                b.append(balok((0.20, 0.001, 0.014), (x, 0.0248, z - 0.01), merah, (0, a + s * 0.85, 0)))
        px, pz = di(0, 0.115)
        paku.append((px, pz))
        b.append(bubut([(0.005, 0), (0.005, 0.012), (0.011, 0.016), (0.009, 0.024)], merah, 8, (px, 0.023, pz), (-PI / 2, 0, 0)))
    for p, q in ((0, 5), (5, 3), (3, 6), (6, 1), (0, 4)):
        (x1, z1), (x2, z2) = paku[p], paku[q]
        b.append(balok((math.hypot(x2 - x1, z2 - z1), 0.003, 0.004), ((x1 + x2) / 2, 0.037, (z1 + z2) / 2),
                       merah, (0, -math.atan2(z2 - z1, x2 - x1), 0)))
    return gabung(b, "PapanUtang")


def gunungan():
    """Gunungan wayang setinggi 0,8 m, simetris kiri dan kanan."""
    emas = bahan("Emas_Tua", (0.62, 0.42, 0.12), logam=0.6, kasar=0.4)
    merah = bahan("Merah_Bata", (0.42, 0.08, 0.05), kasar=0.8)
    coklat = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    hijau = bahan("Hijau_Tua", (0.07, 0.22, 0.12), kasar=0.8)
    kanan = [(0.16, 0.0), (0.27, 0.10), (0.30, 0.22), (0.26, 0.34), (0.18, 0.47), (0.10, 0.60), (0.04, 0.71)]
    luar = [(-0.16, 0.0)] + kanan + [(0, 0.82)] + [(-x, z) for x, z in reversed(kanan[1:])]
    pusat = 0.30

    def kecilkan(s):
        return [(x * s, pusat + (z - pusat) * s) for x, z in luar]
    b = [lempeng(luar, 0.010, 0.0, emas), lempeng(kecilkan(0.90), 0.003, 0.010, merah)]
    b.append(balok((0.022, 0.004, 0.46), (0, 0.015, 0.40), emas))                    # batang pohon hayat
    for i in range(4):
        z, p = 0.30 + i * 0.095, 0.17 - i * 0.035
        for s in (-1, 1):
            b.append(balok((p, 0.003, 0.012), (s * p * 0.46, 0.0145, z + p * 0.20), emas, (0, -s * 0.42, 0)))
            b.append(lempeng(oval(0.030 - i * 0.004, 0.036 - i * 0.005, 12, s * p * 0.92, z + p * 0.42), 0.004, 0.013, hijau))
            b.append(lempeng(oval(0.012, 0.014, 8, s * p * 0.92, z + p * 0.42), 0.002, 0.017, emas))
    b.append(lempeng([(-0.10, 0.06), (0.10, 0.06), (0.10, 0.17), (-0.10, 0.17)], 0.004, 0.013, coklat))      # gerbang
    b.append(lempeng([(-0.14, 0.17), (0.14, 0.17), (0.07, 0.22), (0, 0.27), (-0.07, 0.22)], 0.005, 0.013, emas))
    for x in (-0.045, 0.045):
        b.append(balok((0.075, 0.003, 0.095), (x, 0.0185, 0.112), emas))
        b.append(balok((0.055, 0.002, 0.075), (x, 0.0205, 0.112), merah))
    return gabung(b, "Gunungan")


# ---------------- isi meja ----------------
def sempoa():
    kayu = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    besi = bahan("Besi", (0.35, 0.35, 0.37), logam=0.8, kasar=0.45)
    biji = [bahan("Biji_Merah", (0.50, 0.07, 0.05), kasar=0.4), bahan("Biji_Hitam", (0.05, 0.04, 0.05), kasar=0.4)]
    b = [balok((0.36, 0.018, 0.028), (0, y, 0.014), kayu) for y in (-0.10, 0.10)]
    b += [balok((0.018, 0.182, 0.028), (x, 0, 0.014), kayu) for x in (-0.171, 0.171)]
    b.append(balok((0.324, 0.010, 0.020), (0, 0.04, 0.014), kayu))
    nilai = [1, 3, 0, 4, 2, 5, 1, 0, 3]
    for i, n in enumerate(nilai):
        x = -0.14 + i * 0.035
        b.append(balok((0.003, 0.184, 0.003), (x, 0, 0.014), besi))
        for k in range(5):
            y = -0.083 + k * 0.0155 + (0.036 if k >= 5 - n else 0)
            b.append(bubut([(0.004, -0.007), (0.0145, 0), (0.004, 0.007)], biji[i % 2], 8, (x, y, 0.015), (PI / 2, 0, 0), False))
        b.append(bubut([(0.004, -0.007), (0.0145, 0), (0.004, 0.007)], biji[i % 2], 8, (x, 0.055 + 0.02 * (n % 2), 0.015), (PI / 2, 0, 0), False))
    return gabung(b, "Sempoa")


def surat_utang():
    """Dua tumpuk surat berstempel, botol tinta, dan pena bulu. Alas 0,5 x 0,3 m."""
    kertas = bahan("Kertas", (0.86, 0.79, 0.62), kasar=0.9)
    tua = bahan("Kertas_Tua", (0.74, 0.62, 0.42), kasar=0.9)
    tinta = bahan("Tinta", (0.10, 0.08, 0.10), kasar=0.9)
    merah = bahan("Merah_Stempel", (0.62, 0.05, 0.05), kasar=0.8)
    tali = bahan("Tali", (0.55, 0.40, 0.20), kasar=0.95)
    kaca = bahan("Kaca_Tinta", (0.03, 0.05, 0.12), kasar=0.15)
    emas = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)
    putih = bahan("Putih_Gading", (0.88, 0.84, 0.74), kasar=0.8)
    b = []
    for x, jumlah in ((-0.13, 9), (0.10, 5)):
        for i in range(jumlah):
            geser = 0.004 * math.sin(i * 2.3 + x * 9)
            b.append(balok((0.17, 0.24, 0.0075), (x + geser, geser * 0.8, 0.004 + i * 0.008), tua if i % 2 else kertas,
                           (0, 0, 0.05 * math.sin(i * 1.7))))
        atas = jumlah * 0.008
        b.append(balok((0.17, 0.24, 0.001), (x, 0, atas + 0.0005), kertas))
        for k in range(6):
            b.append(balok((0.12 if k % 3 else 0.09, 0.005, 0.0006), (x, 0.075 - k * 0.020, atas + 0.0013), tinta))
        if jumlah == 9:
            b.append(balok((0.178, 0.005, atas + 0.006), (x, -0.075, atas / 2), tali))
            b.append(balok((0.005, 0.248, atas + 0.006), (x + 0.05, 0, atas / 2), tali))
        else:
            for ukuran, pos in (((0.13, 0.004), (0, 0.022)), ((0.13, 0.004), (0, -0.022)), ((0.004, 0.044), (0.064, 0)), ((0.004, 0.044), (-0.064, 0))):
                b.append(balok((*ukuran, 0.0006), (x + pos[0], -0.075 + pos[1], atas + 0.0013), merah))
            b.append(teks("BELUM LUNAS", 0.018, (x, -0.075, atas + 0.0016), merah, datar=True))
    b.append(bubut([(0.024, 0), (0.026, 0.028), (0.012, 0.038), (0.012, 0.050)], kaca, 12, (0.225, 0.07, 0)))
    b.append(bubut([(0.015, 0), (0.015, 0.006)], emas, 12, (0.225, 0.07, 0.048)))
    b.append(balok((0.003, 0.003, 0.17), (0.243, 0.07, 0.115), putih, (0, 0.28, 0)))
    b.append(lempeng([(0, 0), (0.016, 0.03), (0.020, 0.08), (0.004, 0.13), (-0.014, 0.08), (-0.012, 0.03)], 0.002, 0.069, putih, (0.245, 0.10), 0.28))
    return gabung(b, "SuratUtang")


# ---------------- barang sitaan dan pengisi sudut ----------------
def karung_beras():
    goni = bahan("Goni", (0.58, 0.45, 0.27), kasar=0.98)
    tali = bahan("Tali", (0.40, 0.27, 0.12), kasar=0.95)
    kertas = bahan("Kertas", (0.86, 0.79, 0.62), kasar=0.9)
    merah = bahan("Merah_Stempel", (0.62, 0.05, 0.05), kasar=0.8)

    def penyok(a, z):
        return 1 + 0.045 * math.sin(3 * a + z * 9) + 0.03 * math.sin(5 * a - z * 14)
    profil = [(0.15, 0), (0.215, 0.05), (0.235, 0.15), (0.225, 0.28), (0.195, 0.40), (0.12, 0.49), (0.055, 0.53), (0.05, 0.55), (0.10, 0.60), (0.115, 0.64), (0.07, 0.63)]
    b = [bubut(profil, goni, 20, gelombang=penyok), bubut([(0.058, 0), (0.068, 0.012), (0.058, 0.024)], tali, 12, (0, 0, 0.528))]
    b.append(balok((0.24, 0.004, 0.10), (0, 0.247, 0.25), kertas, (0.06, 0, 0)))
    b.append(teks("SITAAN", 0.058, (0, 0.2505, 0.25), merah))
    return gabung(b, "KarungBeras")


def peti_kayu():
    """Peti 0,82 x 0,48 x 0,50 m berisi kain sarung. Tutupnya objek anak dengan poros di engsel."""
    kayu = bahan("Kayu_Peti", (0.36, 0.20, 0.09), kasar=0.7)
    tua = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    besi = bahan("Besi", (0.35, 0.35, 0.37), logam=0.8, kasar=0.45)
    emas = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)

    def lengkung(lebar, ry, rz, mat, x=0):
        n, t = 10, []
        for s in (-1, 1):
            t += [(x + s * lebar / 2, ry * math.cos(PI * i / n), 0.32 + rz * math.sin(PI * i / n)) for i in range(n + 1)]
        m = n + 1
        muka = [tuple(range(m)), tuple(range(m, 2 * m)), (0, n, m + n, m)]
        muka += [(i, i + 1, m + i + 1, m + i) for i in range(n)]
        return dari_titik(t, muka, mat)

    b = [balok((0.82, 0.48, 0.03), (0, 0, 0.015), tua)]
    for i in range(3):                                           # papan dinding, berongga di tengah
        mat, z = (kayu if i % 2 else tua), 0.065 + i * 0.096
        b += [balok((0.78, 0.03, 0.094), (0, y, z), mat) for y in (-0.205, 0.205)]
        b += [balok((0.03, 0.38, 0.094), (x, 0, z), mat) for x in (-0.375, 0.375)]
    for x in (-0.28, 0.28):
        b += [balok((0.05, 0.008, 0.28), (x, y, 0.165), besi) for y in (-0.223, 0.223)]
        b += [cakram(0.010, 0.012, (x, 0.231, z), emas, 8) for z in (0.07, 0.17, 0.27)]
    b.append(balok((0.07, 0.035, 0.065), (0, 0.255, 0.225), emas))   # gembok tertinggal di badan
    b += [balok((0.010, 0.010, 0.035), (x, 0.255, 0.272), besi) for x in (-0.022, 0.022)]
    b.append(balok((0.054, 0.010, 0.010), (0, 0.255, 0.292), besi))
    b.append(balok((0.010, 0.004, 0.025), (0, 0.274, 0.22), tua))
    # isi: tumpukan sarung terlipat
    b.append(balok((0.71, 0.37, 0.12), (0, 0, 0.09), bahan("Kain_Krem", (0.66, 0.54, 0.36), kasar=0.95)))
    sarung = [((0.12, 0.24, 0.20), (0.70, 0.62, 0.40)), ((0.40, 0.07, 0.08), (0.75, 0.55, 0.22)), ((0.10, 0.13, 0.32), (0.62, 0.66, 0.74))]
    for i, (dasar, lurik) in enumerate(sarung):
        d, l = bahan("Sarung_%d" % i, dasar, kasar=0.95), bahan("Sarung_Lurik_%d" % i, lurik, kasar=0.95)
        x, a = -0.235 + i * 0.235, (0.05, -0.04, 0.03)[i]
        for k in range(2):
            b.append(balok((0.215 - 0.008 * k, 0.31 - 0.012 * k, 0.034), (x, 0, 0.168 + 0.036 * k), d, (0, 0, a)))
        for k in range(3):
            g = -0.07 + 0.07 * k
            b.append(balok((0.012, 0.299, 0.002), (x + g * math.cos(a), g * math.sin(a), 0.2222), l, (0, 0, a)))
            g = -0.10 + 0.10 * k
            b.append(balok((0.207, 0.010, 0.002), (x - g * math.sin(a), g * math.cos(a), 0.2228), l, (0, 0, a)))
    badan = gabung(b, "PetiKayu")

    c = [lengkung(0.78, 0.22, 0.17, kayu), balok((0.80, 0.46, 0.022), (0, 0, 0.322), tua)]
    c.append(balok((0.68, 0.34, 0.006), (0, 0, 0.309), kayu))
    c += [lengkung(0.05, 0.229, 0.179, besi, x) for x in (-0.28, 0.28)]
    c.append(balok((0.07, 0.012, 0.09), (0, 0.236, 0.300), besi))
    tutup = gabung(c, "PetiKayu_Tutup", (0, -0.22, 0.31))
    tutup.parent = badan
    return badan


def guci():
    """Guci keramik biru putih setinggi 0,75 m."""
    putih = bahan("Keramik", (0.80, 0.84, 0.86), kasar=0.18)
    biru = bahan("Keramik_Biru", (0.05, 0.13, 0.42), kasar=0.18)
    profil = [(0.11, 0), (0.12, 0.03), (0.17, 0.16), (0.215, 0.32), (0.22, 0.42), (0.18, 0.53), (0.10, 0.60), (0.085, 0.66), (0.115, 0.73), (0.125, 0.75), (0.10, 0.745), (0.07, 0.68)]
    b = [bubut(profil, putih, 28)]
    for r1, r2, z, t in ((0.1245, 0.136, 0.03, 0.03), (0.2215, 0.2235, 0.33, 0.012), (0.2205, 0.210, 0.43, 0.012), (0.104, 0.096, 0.60, 0.02), (0.120, 0.129, 0.73, 0.022)):
        b.append(bubut([(r1, 0), (r2, t)], biru, 28, (0, 0, z)))
    for i in range(8):                                           # kelopak keliling badan
        a = 2 * PI * i / 8
        for r, z, tegak, uk in ((0.221, 0.385, 0.0, 0.034), (0.180, 0.20, -0.42, 0.040)):
            aa = a if tegak == 0 else a + PI / 8
            o = lempeng([(0, -uk), (uk * 0.75, 0), (0, uk), (-uk * 0.75, 0)], 0.008, -0.004, biru)
            o.rotation_euler = (tegak, 0, aa - PI / 2)
            o.location = (r * math.cos(aa), r * math.sin(aa), z)
            b.append(o)
    return gabung(b, "Guci")


def tanaman_pot():
    """Lidah mertua di pot tanah liat, tinggi sekitar 0,95 m."""
    liat = bahan("Tanah_Liat", (0.52, 0.22, 0.11), kasar=0.9)
    tanah = bahan("Tanah", (0.10, 0.06, 0.04), kasar=1.0)
    kuning = bahan("Daun_Tepi", (0.55, 0.58, 0.18), kasar=0.6)
    hijau = bahan("Daun", (0.08, 0.27, 0.11), kasar=0.55)
    b = [bubut([(0.12, 0), (0.17, 0.24), (0.195, 0.245), (0.20, 0.30), (0.17, 0.30), (0.165, 0.27)], liat, 20),
         bubut([(0.165, 0.262), (0.02, 0.275)], tanah, 20)]
    for i in range(13):
        a = i * 2.4
        r = 0.015 + 0.0085 * i
        t = 0.68 - 0.026 * i + 0.05 * math.sin(i * 1.9)
        for lebar, tebal, mat in ((0.040, 0.006, kuning), (0.029, 0.010, hijau)):
            s = 1.0 if mat is kuning else 0.965
            daun = [(-lebar * 0.6, 0), (lebar * 0.6, 0), (lebar, t * 0.45 * s), (lebar * 0.65, t * 0.80 * s), (0, t * s), (-lebar * 0.65, t * 0.80 * s), (-lebar, t * 0.45 * s)]
            o = lempeng(daun, tebal, -tebal / 2, mat)
            o.data.transform(Matrix.Translation((0, 0, 0.262)))
            o.data.transform(Matrix.Rotation(-(0.03 + 0.022 * i), 4, 'X'))
            o.data.transform(Matrix.Translation((0, r, 0)))
            o.rotation_euler = (0, 0, a)
            b.append(o)
    return gabung(b, "TanamanPot")


def bangku_kayu():
    """Bangku tunggu 1,5 x 0,42 x 0,85 m bersandaran jeruji, dudukan di 0,42 m."""
    kayu = bahan("Kayu_Jati", (0.30, 0.16, 0.07), kasar=0.55)
    tua = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    b = [balok((1.44, 0.125, 0.035), (0, -0.115 + i * 0.133, 0.40), kayu) for i in range(3)]
    b += [balok((1.36, 0.03, 0.07), (0, y, 0.35), tua) for y in (-0.16, 0.17)]
    b.append(balok((1.36, 0.03, 0.04), (0, 0.0, 0.14), tua))
    for x in (-0.715, 0.715):
        b.append(balok((0.07, 0.06, 0.82), (x, -0.18, 0.41), kayu))
        b.append(balok((0.07, 0.06, 0.62), (x, 0.18, 0.31), kayu))
        b.append(balok((0.08, 0.42, 0.04), (x, 0.0, 0.62), kayu))
        b.append(balok((0.04, 0.32, 0.04), (x, 0.0, 0.14), tua))
        b.append(balok((0.09, 0.08, 0.03), (x, -0.18, 0.835), tua))
    b += [balok((1.36, 0.035, 0.07), (0, -0.18, z), kayu) for z in (0.50, 0.77)]
    b += [balok((0.05, 0.02, 0.21), (-0.60 + i * 0.15, -0.18, 0.635), tua) for i in range(9)]
    return gabung(b, "BangkuKayu")


def peta_sawah():
    """Peta sawah warga 1,5 x 1,05 m. Petak bergaris merah sudah diincar Juragan."""
    kayu = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    kulit = bahan("Kertas_Peta", (0.62, 0.46, 0.27), kasar=0.95)
    pudar = bahan("Kertas_Peta_Pudar", (0.52, 0.36, 0.19), kasar=0.95)
    tinta = bahan("Tinta_Coklat", (0.17, 0.09, 0.05), kasar=0.9)
    merah = bahan("Merah_Stempel", (0.62, 0.05, 0.05), kasar=0.8)
    sungai = bahan("Sungai_Peta", (0.20, 0.36, 0.36), kasar=0.9)
    hijau = bahan("Hijau_Peta", (0.20, 0.28, 0.12), kasar=0.9)
    b = [balok((1.44, 0.02, 0.99), (0, 0.01, 0), kulit)]
    b += [balok((0.06, 0.045, 1.05), (x, 0.0225, 0), kayu) for x in (-0.72, 0.72)]
    b += [balok((1.38, 0.045, 0.06), (0, 0.0225, z), kayu) for z in (-0.495, 0.495)]
    b += [balok((0.05, 0.001, 0.93), (x, 0.0205, 0), pudar) for x in (-0.665, 0.665)]

    def garis(titik, tebal, mat, y, tutup=True):
        for (x1, z1), (x2, z2) in zip(titik, titik[1:] + titik[:1] if tutup else titik[1:]):
            b.append(balok((math.hypot(x2 - x1, z2 - z1) + tebal * 0.6, 0.0012, tebal), ((x1 + x2) / 2, y, (z1 + z2) / 2),
                           mat, (0, -math.atan2(z2 - z1, x2 - x1), 0)))
    # sungai mengelilingi desa, dengan tepi bertinta
    tepi = []
    for i in range(36):
        a = 2 * PI * i / 36
        g = 1 + 0.07 * math.sin(3 * a + 0.6) + 0.05 * math.sin(5 * a)
        tepi.append((0.50 * g * math.cos(a), 0.335 * g * math.sin(a) - 0.02))
    garis(tepi, 0.034, tinta, 0.0208)
    garis(tepi, 0.024, sungai, 0.0216)
    # petak sawah: garis merah dan pematang di dalamnya
    petak = [[(-0.33, 0.03), (-0.10, 0.06), (-0.09, 0.22), (-0.29, 0.20)],
             [(-0.05, 0.06), (0.16, 0.03), (0.19, 0.20), (-0.04, 0.23)],
             [(0.21, 0.02), (0.37, -0.02), (0.36, 0.14), (0.24, 0.18)],
             [(-0.31, -0.20), (-0.09, -0.23), (-0.10, -0.01), (-0.33, -0.03)],
             [(-0.04, -0.24), (0.17, -0.22), (0.16, -0.03), (-0.05, 0.0)],
             [(0.21, -0.19), (0.33, -0.15), (0.37, -0.08), (0.21, -0.04)]]
    for i, q in enumerate(petak):
        garis(q, 0.010, merah if i != 2 else tinta, 0.0212)
        for k in (0.33, 0.66):
            kiri = tuple(q[0][n] + (q[3][n] - q[0][n]) * k for n in (0, 1))
            kanan = tuple(q[1][n] + (q[2][n] - q[1][n]) * k for n in (0, 1))
            garis([kiri, kanan], 0.004, tinta, 0.0208, False)
        if i in (0, 4):                                          # silang: sudah disita
            garis([q[0], q[2]], 0.008, merah, 0.0220, False)
            garis([q[1], q[3]], 0.008, merah, 0.0224, False)
    # pohon dan rumah di luar sungai
    for x, z in ((-0.60, 0.10), (-0.58, -0.08), (-0.52, -0.30), (-0.40, -0.38), (0.12, -0.41), (0.30, -0.38),
                 (0.48, -0.30), (0.60, -0.10), (0.61, 0.08), (0.54, 0.26), (-0.55, 0.28)):
        b.append(lempeng([(-0.004, -0.03), (0.004, -0.03), (0.004, 0), (-0.004, 0)], 0.001, 0.0205, tinta, (x, z)))
        b.append(lempeng(oval(0.022, 0.024, 8), 0.0015, 0.0205, hijau, (x, z + 0.015)))
    for x, z in ((-0.48, 0.36), (0.42, 0.37), (-0.10, -0.42), (0.56, -0.38)):
        b.append(lempeng([(-0.025, -0.02), (0.025, -0.02), (0.025, 0.01), (0.035, 0.01), (0, 0.04), (-0.035, 0.01), (-0.025, 0.01)],
                         0.0015, 0.0205, tinta, (x, z)))
    b.append(teks("PETA SAWAH WARGA", 0.055, (0, 0.022, 0.41), tinta))
    return gabung(b, "PetaSawah")


# ---------------- ekspor ----------------
def folder_skrip():
    try:
        f = os.path.abspath(__file__)
        if os.path.isfile(f):
            return os.path.dirname(f)
    except NameError:
        pass
    sd = getattr(bpy.context, "space_data", None)
    tks = getattr(sd, "text", None)
    if tks is not None and tks.filepath:
        return os.path.dirname(bpy.path.abspath(tks.filepath))
    for t in bpy.data.texts:
        if t.filepath:
            return os.path.dirname(bpy.path.abspath(t.filepath))
    return os.path.expanduser("~")


def ekspor(nama_berkas, objek):
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    objek.select_set(True)
    for anak in objek.children:
        anak.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(keluar, nama_berkas), export_format='GLB', use_selection=True)


DEKORASI = [rak_buku, kursi_kerja, karpet, potret_juragan, jam_dinding, papan_utang, gunungan,
            sempoa, surat_utang, karung_beras, peti_kayu, guci, tanaman_pot, bangku_kayu, peta_sawah]

if __name__ == "__main__":
    kosongkan_adegan()
    for urutan, buat in enumerate(DEKORASI):
        ob = buat()
        ekspor(buat.__name__ + ".glb", ob)
        print("  %-16s dimensi %s" % (ob.name, tuple(round(v, 3) for v in ob.dimensions)))
        ob.location = (urutan * 1.6, 0, 0)   # dijajar setelah ekspor, hanya untuk pratinjau
