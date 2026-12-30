# C-08 Atap joglo sirap kayu - Menjelang Fajar (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Atap rumah Juragan dan gudang. Bagian tepinya landai dan bagian tengahnya curam seperti
# joglo. Tiap bagian atap cukup ditulis sebagai persegi panjang tepinya. Bagian yang tertutup
# atap lain dipotong otomatis, sehingga pertemuan atap rumah yang berbentuk L tetap rapi.
# Papan sirapnya disusun baris demi baris dengan perulangan, lalu diberi bubungan, mahkota,
# lisplang, dan kayu usuk di bawah teritis.
#
# Cara pakai: Blender > Scripting > Open atap.py > Run Script.
# Hasil: assets/models/atap.glb. Satuan meter, koordinatnya sama dengan denah level,
# jadi model dipasang di titik (0, 0, 0). Sumbu Z denah menjadi -Y di Blender.
# Objek berakhiran _Bayangan tidak digambar, hanya menjatuhkan bayangan (AtapRumah.cs).

import bpy
import bmesh
import math
import os
import random

TERITIS = 0.9         # panjang atap di luar dinding
# (mulai dari jarak berapa ke dalam, kemiringan dalam derajat), makin ke tengah makin curam
KEMIRINGAN_BANGUNAN = {
    "Atap_Rumah": [(0.0, 24.0), (3.6, 47.0)],
    "Atap_Gudang": [(0.0, 24.0), (2.1, 47.0)],
}
LEBAR_SIRAP = 0.2
PANJANG_SIRAP = 0.4
GELOMBANG = 0.0       # isi 0.035 untuk genteng tanah liat
TUMPANG = 0.03        # ujung sirap naik di atas baris bawahnya
WARNA = [(0.070, 0.050, 0.036), (0.056, 0.041, 0.030), (0.085, 0.062, 0.045)]
WARNA_BUBUNGAN = (0.040, 0.028, 0.020)
T = TERITIS

# (x kiri, x kanan, z utara, z selatan) sisi luar dinding ditambah teritis.
# Sayap barat sengaja diteruskan ke bawah atap utama supaya ujungnya tidak menonjol.
BANGUNAN = {
    "Atap_Rumah": [(11.0 - T, 23.0 + T, 6.5 - T, 24.5 + T),
                   (4.5 - T, 21.0, 15.5 - T, 23.5 + T),
                   (7.5 - T, 17.0, 13.0 - T, 18.0)],
    "Atap_Gudang": [(1.0 - T, 7.0 + T, -11.5 - T, -5.0 + T)],
}


def tinggi(h):
    """Ketinggian atap di atas tepinya, h = jarak mendatar dari tepi."""
    total = 0.0
    for i, (mulai, derajat) in enumerate(KEMIRINGAN):
        akhir = KEMIRINGAN[i + 1][0] if i + 1 < len(KEMIRINGAN) else math.inf
        if h > mulai or i == 0:
            total += (min(h, akhir) - mulai) * math.tan(math.radians(derajat))
    return total


KEMIRINGAN = []       # kemiringan bangunan yang sedang dibuat, diisi buat_atap()
TINGGI_TEPI = 0.0
EPS = 1e-6


def kosongkan_adegan():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for kumpulan in (bpy.data.meshes, bpy.data.materials):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def bahan(nama, warna, kasar=0.85):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*warna, 1.0)
    return m


# --- denah atap: jarak h dari tepi menentukan tinggi, garis ditulis a*x + b*z + c >= 0 ---

def sisi(limasan):
    """Empat bidang atap; tiap bidang adalah h = a*x + b*z + c."""
    x0, x1, z0, z1 = limasan
    return [(1, 0, -x0), (-1, 0, x1), (0, 1, -z0), (0, -1, z1)]


def kurang(p, q):
    return tuple(i - j for i, j in zip(p, q))


def nilai(g, titik):
    return g[0] * titik[0] + g[1] * titik[1] + g[2]


def potong(poligon, g):
    """Sisakan bagian poligon cembung yang memenuhi g >= 0."""
    hasil = []
    for i, p in enumerate(poligon):
        q = poligon[(i + 1) % len(poligon)]
        a, b = nilai(g, p), nilai(g, q)
        if a >= -EPS:
            hasil.append(p)
        if (a > EPS and b < -EPS) or (a < -EPS and b > EPS):
            t = a / (a - b)
            hasil.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return hasil


def luas(poligon):
    return abs(sum(p[0] * q[1] - q[0] * p[1]
                   for p, q in zip(poligon, poligon[1:] + poligon[:1]))) / 2


def bagian_terlihat(limasan, bidang, lain):
    """Poligon satu bidang setelah dikurangi daerah yang tertutup limasan lain."""
    x0, x1, z0, z1 = limasan
    utuh = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for s in sisi(limasan):
        utuh = potong(utuh, kurang(s, bidang)) if s != bidang else utuh
    potongan = [utuh]
    for tetangga in lain:
        berikutnya = []
        for poligon in potongan:
            dalam = poligon
            for s in sisi(tetangga):
                lebih_tinggi = kurang(s, bidang)
                luar = potong(dalam, tuple(-v for v in lebih_tinggi))
                if len(luar) > 2 and luas(luar) > 1e-3:
                    berikutnya.append(luar)
                dalam = potong(dalam, lebih_tinggi)
                if len(dalam) < 3:
                    break
        potongan = berikutnya
    return potongan


def tertutup(titik, h, lain):
    return any(min(nilai(s, titik) for s in sisi(t)) > h + 1e-3 for t in lain)


def garis_terlihat(a, b, lain, langkah=0.05):
    """Bagian ruas (x, z, h) yang tidak tertutup limasan lain."""
    n = max(1, round(math.dist(a, b) / langkah))
    titik = [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(n + 1)]
    ruas, mulai = [], None
    for i in range(n):
        tengah = tuple((titik[i][k] + titik[i + 1][k]) / 2 for k in range(3))
        if tertutup(tengah[:2], tengah[2], lain):
            if mulai is not None:
                ruas.append((mulai, titik[i]))
                mulai = None
        elif mulai is None:
            mulai = titik[i]
    if mulai is not None:
        ruas.append((mulai, titik[n]))
    return ruas


# --- bentuk ---------------------------------------------------------------

def baris_sirap(sampai):
    """Batas tiap baris sirap. Baris di bagian curam lebih rapat jika dilihat dari atas."""
    h = 0.0
    while h < sampai:
        derajat = [d for mulai, d in KEMIRINGAN if h >= mulai - EPS][-1]
        berikut = h + PANJANG_SIRAP * math.cos(math.radians(derajat))
        patah = [mulai for mulai, _ in KEMIRINGAN if h + EPS < mulai < berikut]
        berikut = patah[0] if patah else berikut
        yield h, berikut
        h = berikut


def sirap(bm, bidang, poligon, acak):
    """Lembar sirap di atas satu poligon denah."""
    a, b, _ = bidang
    sepanjang_x = a == 0
    us = [p[0] if sepanjang_x else p[1] for p in poligon]
    hs = [nilai(bidang, p) for p in poligon]
    lembar = bmesh.new()

    def titik(u, h, naik):
        c = bidang[2]
        x, z = (u, (h - c) / b) if sepanjang_x else ((h - c) / a, u)
        return lembar.verts.new((x, -z, TINGGI_TEPI + tinggi(h) + naik))

    kolom0, kolom1 = math.floor(min(us) / LEBAR_SIRAP), math.ceil(max(us) / LEBAR_SIRAP)
    for h0, h1 in baris_sirap(max(hs)):
        if h1 < min(hs):
            continue
        for k in range(kolom0, kolom1):
            corak = acak.choice((0, 0, 1, 2))
            u0, um, u1 = ((k + g) * LEBAR_SIRAP for g in (0, 0.5, 1))
            bawah = [titik(u0, h0, TUMPANG), titik(um, h0, TUMPANG + GELOMBANG), titik(u1, h0, TUMPANG)]
            atas = [titik(u0, h1, 0), titik(um, h1, GELOMBANG), titik(u1, h1, 0)]
            kaki = [titik(u0, h0, 0), titik(um, h0, GELOMBANG), titik(u1, h0, 0)]
            for i in range(2):
                for f in ((bawah[i], bawah[i + 1], atas[i + 1], atas[i]),
                          (kaki[i], kaki[i + 1], bawah[i + 1], bawah[i])):
                    lembar.faces.new(f).material_index = corak

    # rapikan ke bentuk poligon dengan bidang potong tegak
    tengah = [sum(p[k] for p in poligon) / len(poligon) for k in (0, 1)]
    for p, q in zip(poligon, poligon[1:] + poligon[:1]):
        normal = (q[1] - p[1], p[0] - q[0])
        if math.hypot(*normal) < 1e-4:
            continue
        if (tengah[0] - p[0]) * normal[0] + (tengah[1] - p[1]) * normal[1] > 0:
            normal = (-normal[0], -normal[1])
        bmesh.ops.bisect_plane(lembar, geom=lembar.verts[:] + lembar.edges[:] + lembar.faces[:],
                               plane_co=(p[0], -p[1], 0), plane_no=(normal[0], -normal[1], 0), clear_outer=True)
    lembar.normal_update()
    for f in lembar.faces:
        if f.normal.z < -1e-4:
            f.normal_flip()
    data = bpy.data.meshes.new("lembar")
    lembar.to_mesh(data)
    lembar.free()
    bm.from_mesh(data)
    bpy.data.meshes.remove(data)


def batang(bm, a, b, lebar, atas, bawah, mat):
    """Balok sepanjang ruas (x, z, h), dipakai untuk bubungan dan lisplang."""
    p, q = ((t[0], -t[1], TINGGI_TEPI + tinggi(t[2])) for t in (a, b))
    dx, dy = q[0] - p[0], q[1] - p[1]
    panjang = math.hypot(dx, dy)
    nx, ny = -dy / panjang * lebar / 2, dx / panjang * lebar / 2
    ujung = []
    for t in (p, q):
        ujung.append([bm.verts.new((t[0] + s * nx, t[1] + s * ny, t[2] + z))
                      for s, z in ((-1, bawah), (-0.55, atas), (0.55, atas), (1, bawah))])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((ujung[0][i], ujung[0][j], ujung[1][j], ujung[1][i])).material_index = mat
    bm.faces.new(ujung[0][::-1]).material_index = mat
    bm.faces.new(ujung[1]).material_index = mat


def potong_di_patahan(a, b):
    """Pecah ruas jurai di jarak tempat kemiringan atap berubah."""
    batas = [0.0, 1.0]
    for mulai, _ in KEMIRINGAN[1:]:
        if (a[2] - mulai) * (b[2] - mulai) < 0:
            batas.append((mulai - a[2]) / (b[2] - a[2]))
    batas.sort()
    titik = [tuple(a[k] + (b[k] - a[k]) * s for k in range(3)) for s in batas]
    return list(zip(titik, titik[1:]))


def mahkota(bm, titik, mat):
    """Hiasan di ujung bubungan, dari cincin segi empat yang mengecil."""
    x, y, z = titik[0], -titik[1], TINGGI_TEPI + tinggi(titik[2])
    cincin = []
    for r, naik in ((0.20, 0.0), (0.20, 0.20), (0.11, 0.26), (0.15, 0.40), (0.09, 0.52), (0.012, 0.85)):
        cincin.append([bm.verts.new((x + sx * r, y + sy * r, z + naik)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for c0, c1 in zip(cincin, cincin[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((c0[i], c0[j], c1[j], c1[i])).material_index = mat
    bm.faces.new(cincin[-1]).material_index = mat


def usuk(bm, a, b, bidang, lain, mat):
    """Deretan kayu usuk di bawah teritis, terlihat oleh Ucil dari bawah."""
    n = max(1, round(math.dist(a, b) / 0.6))
    for i in range(1, n):
        x, z = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
        dx, dz = bidang[0], bidang[1]
        ujung = (x + dx * TERITIS, z + dz * TERITIS)
        if tertutup((x, z), 0, lain) or tertutup(ujung, TERITIS, lain):
            continue
        sx, sz = -dz * 0.03, dx * 0.03
        atas = []
        for (px, pz), h in (((x, z), 0.0), (ujung, TERITIS)):
            y = TINGGI_TEPI + tinggi(h) - 0.005
            atas.append([bm.verts.new((px + s * sx, -(pz + s * sz), y - t)) for s, t in ((-1, 0), (1, 0), (1, 0.08), (-1, 0.08))])
        for q in range(4):
            r = (q + 1) % 4
            bm.faces.new((atas[0][q], atas[0][r], atas[1][r], atas[1][q])).material_index = mat
        bm.faces.new(atas[0][::-1]).material_index = mat
        bm.faces.new(atas[1]).material_index = mat


def teritis_bayangan(bm, bidang, poligon):
    """Lembar polos selebar teritis. Di Godot hanya dipakai untuk menjatuhkan bayangan ke dinding luar."""
    tepi = potong(poligon, (-bidang[0], -bidang[1], TERITIS - bidang[2]))
    if len(tepi) > 2 and luas(tepi) > 1e-3:
        bm.faces.new([bm.verts.new((x, -z, TINGGI_TEPI + tinggi(max(0.0, nilai(bidang, (x, z)))))) for x, z in tepi])


def lisplang(bm, a, b, mat):
    p, q = ((t[0], -t[1]) for t in (a, b))
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy)
    nx, ny = -dy / n * 0.02, dx / n * 0.02
    sudut = [(p[0] - nx, p[1] - ny), (q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny), (p[0] + nx, p[1] + ny)]
    bawah = [bm.verts.new((x, y, TINGGI_TEPI - 0.13)) for x, y in sudut]
    atas = [bm.verts.new((x, y, TINGGI_TEPI + 0.04)) for x, y in sudut]
    muka = [bawah[::-1], atas] + [(bawah[i], bawah[(i + 1) % 4], atas[(i + 1) % 4], atas[i]) for i in range(4)]
    for f in muka:
        bm.faces.new(f).material_index = mat


def buat_atap(nama, daftar, mats):
    global KEMIRINGAN, TINGGI_TEPI
    KEMIRINGAN = KEMIRINGAN_BANGUNAN[nama]
    # Tepi atap diturunkan supaya permukaannya tetap di atas plafon (3,35 m) tepat di garis dinding.
    TINGGI_TEPI = 3.38 - tinggi(TERITIS)
    acak = random.Random(nama)
    bm, bayangan = bmesh.new(), bmesh.new()
    for i, limasan in enumerate(daftar):
        lain = daftar[:i] + daftar[i + 1:]
        x0, x1, z0, z1 = limasan
        for bidang in sisi(limasan):
            for poligon in bagian_terlihat(limasan, bidang, lain):
                sirap(bm, bidang, poligon, acak)
                teritis_bayangan(bayangan, bidang, poligon)

        s = min(x1 - x0, z1 - z0) / 2
        if x1 - x0 >= z1 - z0:
            r0, r1 = (x0 + s, z0 + s, s), (x1 - s, z0 + s, s)
            jurai = [((x0, z0, 0), r0), ((x0, z1, 0), r0), ((x1, z0, 0), r1), ((x1, z1, 0), r1)]
        else:
            r0, r1 = (x0 + s, z0 + s, s), (x0 + s, z1 - s, s)
            jurai = [((x0, z0, 0), r0), ((x1, z0, 0), r0), ((x0, z1, 0), r1), ((x1, z1, 0), r1)]
        for a, b in jurai + ([(r0, r1)] if math.dist(r0, r1) > 0.01 else []):
            for p, q in garis_terlihat(a, b, lain):
                for u, v in potong_di_patahan(p, q):
                    batang(bm, u, v, 0.26, 0.14, 0.0, 4)
        puncak = [r0, r1]
        if math.dist(r0, r1) < 1.5:
            puncak = [tuple((u + v) / 2 for u, v in zip(r0, r1))]
        for r in puncak:
            if not tertutup(r[:2], r[2], lain):
                mahkota(bm, r, 4)
        tepi = [(x0, z0, 0), (x1, z0, 0), (x1, z1, 0), (x0, z1, 0)]
        for a, b in zip(tepi, tepi[1:] + tepi[:1]):
            for p, q in garis_terlihat(a, b, lain):
                lisplang(bm, p, q, 3)
        for bidang, (a, b) in zip(sisi(limasan), ((3, 0), (1, 2), (0, 1), (2, 3))):
            usuk(bm, tepi[a], tepi[b], bidang, lain, 3)

    hasil = []
    for bentuk, akhiran in ((bm, ""), (bayangan, "_Bayangan")):
        data = bpy.data.meshes.new(nama + akhiran)
        bentuk.to_mesh(data)
        bentuk.free()
        for m in mats:
            data.materials.append(m)
        ob = bpy.data.objects.new(nama + akhiran, data)
        bpy.context.collection.objects.link(ob)
        hasil.append(ob)
    return hasil


def folder_skrip():
    try:
        f = os.path.abspath(__file__)
        if os.path.isfile(f):
            return os.path.dirname(f)
    except NameError:
        pass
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
    mats = [bahan("Sirap_%d" % (i + 1), w) for i, w in enumerate(WARNA)] + [
        bahan("Lisplang_Kayu", (0.085, 0.045, 0.025)), bahan("Bubungan", WARNA_BUBUNGAN)]
    for nama, daftar in BANGUNAN.items():
        for ob in buat_atap(nama, daftar, mats):
            ob.data.calc_loop_triangles()
            print("ATAP", ob.name, "segitiga", len(ob.data.loop_triangles), "dimensi", tuple(round(v, 2) for v in ob.dimensions))
    ekspor("atap.glb")
