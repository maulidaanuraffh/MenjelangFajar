"""Model 3D Gantungan Kunci Kayu 3 Kait (gantungan_kunci.glb) untuk Menjelang Fajar.
Titik asal (0, 0, 0) di tengah belakang papan kayu (nempel tembok), muka papan & kait menghadap -Y di Blender (= +Z di Godot).
Kait tengah berada di X=0, Y=-0.044 (jarak 4,4 cm dari tembok), Z=-0.018 supaya pas masuk ke lubang gagang KunciLorong.

Jalankan:
    blender --background --python tools/blender/gantungan_kunci.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "gantungan_kunci.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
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


def tambah_silinder(nama, pusat, radius1, radius2, tinggi, rotasi, mat, segmen=12):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmen,
        radius1=radius1,
        radius2=radius2,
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


def tambah_kait(nama_prefix, x_pos, mat_kuningan):
    """Satu kait gantungan kunci berbentuk J-hook menonjol ke -Y (depan papan)."""
    bagian = []
    # Pelat pangkal kecil nempel di muka papan (y = -0.018)
    bagian.append(
        tambah_silinder(
            f"{nama_prefix}_Pangkal",
            (x_pos, -0.020, -0.018),
            0.009,
            0.008,
            0.005,
            (math.pi / 2, 0, 0),
            mat_kuningan,
            segmen=12,
        )
    )
    # Batang kait horizontal keluar dari papan (y = -0.020 .. -0.052)
    bagian.append(
        tambah_silinder(
            f"{nama_prefix}_Batang",
            (x_pos, -0.036, -0.018),
            0.0032,
            0.0032,
            0.032,
            (math.pi / 2, 0, 0),
            mat_kuningan,
            segmen=10,
        )
    )
    # Siku melengkung naik di ujung kait (menahan kunci supaya gak jatuh)
    bagian.append(
        tambah_silinder(
            f"{nama_prefix}_Ujung",
            (x_pos, -0.054, -0.010),
            0.0030,
            0.0034,
            0.018,
            (0.32, 0, 0),
            mat_kuningan,
            segmen=10,
        )
    )
    # Pentolan kecil di ujung kait
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.0046)
    bmesh.ops.translate(bm, vec=(x_pos, -0.057, -0.001), verts=bm.verts)
    mesh = bpy.data.meshes.new(f"{nama_prefix}_Pentol")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(f"{nama_prefix}_Pentol", mesh)
    obj.data.materials.append(mat_kuningan)
    bpy.context.collection.objects.link(obj)
    bagian.append(obj)
    return bagian


def gabung_objek(daftar_objek, nama_hasil):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in daftar_objek:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = daftar_objek[0]
    bpy.ops.object.join()
    hasil = bpy.context.view_layer.objects.active
    hasil.name = nama_hasil
    return hasil


def bangun():
    bersihkan_scene()

    mat_kayu = buat_material("KayuJatiGantungan", (0.28, 0.15, 0.07), roughness=0.62)
    mat_kayu_tua = buat_material("KayuLisGantungan", (0.18, 0.09, 0.04), roughness=0.68)
    mat_kuningan = buat_material("KaitKuningan", (0.78, 0.56, 0.20), roughness=0.32, metallic=0.65)
    mat_besi = buat_material("PakuBesi", (0.18, 0.18, 0.20), roughness=0.45, metallic=0.55)

    bagian = []

    # 1. Papan dasar kayu (nempel tembok di y = 0, tebal 1.8 cm ke -Y)
    bagian.append(tambah_kotak("PapanUtama", (0.0, -0.009, 0.0), (0.28, 0.018, 0.105), mat_kayu, bevel=0.004))
    # Lis kayu gelap atas & bawah biar keliatan seperti gantungan kayu jadul
    bagian.append(tambah_kotak("LisAtas", (0.0, -0.012, 0.048), (0.295, 0.024, 0.014), mat_kayu_tua, bevel=0.003))
    bagian.append(tambah_kotak("LisBawah", (0.0, -0.012, -0.048), (0.295, 0.024, 0.014), mat_kayu_tua, bevel=0.003))

    # 2. Dua kepala paku/sekrup di ujung kiri & kanan atas papan
    for sx in (-0.115, 0.115):
        bagian.append(
            tambah_silinder(f"Sekrup_{sx}", (sx, -0.019, 0.024), 0.005, 0.005, 0.004, (math.pi / 2, 0, 0), mat_besi, segmen=10)
        )

    # 3. Tiga kait gantungan kuningan (kiri, tengah tempat KunciLorong, kanan)
    for idx, kx in enumerate((-0.082, 0.0, 0.082)):
        bagian.extend(tambah_kait(f"Kait_{idx}", kx, mat_kuningan))

    gabung_objek(bagian, "GantunganKunci")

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
