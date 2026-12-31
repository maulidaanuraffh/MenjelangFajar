"""Model 3D Lemari Lauk / Rak Piring Kayu & Kaca (lemari_dapur.glb) untuk Menjelang Fajar.
Titik asal di tengah bawah (0, 0, 0), bagian depan menghadap -Y di Blender (= +Z di Godot).
Bagian atas berisi rak piring, mangkok, dan cangkir yang terlihat di balik kaca semi-transparan.

Jalankan:
    blender --background --python tools/blender/lemari_dapur.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "lemari_dapur.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.65, metallic=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def tambah_kotak(nama, pusat, ukuran, mat, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=ukuran, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    bmesh.ops.translate(bm, vec=pusat, verts=bm.verts)
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def tambah_silinder(nama, pusat, r1, r2, tinggi, rotasi, mat, segmen=14):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmen,
        radius1=r1,
        radius2=r2,
        depth=tinggi,
    )
    mat_rot = (
        Matrix.Rotation(rotasi[0], 4, "X")
        @ Matrix.Rotation(rotasi[1], 4, "Y")
        @ Matrix.Rotation(rotasi[2], 4, "Z")
    )
    bmesh.ops.transform(bm, matrix=mat_rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=pusat, verts=bm.verts)
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def gabung_objek(daftar, nama):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in daftar:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = daftar[0]
    bpy.ops.object.join()
    hasil = bpy.context.view_layer.objects.active
    hasil.name = nama
    return hasil


def bangun():
    bersihkan_scene()

    mat_kayu = buat_material("KayuBufetDapur", (0.36, 0.22, 0.11), roughness=0.68)
    mat_kayu_tua = buat_material("KayuBufetTua", (0.22, 0.13, 0.06), roughness=0.72)
    mat_kenop = buat_material("KenopKuningan", (0.76, 0.56, 0.22), roughness=0.35, metallic=0.65)
    mat_piring = buat_material("PiringKeramik", (0.88, 0.87, 0.83), roughness=0.28)
    mat_mangkok = buat_material("MangkokHijau", (0.28, 0.52, 0.42), roughness=0.32)
    mat_gelas = buat_material("GelasBlirik", (0.22, 0.46, 0.66), roughness=0.30)
    mat_kaca = buat_material("KacaLemari", (0.75, 0.85, 0.88), roughness=0.10, alpha=0.28)

    bagian = []

    # 1. Kaki & lemari bawah (lebar 0.94, dalam 0.42, tinggi bawah Z=0.06..0.78)
    for kx in (-0.42, 0.42):
        for ky in (-0.17, 0.17):
            bagian.append(tambah_kotak(f"Kaki_{kx}_{ky}", (kx, ky, 0.03), (0.05, 0.05, 0.06), mat_kayu_tua))
    bagian.append(tambah_kotak("LemariBawah", (0.0, 0.0, 0.42), (0.94, 0.42, 0.72), mat_kayu, bevel=0.008))
    # Dua pintu bawah + kenop
    for px, kx in ((-0.225, -0.05), (0.225, 0.05)):
        bagian.append(tambah_kotak(f"PintuBawah_{px}", (px, -0.214, 0.42), (0.42, 0.016, 0.64), mat_kayu_tua, bevel=0.005))
        bagian.append(tambah_silinder(f"KenopBawah_{kx}", (kx, -0.230, 0.52), 0.012, 0.010, 0.022, (math.pi / 2, 0, 0), mat_kenop, segmen=10))

    # Papan meja tengah pemisah (Z=0.78..0.81)
    bagian.append(tambah_kotak("PapanTengah", (0.0, -0.01, 0.795), (0.98, 0.45, 0.032), mat_kayu_tua, bevel=0.005))

    # 2. Bagian atas berkaca (Z=0.81..1.54, dalam sedikit lebih ramping 0.34)
    # Dinding belakang, kiri, kanan, atas, dan rak tengah
    bagian.append(tambah_kotak("BelakangAtas", (0.0, 0.18, 1.175), (0.92, 0.025, 0.73), mat_kayu_tua))
    bagian.append(tambah_kotak("SampingKiri", (-0.445, 0.02, 1.175), (0.03, 0.34, 0.73), mat_kayu))
    bagian.append(tambah_kotak("SampingKanan", (0.445, 0.02, 1.175), (0.03, 0.34, 0.73), mat_kayu))
    bagian.append(tambah_kotak("AtapLemari", (0.0, 0.01, 1.545), (0.98, 0.38, 0.036), mat_kayu_tua, bevel=0.006))
    bagian.append(tambah_kotak("RakDalam", (0.0, 0.02, 1.16), (0.86, 0.30, 0.024), mat_kayu))

    # Bingkai pintu kaca depan (kiri & kanan di y=-0.15)
    bagian.append(tambah_kotak("TiangTengah", (0.0, -0.15, 1.175), (0.04, 0.024, 0.70), mat_kayu_tua))
    bagian.append(tambah_kotak("BingkaiAtas", (0.0, -0.15, 1.505), (0.88, 0.024, 0.045), mat_kayu_tua))
    bagian.append(tambah_kotak("BingkaiBawah", (0.0, -0.15, 0.835), (0.88, 0.024, 0.045), mat_kayu_tua))
    for kx in (-0.04, 0.04):
        bagian.append(tambah_silinder(f"KenopAtas_{kx}", (kx, -0.172, 1.15), 0.011, 0.009, 0.020, (math.pi / 2, 0, 0), mat_kenop, segmen=10))

    # 3. Isi rak piring, mangkok, & cangkir di dalam lemari!
    # Rak bawah atas (Z=0.81): dua tumpukan piring putih + 2 mangkok hijau
    for sx in (-0.28, -0.09):
        for i in range(4):
            bagian.append(tambah_silinder(f"Piring_{sx}_{i}", (sx, 0.02, 0.822 + i * 0.018), 0.068, 0.095, 0.016, (0, 0, 0), mat_piring, segmen=14))
    for mx in (0.14, 0.31):
        bagian.append(tambah_silinder(f"Mangkok_{mx}", (mx, 0.02, 0.845), 0.045, 0.075, 0.062, (0, 0, 0), mat_mangkok, segmen=14))

    # Rak atas (Z=1.172): barisan 5 gelas/cangkir + 1 tumpukan piring kecil
    for gx in (-0.33, -0.22, -0.11, 0.08, 0.19):
        bagian.append(tambah_silinder(f"Gelas_{gx}", (gx, 0.02, 1.225), 0.032, 0.036, 0.095, (0, 0, 0), mat_gelas, segmen=12))
    for i in range(3):
        bagian.append(tambah_silinder(f"PiringKecil_{i}", (0.33, 0.02, 1.182 + i * 0.016), 0.055, 0.078, 0.014, (0, 0, 0), mat_piring, segmen=14))

    gabung_objek(bagian, "BadanLemariDapur")

    # 4. Panel kaca depan terpisah (semi-transparan)
    tambah_kotak("KacaLemariDapur", (0.0, -0.148, 1.170), (0.84, 0.008, 0.63), mat_kaca)

    os.makedirs(os.path.dirname(KELUAR), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=KELUAR,
        export_format="GLB",
        export_materials="EXPORT",
        export_yup=True,
    )
    print(f"Sukses ekspor: {KELUAR}")


if __name__ == "__main__":
    bangun()
