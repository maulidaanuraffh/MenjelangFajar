# C-05 Buku Utang - Sebelum Ayam Berkokok (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Sampul dan halaman dari balok, judul "BUKU UTANG" di sampul depan,
# dan pita tipis yang menjulur keluar dari buku. Pita inilah yang
# mengganjal pintu brankas di level 3.
#
# Cara pakai:
#   Blender > tab Scripting > Open buku.py > Run Script.
#   Adegan dikosongkan, model dibuat, lalu diekspor ke assets/models/buku.glb.
# Satuan meter. Buku tergeletak mendatar, titik asal di tengah alas,
# pita keluar di sisi depan (+Y Blender = -Z Godot).
#
# Skrip ini juga membuat varian buku pengisi ruangan (lihat bagian bawah):
# buku tulis motif parang, buku spiral, buku kotak-kotak, buku tabungan
# terbuka, dan buku tebal untuk rak. Setiap varian diekspor ke berkasnya
# sendiri (misalnya assets/models/buku_tulis_merah.glb) dengan titik asal di
# tengah alas, jadi di Godot cukup seret berkas buku yang diinginkan.

import bpy
import math
import os
import re
from mathutils import Matrix, Vector

# ---------------- ukuran (meter) ----------------
LEBAR = 0.17         # sumbu X (punggung buku di sisi -X)
PANJANG = 0.24       # sumbu Y
TEBAL_BUKU = 0.04    # sumbu Z, termasuk sampul
TEBAL_SAMPUL = 0.004
JUDUL = "BUKU UTANG"


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def bahan(nama, warna, logam=0.0, kasar=0.6):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Metallic"].default_value = logam
    bsdf.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*warna, 1.0)
    return m


def balok(nama, ukuran, posisi, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posisi)
    ob = bpy.context.active_object
    ob.name = nama
    ob.data.transform(Matrix.Diagonal((*ukuran, 1.0)))
    ob.data.materials.append(mat)
    return ob


def gabung(objek, nama):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objek:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objek[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = nama
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def buat_buku():
    kulit = bahan("Sampul_Kulit_Merah_Tua", (0.30, 0.06, 0.04), kasar=0.75)
    kertas = bahan("Kertas_Kuning_Tua", (0.86, 0.80, 0.62), kasar=0.9)
    emas = bahan("Tinta_Emas", (0.85, 0.65, 0.22), logam=0.9, kasar=0.35)
    pita_mat = bahan("Pita_Merah", (0.75, 0.05, 0.06), kasar=0.5)

    W, L, T, s = LEBAR, PANJANG, TEBAL_BUKU, TEBAL_SAMPUL
    tinggi_halaman = T - 2 * s

    bagian = [
        balok("sampul_bawah", (W, L, s), (0, 0, s / 2), kulit),
        balok("sampul_atas", (W, L, s), (0, 0, T - s / 2), kulit),
        balok("punggung", (s * 1.5, L, T), (-W / 2 - s * 0.75, 0, T / 2), kulit),
        # halaman sedikit masuk dari tepi sampul
        balok("halaman", (W - 0.008, L - 0.010, tinggi_halaman),
              (0.002, 0, s + tinggi_halaman / 2), kertas),
    ]
    # garis lipatan pada punggung
    for y in (-L * 0.32, L * 0.32):
        bagian.append(balok("ruas_punggung", (s * 2, 0.006, T * 0.9),
                            (-W / 2 - s, y, T / 2), emas))
    # bingkai emas tipis di sampul depan
    zt = T + 0.0006
    for ukuran, pos in [((W - 0.03, 0.003, 0.0012), (0, L / 2 - 0.018, zt)),
                        ((W - 0.03, 0.003, 0.0012), (0, -L / 2 + 0.018, zt)),
                        ((0.003, L - 0.036, 0.0012), (W / 2 - 0.015, 0, zt)),
                        ((0.003, L - 0.036, 0.0012), (-W / 2 + 0.015, 0, zt))]:
        bagian.append(balok("bingkai", ukuran, pos, emas))
    buku = gabung(bagian, "BukuUtang")

    # judul: teks diputar 180 derajat agar terbaca dari sisi depan (sisi pita),
    # lalu diubah menjadi mesh
    bpy.ops.object.text_add(location=(0, 0.03, T + 0.0005), rotation=(0, 0, math.pi))
    teks = bpy.context.active_object
    teks.data.body = JUDUL
    teks.data.align_x = 'CENTER'
    teks.data.align_y = 'CENTER'
    teks.data.size = 0.022
    teks.data.extrude = 0.0006
    teks.data.materials.append(emas)
    bpy.ops.object.convert(target='MESH')
    teks.name = "BukuUtang_Judul"

    # pita: keluar dari sela halaman di sisi depan, lalu menjuntai ke bawah
    lebar_pita = 0.012
    tebal_pita = 0.0015
    z_sela = s + tinggi_halaman * 0.55
    x_pita = W * 0.18
    keluar = 0.035
    juntai = 0.045
    pita = [
        balok("pita_dalam", (lebar_pita, 0.03, tebal_pita),
              (x_pita, L / 2 - 0.015, z_sela), pita_mat),
        balok("pita_keluar", (lebar_pita, keluar, tebal_pita),
              (x_pita, L / 2 + keluar / 2, z_sela), pita_mat),
        balok("pita_juntai", (lebar_pita, tebal_pita, juntai),
              (x_pita, L / 2 + keluar, z_sela - juntai / 2), pita_mat),
    ]
    # ujung pita berbentuk V
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=lebar_pita * 0.6, depth=0.012,
                                    location=(x_pita, L / 2 + keluar, z_sela - juntai - 0.006),
                                    rotation=(math.pi, 0, 0))
    ujung = bpy.context.active_object
    ujung.data.materials.append(pita_mat)
    pita.append(ujung)
    pita_ob = gabung(pita, "BukuUtang_Pita")
    for ob in (teks, pita_ob):
        ob.parent = buku
    return buku


def folder_skrip():
    """Folder tempat skrip ini disimpan. Saat dijalankan dari Text Editor,
    __file__ hanya berisi nama teks (misalnya "buku.py.001"), jadi jalurnya
    diambil dari teks yang sedang dibuka."""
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


def ekspor(nama_berkas, objek):
    """Ekspor hanya `objek` (beserta anak-anaknya) ke assets/models/<nama_berkas>."""
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    jalur = os.path.join(keluar, nama_berkas)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objek:
        ob.select_set(True)
        for anak in ob.children:
            anak.select_set(True)
    bpy.ops.export_scene.gltf(filepath=jalur, export_format='GLB', use_selection=True)
    print("Diekspor:", jalur)
    return jalur


# =====================================================================
# VARIAN BUKU PENGISI RUANGAN
# Hanya hiasan untuk rak dan meja kerja. Bentuk dan warnanya sengaja
# dibuat berbeda dari Buku Utang (tidak ada yang memakai pita merah).
# Semua varian dihitung sebagai satu aset C-05 bersama Buku Utang.
# =====================================================================

def terapkan(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def poligon(nama, titik, z, mat):
    """Bidang datar dari daftar titik (x, y) pada ketinggian z, menghadap ke atas."""
    luas = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(titik, titik[1:] + titik[:1]))
    if luas < 0:
        titik = titik[::-1]
    me = bpy.data.meshes.new(nama)
    me.from_pydata([(x, y, z) for x, y in titik], [], [list(range(len(titik)))])
    me.update()
    ob = bpy.data.objects.new(nama, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    return ob


def potong_persegi(poli, x0, x1, y0, y1):
    """Potong poligon cembung dengan persegi panjang (Sutherland-Hodgman)."""
    def klip(titik, di_dalam, titik_potong):
        hasil = []
        for i in range(len(titik)):
            a, b = titik[i - 1], titik[i]
            if di_dalam(b):
                if not di_dalam(a):
                    hasil.append(titik_potong(a, b))
                hasil.append(b)
            elif di_dalam(a):
                hasil.append(titik_potong(a, b))
        return hasil

    def pada_x(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0]))

    def pada_y(yc):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (yc - a[1]) / (b[1] - a[1]), yc)

    for di_dalam, titik_potong in ((lambda q: q[0] >= x0, pada_x(x0)),
                                   (lambda q: q[0] <= x1, pada_x(x1)),
                                   (lambda q: q[1] >= y0, pada_y(y0)),
                                   (lambda q: q[1] <= y1, pada_y(y1))):
        poli = klip(poli, di_dalam, titik_potong)
        if len(poli) < 3:
            return []
    return poli


def teks_datar(isi, ukuran, posisi, mat):
    bpy.ops.object.text_add(location=posisi)
    t = bpy.context.active_object
    t.data.body = isi
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    t.data.size = ukuran
    t.data.extrude = 0.0003
    t.data.materials.append(mat)
    bpy.ops.object.convert(target='MESH')
    return t


def selesaikan(bagian, nama, putar=True):
    """Gabungkan, lalu putar 180 derajat agar sampul terbaca dari sisi depan (+Y),
    sama seperti Buku Utang. Titik asal tetap di tengah alas."""
    ob = gabung(bagian, nama)
    if putar:
        ob.rotation_euler.z = math.pi
        terapkan(ob)
    return ob


def buku_tulis_batik(nama, warna1, warna2):
    """Buku tulis tipis bersampul motif parang sederhana: pita diagonal 45 derajat."""
    W, L, T, s = 0.165, 0.21, 0.008, 0.0008
    putih = bahan("Sampul_Putih", (0.93, 0.93, 0.90), kasar=0.7)
    kertas = bahan("Kertas_Buku_Tulis", (0.95, 0.94, 0.88), kasar=0.9)
    m1 = bahan(nama + "_Warna1", warna1, kasar=0.6)
    m2 = bahan(nama + "_Warna2", warna2, kasar=0.6)
    abu = bahan("Garis_Label", (0.45, 0.45, 0.50), kasar=0.8)
    bagian = [
        balok("sampul_bawah", (W, L, s), (0, 0, s / 2), putih),
        balok("halaman", (W - 0.004, L - 0.004, T - 2 * s), (0.001, 0, T / 2), kertas),
        balok("sampul_atas", (W, L, s), (0, 0, T - s / 2), putih),
        balok("punggung", (0.0016, L, T), (-W / 2 - 0.0008, 0, T / 2), m1),
    ]
    # pita diagonal: lebar, warna (None = celah putih)
    pola = [(0.020, m1), (0.007, None), (0.009, m2), (0.007, None)]
    periode = sum(lebar for lebar, _ in pola)
    M = W + L
    c = -(W + L) / 2 - periode
    zt = T + 0.0002
    while c < (W + L) / 2:
        for lebar, mat in pola:
            if mat is not None:
                quad = [(c - M, -M), (c + M, M), (c + lebar + M, M), (c + lebar - M, -M)]
                hasil = potong_persegi(quad, -W / 2, W / 2, -L / 2, L / 2)
                if hasil:
                    bagian.append(poligon("motif", hasil, zt, mat))
            c += lebar
    # label nama di kiri atas sampul, dengan tiga garis
    lx0, lx1, ly0, ly1 = -0.062, 0.028, 0.028, 0.078
    bagian.append(poligon("label", [(lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1)], zt + 0.0003, putih))
    for y in (0.040, 0.052, 0.064):
        bagian.append(poligon("garis", [(lx0 + 0.006, y), (lx1 - 0.006, y),
                                        (lx1 - 0.006, y + 0.0012), (lx0 + 0.006, y + 0.0012)],
                              zt + 0.0005, abu))
    bagian.append(poligon("bingkai_label",
                          [(lx0 - 0.002, ly0 - 0.002), (lx1 + 0.002, ly0 - 0.002),
                           (lx1 + 0.002, ly1 + 0.002), (lx0 - 0.002, ly1 + 0.002)], zt + 0.0002, abu))
    return selesaikan(bagian, nama)


def buku_spiral(nama, warna):
    """Buku catatan berjilid spiral di sisi kiri."""
    W, L, T, s = 0.15, 0.21, 0.010, 0.0012
    sampul = bahan(nama + "_Sampul", warna, kasar=0.75)
    kertas = bahan("Kertas_Buku_Tulis", (0.95, 0.94, 0.88), kasar=0.9)
    kawat = bahan("Kawat_Hitam", (0.05, 0.06, 0.08), logam=0.8, kasar=0.4)
    bagian = [
        balok("sampul_bawah", (W, L, s), (0, 0, s / 2), sampul),
        balok("halaman", (W - 0.006, L - 0.004, T - 2 * s), (0.002, 0, T / 2), kertas),
        balok("sampul_atas", (W, L, s), (0, 0, T - s / 2), sampul),
    ]
    jumlah = 20
    for i in range(jumlah):
        y = -L / 2 + 0.012 + i * (L - 0.024) / (jumlah - 1)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0065, minor_radius=0.0009,
                                         major_segments=16, minor_segments=6,
                                         location=(-W / 2 + 0.004, y, T / 2),
                                         rotation=(math.pi / 2, 0, 0))
        cincin = bpy.context.active_object
        cincin.data.materials.append(kawat)
        bagian.append(cincin)
    return selesaikan(bagian, nama)


def buku_kotak(nama, warna, warna_garis, judul="CATATAN"):
    """Buku tulis besar bersampul kotak-kotak dengan pita gelap dan judul di bawah."""
    W, L, T, s = 0.18, 0.24, 0.007, 0.0008
    dasar = bahan(nama + "_Dasar", warna, kasar=0.6)
    gelap = bahan(nama + "_Garis", warna_garis, kasar=0.6)
    terang = bahan("Garis_Terang", (0.85, 0.80, 0.72), kasar=0.6)
    pita = bahan("Pita_Judul_Gelap", (0.10, 0.03, 0.03), kasar=0.6)
    hijau = bahan("Lambang_Hijau", (0.20, 0.55, 0.25), kasar=0.5)
    perak = bahan("Lambang_Perak", (0.80, 0.80, 0.82), logam=0.9, kasar=0.3)
    kertas = bahan("Kertas_Buku_Tulis", (0.95, 0.94, 0.88), kasar=0.9)
    bagian = [
        balok("sampul_bawah", (W, L, s), (0, 0, s / 2), dasar),
        balok("halaman", (W - 0.004, L - 0.004, T - 2 * s), (0.001, 0, T / 2), kertas),
        balok("sampul_atas", (W, L, s), (0, 0, T - s / 2), dasar),
    ]
    zt = T + 0.0002
    jarak = 0.04
    k = -W / 2 + 0.01
    while k < W / 2:  # garis tegak
        bagian.append(poligon("tegak", [(k, -L / 2), (k + 0.012, -L / 2), (k + 0.012, L / 2), (k, L / 2)], zt, gelap))
        if k + 0.026 < W / 2:
            bagian.append(poligon("tegak_tipis", [(k + 0.024, -L / 2), (k + 0.0255, -L / 2),
                                                  (k + 0.0255, L / 2), (k + 0.024, L / 2)], zt + 0.0002, terang))
        k += jarak
    k = -L / 2 + 0.01
    while k < L / 2:  # garis mendatar
        bagian.append(poligon("datar", [(-W / 2, k), (W / 2, k), (W / 2, k + 0.012), (-W / 2, k + 0.012)], zt + 0.0001, gelap))
        k += jarak
    # pita gelap dan judul di bagian bawah sampul
    by0, by1 = -L / 2 + 0.015, -L / 2 + 0.06
    bagian.append(poligon("pita_judul", [(-W / 2, by0), (W / 2, by0), (W / 2, by1), (-W / 2, by1)], zt + 0.0004, pita))
    bagian.append(teks_datar(judul, 0.026, (0.0, (by0 + by1) / 2, zt + 0.0006), terang))
    # lambang perisai sederhana
    tepi = [(-0.032, 0.075), (0.032, 0.075), (0.032, 0.035), (0.0, -0.002), (-0.032, 0.035)]
    isi = [(x * 0.82, 0.037 + (y - 0.037) * 0.82) for x, y in tepi]
    bagian.append(poligon("perisai_tepi", tepi, zt + 0.0004, perak))
    bagian.append(poligon("perisai_isi", isi, zt + 0.0006, hijau))
    return selesaikan(bagian, nama)


def buku_tabungan(nama, warna, sudut=70):
    """Buku tabungan kecil yang terbuka; separuh atas berdiri miring."""
    W, P, T = 0.09, 0.07, 0.0025
    sampul = bahan(nama + "_Halaman", warna, kasar=0.8)
    tinta = bahan("Tinta_Biru_Tua", (0.25, 0.33, 0.45), kasar=0.8)

    def separuh(y_tengah):
        bag = [balok("lembar", (W, P, T), (0, y_tengah, T / 2), sampul)]
        for i in range(6):
            y = y_tengah - P / 2 + 0.010 + i * 0.009
            bag.append(balok("baris", (W - 0.012, 0.0007, 0.0003), (0, y, T + 0.00015), tinta))
        for x in (-0.018, 0.016):
            bag.append(balok("kolom", (0.0006, P - 0.012, 0.0003), (x, y_tengah, T + 0.00015), tinta))
        return bag

    bawah = gabung(separuh(-P / 2), nama + "_bawah")
    atas = gabung(separuh(P / 2), nama + "_atas")
    atas.rotation_euler.x = math.radians(sudut)
    terapkan(atas)
    return gabung([bawah, atas], nama)


def buku_tebal(nama, tebal, tinggi, dalam, warna):
    """Buku bersampul keras yang berdiri di rak, punggung menghadap depan (+Y)."""
    sampul = bahan(nama + "_Sampul", warna, kasar=0.7)
    kertas = bahan("Kertas_Tua", (0.88, 0.83, 0.68), kasar=0.9)
    emas = bahan("Tinta_Emas", (0.85, 0.65, 0.22), logam=0.9, kasar=0.35)
    label = bahan("Label_Punggung", (0.12, 0.10, 0.08), kasar=0.6)
    s = 0.003
    bagian = [
        balok("sampul_kiri", (s, dalam, tinggi), (-tebal / 2 + s / 2, 0, tinggi / 2), sampul),
        balok("sampul_kanan", (s, dalam, tinggi), (tebal / 2 - s / 2, 0, tinggi / 2), sampul),
        balok("punggung", (tebal, s, tinggi), (0, dalam / 2 - s / 2, tinggi / 2), sampul),
        balok("halaman", (tebal - 2 * s, dalam - 2 * s, tinggi - 0.008), (0, -s / 2, tinggi / 2), kertas),
        balok("label", (tebal * 0.7, 0.001, 0.035), (0, dalam / 2 + 0.0005, tinggi * 0.62), label),
    ]
    for z in (tinggi * 0.12, tinggi * 0.88):
        bagian.append(balok("garis_emas", (tebal + 0.0004, 0.001, 0.005), (0, dalam / 2 + 0.0005, z), emas))
    return selesaikan(bagian, nama, putar=False)


def buat_varian():
    daftar = [
        buku_tulis_batik("BukuTulis_Merah", (0.60, 0.06, 0.06), (0.85, 0.45, 0.30)),
        buku_tulis_batik("BukuTulis_Hijau", (0.08, 0.35, 0.12), (0.70, 0.72, 0.15)),
        buku_tulis_batik("BukuTulis_Biru", (0.06, 0.30, 0.65), (0.35, 0.65, 0.90)),
        buku_tulis_batik("BukuTulis_Ungu", (0.40, 0.08, 0.35), (0.75, 0.55, 0.80)),
        buku_spiral("BukuSpiral_BiruMuda", (0.70, 0.82, 0.92)),
        buku_kotak("BukuKotak_Merah", (0.55, 0.08, 0.08), (0.25, 0.03, 0.03)),
        buku_tabungan("BukuTabungan", (0.72, 0.84, 0.90)),
        buku_tebal("BukuRak_Hijau", 0.035, 0.24, 0.17, (0.08, 0.25, 0.16)),
        buku_tebal("BukuRak_Coklat", 0.050, 0.27, 0.19, (0.35, 0.20, 0.10)),
        buku_tebal("BukuRak_Biru", 0.030, 0.22, 0.16, (0.08, 0.12, 0.35)),
        buku_tebal("BukuRak_Marun", 0.045, 0.26, 0.18, (0.40, 0.06, 0.10)),
    ]
    # tata letak hanya untuk pratinjau di Blender; posisi ini tidak ikut diekspor
    posisi = [(0.26, 0.15), (0.45, 0.15), (0.64, 0.15), (0.83, 0.15),
              (0.26, -0.13), (0.45, -0.14), (0.64, -0.16), 
              (0.80, -0.16), (0.86, -0.16), (0.915, -0.16), (0.97, -0.16)]
    for ob, (x, y) in zip(daftar, posisi):
        ob.location = (x, y, 0)
    return daftar


def nama_berkas(nama_objek):
    """BukuTulis_Merah -> buku_tulis_merah"""
    pisah = re.sub(r"(?<!^)(?=[A-Z])", "_", nama_objek).lower()
    return re.sub(r"_+", "_", pisah)


def ringkasan():
    print("Ukuran Buku Utang (m): %.2f x %.2f x %.2f" % (LEBAR, PANJANG, TEBAL_BUKU))
    for ob in bpy.data.objects:
        if ob.parent is None:
            print("  %-20s dimensi %s" % (ob.name, tuple(round(v, 3) for v in ob.dimensions)))


if __name__ == "__main__":
    kosongkan_adegan()
    utang = buat_buku()
    ekspor("buku.glb", [utang])
    varian = buat_varian()
    # setiap varian diekspor ke berkasnya sendiri, diletakkan di titik nol
    for ob in varian:
        posisi_pratinjau = ob.location.copy()
        ob.location = (0, 0, 0)
        ekspor(nama_berkas(ob.name) + ".glb", [ob])
        ob.location = posisi_pratinjau
    ringkasan()
