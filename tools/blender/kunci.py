# C-07 Kunci dan nakas berlaci - Menjelang Fajar (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Kunci besi tua bertali merah untuk pintu lorong (level 1) dan ruang kerja
# (level 2), serta nakas di samping ranjang Juragan tempat kunci itu disimpan.
#
# Cara pakai: Blender > Scripting > Open kunci.py > Run Script.
# Hasil: assets/models/kunci.glb dan nakas.glb.
# Satuan meter, titik asal di tengah alas. Depan menghadap +Y Blender = -Z Godot.
# Nakas_Laci adalah objek terpisah dan ditarik di sumbu Y.

import bpy
import math
import os
from mathutils import Matrix

LACI_Z = 0.42          # tinggi tengah laci dari lantai


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()


def bahan(nama, warna, logam=0.0, kasar=0.6):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Metallic"].default_value = logam
    bsdf.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*warna, 1.0)
    return m


def pakai(mat):
    ob = bpy.context.active_object
    ob.data.materials.append(mat)
    return ob


def balok(ukuran, posisi, mat, putar_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posisi, rotation=(0, 0, putar_z))
    ob = pakai(mat)
    ob.data.transform(Matrix.Diagonal((*ukuran, 1.0)))
    return ob


def batang(jari, panjang, posisi, mat):
    """Silinder yang rebah di sepanjang sumbu Y."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=jari, depth=panjang,
                                        location=posisi, rotation=(math.pi / 2, 0, 0))
    return pakai(mat)


def cincin(jari, tebal, posisi, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=jari, minor_radius=tebal, location=posisi,
                                     major_segments=20, minor_segments=8)
    return pakai(mat)


def gabung(bagian, nama, poros=(0, 0, 0)):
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
    return ob


def buat_kunci():
    """Kunci sepanjang 15 cm yang rebah. Gagang di -Y, gigi di +Y."""
    # Logamnya dibuat sedang supaya tetap terlihat di ruangan gelap.
    kuningan = bahan("Kunci_Kuningan", (0.85, 0.62, 0.22), logam=0.35, kasar=0.35)
    merah = bahan("Tali_Merah", (0.60, 0.06, 0.06), kasar=0.9)
    z = 0.007
    b = [cincin(0.013, 0.004, (x, y, z), kuningan) for x, y in ((-0.015, -0.040), (0.015, -0.040), (0, -0.062))]
    b.append(batang(0.005, 0.105, (0, 0.022, z), kuningan))
    b += [batang(0.008, 0.006, (0, y, z), kuningan) for y in (-0.024, -0.012, 0.074)]
    b.append(balok((0.026, 0.008, 0.006), (0.015, 0.064, z), kuningan))   # gigi
    b.append(balok((0.018, 0.008, 0.006), (0.011, 0.052, z), kuningan))
    b.append(balok((0.026, 0.008, 0.006), (0.015, 0.040, z), kuningan))
    b.append(cincin(0.008, 0.002, (0, -0.079, z), merah))
    b += [balok((0.006, 0.050, 0.003), (x, -0.108, 0.004), merah, putar) for x, putar in ((-0.006, -0.25), (0.006, 0.25))]
    return gabung(b, "Kunci")


def buat_nakas():
    """Meja samping ranjang 0,46 x 0,40 x 0,55 m dengan satu laci."""
    kayu = bahan("Kayu_Jati", (0.30, 0.16, 0.07), kasar=0.55)
    tua = bahan("Kayu_Jati_Tua", (0.20, 0.10, 0.04), kasar=0.6)
    emas = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)

    b = [balok((0.46, 0.40, 0.03), (0, 0, 0.535), kayu)]
    b += [balok((0.04, 0.04, 0.52), (x, y, 0.26), kayu) for x in (-0.20, 0.20) for y in (-0.17, 0.17)]
    b += [balok((0.02, 0.32, 0.20), (x, 0, LACI_Z), tua) for x in (-0.20, 0.20)]
    b.append(balok((0.38, 0.02, 0.20), (0, -0.17, LACI_Z), tua))
    b.append(balok((0.38, 0.34, 0.015), (0, 0, 0.3275), tua))             # alas rongga laci
    b.append(balok((0.40, 0.34, 0.02), (0, 0, 0.14), kayu))               # rak bawah
    nakas = gabung(b, "Nakas")

    b = [balok((0.35, 0.02, 0.17), (0, 0.175, LACI_Z + 0.003), kayu)]     # muka laci
    b.append(balok((0.35, 0.31, 0.012), (0, 0.01, LACI_Z - 0.074), tua))
    b += [balok((0.012, 0.31, 0.10), (x, 0.01, LACI_Z - 0.03), tua) for x in (-0.169, 0.169)]
    b.append(balok((0.35, 0.012, 0.10), (0, -0.139, LACI_Z - 0.03), tua))
    b.append(batang(0.016, 0.02, (0, 0.195, LACI_Z + 0.003), emas))
    # Lipatan kain mengangkat kunci, sehingga terlihat dari balik muka laci.
    for i, warna in enumerate(((0.62, 0.52, 0.38), (0.45, 0.10, 0.12), (0.62, 0.52, 0.38))):
        kain = bahan("Kain_Lipat_%d" % i, warna, kasar=0.95)
        b.append(balok((0.29 - 0.01 * i, 0.25 - 0.01 * i, 0.025), (0, 0.01, LACI_Z - 0.0555 + 0.025 * i), kain))
    return nakas, gabung(b, "Nakas_Laci", (0, 0, LACI_Z))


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


def ekspor(nama_berkas, *objek):
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objek:
        ob.select_set(True)
        print("  %-12s dimensi %s" % (ob.name, tuple(round(v, 3) for v in ob.dimensions)))
    bpy.ops.export_scene.gltf(filepath=os.path.join(keluar, nama_berkas), export_format='GLB', use_selection=True)


if __name__ == "__main__":
    kosongkan_adegan()
    kunci = buat_kunci()
    ekspor("kunci.glb", kunci)
    ekspor("nakas.glb", *buat_nakas())
    kunci.location = (0.5, 0, 0)   # digeser setelah ekspor, hanya untuk pratinjau
