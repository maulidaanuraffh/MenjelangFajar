"""Model 3D Kulkas 1 Pintu Jadul (kulkas_jadul.glb) untuk Menjelang Fajar.
Titik asal di tengah bawah (0, 0, 0), pintu menghadap -Y di Blender (= +Z di Godot).

Jalankan:
    blender --background --python tools/blender/kulkas_jadul.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "kulkas_jadul.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.45, metallic=0.0):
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
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect="EDGES")
    bmesh.ops.translate(bm, vec=pusat, verts=bm.verts)
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = bevel > 0.015
    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def tambah_silinder(nama, pusat, r, tinggi, rotasi, mat, segmen=12):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmen,
        radius1=r,
        radius2=r,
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

    # Warna hijau mint pudar retro khas kulkas rumah lama
    mat_bodi = buat_material("KulkasMintPudar", (0.64, 0.74, 0.68), roughness=0.38, metallic=0.05)
    mat_karet = buat_material("KaretPintuKulkas", (0.14, 0.15, 0.15), roughness=0.80)
    mat_krom = buat_material("KromKulkas", (0.82, 0.84, 0.86), roughness=0.22, metallic=0.85)

    bagian = []

    # 1. Empat kaki karet pendek (Z=0..0.04)
    for kx in (-0.23, 0.23):
        for ky in (-0.23, 0.23):
            bagian.append(tambah_silinder(f"Kaki_{kx}_{ky}", (kx, ky, 0.02), 0.026, 0.04, (0, 0, 0), mat_karet, segmen=10))

    # 2. Badan utama kulkas (lebar 0.58, dalam 0.54, tinggi 1.42 -> Z=0.04..1.46)
    bagian.append(tambah_kotak("BodiKulkas", (0.0, 0.02, 0.75), (0.58, 0.54, 1.42), mat_bodi, bevel=0.025))
    # Karet segel pintu (garis hitam tipis di antara bodi & pintu)
    bagian.append(tambah_kotak("SegelPintu", (0.0, -0.252, 0.75), (0.54, 0.018, 1.37), mat_karet))
    # Daun pintu tebal membulat menghadap -Y
    bagian.append(tambah_kotak("PintuKulkas", (0.0, -0.285, 0.75), (0.57, 0.055, 1.40), mat_bodi, bevel=0.020))

    # 3. Gagang pintu krom retro di sisi kanan atas pintu
    bagian.append(tambah_kotak("GagangBatang", (0.215, -0.342, 0.94), (0.024, 0.022, 0.24), mat_krom, bevel=0.006))
    bagian.append(tambah_kotak("GagangDudukAtas", (0.215, -0.322, 1.04), (0.024, 0.045, 0.026), mat_krom, bevel=0.004))
    bagian.append(tambah_kotak("GagangDudukBawah", (0.215, -0.322, 0.84), (0.024, 0.045, 0.026), mat_krom, bevel=0.004))

    # 4. Emblem garis krom klasik di bagian atas pintu
    bagian.append(tambah_kotak("EmblemKrom", (0.0, -0.314, 1.24), (0.20, 0.008, 0.024), mat_krom, bevel=0.003))

    gabung_objek(bagian, "KulkasJadul")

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
