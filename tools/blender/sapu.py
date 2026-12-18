# C-04 Sapu lidi - Sebelum Ayam Berkokok (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Enam puluh batang lidi tipis disebar dengan sudut acak dari satu ikatan,
# lalu diberi dua ikatan tali. Dipakai di level 3 untuk menyapu tumpukan
# kacang hijau di depan panel lemari arsip.
#
# Cara pakai: Blender > Scripting > Open sapu.py > Run Script.
# Hasil: assets/models/sapu.glb. Satuan meter, sapu berdiri, titik asal di lantai.

import bpy
import math
import os
import random
from mathutils import Vector

JUMLAH_LIDI = 60
PANJANG = 0.85       # panjang lidi
SEBARAN = 0.10       # jari-jari sebaran ujung bawah
IKATAN_Z = (0.60, 0.70)
BIBIT = 7            # bibit acak tetap supaya bentuknya sama setiap dijalankan


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def bahan(nama, warna, kasar=0.7):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*warna, 1.0)
    return m


def batang(a, b, r, mat):
    """Silinder tipis dari titik a ke titik b."""
    a, b = Vector(a), Vector(b)
    arah = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=r, depth=arah.length,
                                        location=(a + b) / 2)
    ob = bpy.context.active_object
    ob.rotation_euler = Vector((0, 0, 1)).rotation_difference(arah.normalized()).to_euler()
    ob.data.materials.append(mat)
    return ob


def buat_sapu():
    random.seed(BIBIT)
    lidi = bahan("Lidi", (0.62, 0.50, 0.28))
    lidi_tua = bahan("Lidi_Tua", (0.48, 0.36, 0.18))
    tali = bahan("Tali_Rafia_Merah", (0.65, 0.10, 0.08), kasar=0.6)

    bagian = []
    for i in range(JUMLAH_LIDI):
        sudut = random.uniform(0, math.tau)
        jauh = SEBARAN * math.sqrt(random.random())          # sebar merata di lingkaran
        bawah = (math.cos(sudut) * jauh, math.sin(sudut) * jauh, random.uniform(0.0, 0.03))
        sudut_atas = sudut + random.uniform(-0.4, 0.4)
        r_atas = random.uniform(0.0, 0.012)
        atas = (math.cos(sudut_atas) * r_atas, math.sin(sudut_atas) * r_atas,
                PANJANG + random.uniform(-0.04, 0.03))
        mat = lidi if i % 3 else lidi_tua
        bagian.append(batang(bawah, atas, random.uniform(0.0012, 0.0018), mat))

    # ikatan tali melingkar di bagian atas
    for z in IKATAN_Z:
        t = (z - 0.0) / PANJANG
        r = SEBARAN * (1 - t) + 0.012 * t + 0.004
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.005,
                                         major_segments=24, minor_segments=6, location=(0, 0, z))
        ikat = bpy.context.active_object
        ikat.data.materials.append(tali)
        bagian.append(ikat)

    bpy.ops.object.select_all(action='DESELECT')
    for o in bagian:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.join()
    sapu = bpy.context.active_object
    sapu.name = "SapuLidi"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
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
