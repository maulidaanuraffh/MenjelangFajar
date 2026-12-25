# C-02 Meja kerja - Sebelum Ayam Berkokok (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Daun meja, kaki, dan tiga laci disusun dengan perulangan. Kolong meja
# setinggi 0,6 m supaya Ucil yang merunduk (tinggi tumbukan 0,55 m) bisa
# masuk mengambil sapu lidi. Varian kecil untuk ruang tengah dan dapur.
#
# Cara pakai: Blender > Scripting > Open meja.py > Run Script.
# Hasil: assets/models/meja.glb (meja kerja) dan meja_kecil.glb.
# Satuan meter, titik asal di tengah alas.
# Laci (MejaKerja_Laci_1..3) adalah objek terpisah, bisa ditarik di sumbu Y.

import bpy
import os
from mathutils import Matrix

TINGGI = 0.78
TEBAL_DAUN = 0.04
KOLONG = 0.60          # tinggi bebas di bawah rok meja
JUMLAH_LACI = 3


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials):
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


def buat_meja(nama, lebar, dalam, tinggi, laci=True):
    kayu = bahan("Kayu_Jati", (0.30, 0.16, 0.07), kasar=0.55)
    kayu_tua = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    kuningan = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)

    bawah_daun = tinggi - TEBAL_DAUN
    bagian = [balok("daun", (lebar, dalam, TEBAL_DAUN), (0, 0, tinggi - TEBAL_DAUN / 2), kayu)]

    # rok meja di depan dan belakang, berhenti tepat di atas kolong
    tinggi_rok = bawah_daun - KOLONG
    for y in (dalam / 2 - 0.03, -dalam / 2 + 0.03):
        bagian.append(balok("rok", (lebar - 0.08, 0.02, tinggi_rok),
                            (0, y, KOLONG + tinggi_rok / 2), kayu_tua))

    lebar_lemari = lebar * 0.32 if laci else 0
    k = 0.05  # sisi kaki
    if laci:
        # lemari laci di sisi kanan, dari lantai sampai bawah daun
        x_lemari = lebar / 2 - lebar_lemari / 2 - 0.02
        bagian.append(balok("lemari_laci", (lebar_lemari, dalam - 0.06, bawah_daun),
                            (x_lemari, 0, bawah_daun / 2), kayu_tua))
        kaki_x = [-lebar / 2 + 0.04]
    else:
        kaki_x = [-lebar / 2 + 0.04, lebar / 2 - 0.04]
    for x in kaki_x:
        for y in (-dalam / 2 + 0.04, dalam / 2 - 0.04):
            bagian.append(balok("kaki", (k, k, bawah_daun), (x, y, bawah_daun / 2), kayu))
    meja = gabung(bagian, nama)

    laci_ob = []
    if laci:
        tinggi_laci = (bawah_daun - 0.04) / JUMLAH_LACI
        y_depan = (dalam - 0.06) / 2 + 0.01
        for i in range(JUMLAH_LACI):
            z = 0.02 + tinggi_laci * (i + 0.5)
            muka = balok("muka", (lebar_lemari - 0.03, 0.02, tinggi_laci - 0.02),
                         (x_lemari, y_depan, z), kayu)
            gagang = balok("gagang", (0.10, 0.02, 0.015), (x_lemari, y_depan + 0.02, z), kuningan)
            ob = gabung([muka, gagang], "%s_Laci_%d" % (nama, i + 1))
            ob.parent = meja
            laci_ob.append(ob)
    return meja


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


def ekspor(nama_berkas, objek):
    """Ekspor hanya `objek` beserta anak-anaknya."""
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    jalur = os.path.join(keluar, nama_berkas)
    bpy.ops.object.select_all(action='DESELECT')
    objek.select_set(True)
    for anak in objek.children:
        anak.select_set(True)
    bpy.ops.export_scene.gltf(filepath=jalur, export_format='GLB', use_selection=True)
    print("Diekspor:", jalur)


if __name__ == "__main__":
    kosongkan_adegan()
    kerja = buat_meja("MejaKerja", 1.40, 0.70, TINGGI, laci=True)
    kecil = buat_meja("MejaKecil", 0.90, 0.55, 0.75, laci=False)
    for ob in bpy.data.objects:
        if ob.parent is None:
            print("  %-12s dimensi %s" % (ob.name, tuple(round(v, 3) for v in ob.dimensions)))
    ekspor("meja.glb", kerja)
    ekspor("meja_kecil.glb", kecil)
    kecil.location = (1.4, 0, 0)   # digeser setelah ekspor, hanya untuk pratinjau
