# C-03 Jendela berkait - Sebelum Ayam Berkokok (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Kusen dan dua daun jendela disusun dari balok. Engsel dan kait dibuat
# terpisah supaya dapat digerakkan di Godot. Ambang 0,7 m dari lantai,
# kait 2,7 m (diraih dengan melompat dari dingklik). Jalan keluar level 3
# di sisi timur ruang kerja. Varian pasif (jendela_kecil.glb) dipakai di
# kamar, dapur, ruang tengah, dan gudang yang lubang dindingnya 1 x 1,1 m.
#
# Cara pakai: Blender > Scripting > Open jendela.py > Run Script.
# Hasil: assets/models/jendela.glb dan jendela_kecil.glb. Satuan meter, titik asal di lantai, tengah kusen.
#
# Struktur objek:
#   Jendela_Kusen
#   Jendela_Engsel_Kiri / Jendela_Engsel_Kanan   empty, putar sumbu Z (Godot: Y)
#     Jendela_Daun_Kiri / Jendela_Daun_Kanan
#   Jendela_Kait_Poros                            empty, putar sumbu Y Blender
#     Jendela_Kait

import bpy
import math
import os
from mathutils import Matrix, Vector

AMBANG = 0.70        # tinggi ambang bawah dari lantai
TINGGI_KAIT = 2.70
LEBAR = 0.90         # lebar bukaan
ATAS = 2.90          # tinggi ambang atas
KUSEN = 0.07         # lebar batang kusen
TEBAL_KUSEN = 0.12   # tebal kusen (arah Y)
TEBAL_DAUN = 0.035


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def bahan(nama, warna, logam=0.0, kasar=0.6, alfa=1.0):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Metallic"].default_value = logam
    bsdf.inputs["Roughness"].default_value = kasar
    if alfa < 1.0:
        bsdf.inputs["Alpha"].default_value = alfa
        m.blend_method = 'BLEND'
    m.diffuse_color = (*warna, alfa)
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


def empty(nama, posisi):
    bpy.ops.object.empty_add(type='ARROWS', location=posisi)
    e = bpy.context.active_object
    e.name = nama
    e.empty_display_size = 0.1
    return e


def pindah_asal(ob, titik):
    """Pindahkan titik asal objek ke `titik` tanpa menggeser bentuknya."""
    ob.data.transform(Matrix.Translation(-Vector(titik)))
    ob.location = titik


def jadikan_anak(anak, induk):
    anak.data.transform(Matrix.Translation(anak.location - induk.location))
    anak.location = (0, 0, 0)
    anak.parent = induk


def buat_jendela(lebar=LEBAR, ambang=AMBANG, atas=ATAS, tinggi_kait=TINGGI_KAIT, palang=3):
    kayu = bahan("Kayu_Kusen", (0.25, 0.14, 0.07), kasar=0.6)
    cat = bahan("Cat_Hijau_Daun", (0.12, 0.30, 0.20), kasar=0.5)
    kaca = bahan("Kaca", (0.55, 0.70, 0.75), kasar=0.05, alfa=0.35)
    besi = bahan("Besi_Hitam", (0.05, 0.05, 0.05), logam=0.8, kasar=0.4)

    W, z0, z1, k, t = lebar, ambang, atas, KUSEN, TEBAL_KUSEN
    H = z1 - z0
    kusen = gabung([
        balok("ambang_bawah", (W + 2 * k, t + 0.04, k), (0, 0.02, z0 - k / 2), kayu),
        balok("ambang_atas", (W + 2 * k, t, k), (0, 0, z1 + k / 2), kayu),
        balok("tiang_kiri", (k, t, H), (-W / 2 - k / 2, 0, z0 + H / 2), kayu),
        balok("tiang_kanan", (k, t, H), (W / 2 + k / 2, 0, z0 + H / 2), kayu),
    ], "Jendela_Kusen")

    # dua daun, masing-masing bingkai + kaca + jeruji tengah, disusun dengan perulangan
    lebar_daun = W / 2
    yd = t / 2 - TEBAL_DAUN / 2   # rata dengan sisi luar kusen
    b = 0.05
    for sisi, nama in ((-1, "Kiri"), (1, "Kanan")):
        xc = sisi * lebar_daun / 2
        bagian = [
            balok("atas", (lebar_daun, TEBAL_DAUN, b), (xc, yd, z1 - b / 2), cat),
            balok("bawah", (lebar_daun, TEBAL_DAUN, b), (xc, yd, z0 + b / 2), cat),
            balok("tepi_luar", (b, TEBAL_DAUN, H), (xc + sisi * (lebar_daun / 2 - b / 2), yd, z0 + H / 2), cat),
            balok("tepi_dalam", (b, TEBAL_DAUN, H), (xc - sisi * (lebar_daun / 2 - b / 2), yd, z0 + H / 2), cat),
        ]
        lembar = balok("kaca", (lebar_daun - 2 * b, 0.006, H - 2 * b), (xc, yd, z0 + H / 2), kaca)
        for i in range(1, palang + 1):  # palang mendatar
            bagian.append(balok("palang", (lebar_daun - 2 * b, TEBAL_DAUN * 0.7, 0.025),
                                (xc, yd, z0 + H * i / (palang + 1)), cat))
        daun = gabung(bagian, "Jendela_Daun_" + nama)
        poros = empty("Jendela_Engsel_" + nama, (sisi * W / 2, t / 2, z0 + H / 2))
        jadikan_anak(daun, poros)
        lembar.name = "Jendela_Kaca_" + nama  # dipisah supaya di Godot tidak menghalangi cahaya
        jadikan_anak(lembar, poros)
        for z in (z0 + 0.25, z1 - 0.25):  # pelat engsel menempel di kusen
            kusen_engsel = balok("engsel", (0.02, 0.03, 0.08), (sisi * (W / 2 + 0.005), t / 2 + 0.01, z), besi)
            kusen.select_set(False)
            kusen = gabung([kusen, kusen_engsel], "Jendela_Kusen")

    # kait: palang besi berporos di daun kanan, menahan daun kiri
    poros_kait = empty("Jendela_Kait_Poros", (0.04, t / 2 + 0.02, tinggi_kait))
    kait = gabung([
        balok("palang_kait", (0.14, 0.012, 0.018), (-0.03, t / 2 + 0.02, tinggi_kait), besi),
        balok("pegangan", (0.012, 0.03, 0.012), (-0.09, t / 2 + 0.035, tinggi_kait), besi),
    ], "Jendela_Kait")
    jadikan_anak(kait, poros_kait)
    return kusen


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
    for berkas, ukuran in (
        ("jendela.glb", {}),
        ("jendela_kecil.glb", dict(lebar=0.86, ambang=0.97, atas=1.93, tinggi_kait=1.45, palang=1)),
    ):
        kosongkan_adegan()
        for sisa in list(bpy.data.objects):
            bpy.data.objects.remove(sisa)
        buat_jendela(**ukuran)
        for ob in bpy.data.objects:
            print("  %-22s dimensi %s" % (ob.name, tuple(round(v, 3) for v in ob.dimensions)))
        ekspor(berkas)
