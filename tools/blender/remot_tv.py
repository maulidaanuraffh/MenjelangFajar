"""Model 3D Remot TV Jadul (remot_tv.glb) untuk Menjelang Fajar.
Ditaruh di lantai tepat di samping tangan kiri Bagas yang menggantung dari sofa.
Ukuran ~0.055 x 0.022 x 0.195 m, titik asal di dasar tengah (0, 0, 0).

Jalankan:
    blender --background --python tools/blender/remot_tv.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "remot_tv.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.65):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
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


def tambah_silinder(nama, pusat, radius, tinggi, rotasi, mat):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=radius, radius2=radius, depth=tinggi)
    mat_rot = Matrix.Rotation(rotasi[0], 4, "X") @ Matrix.Rotation(rotasi[1], 4, "Y") @ Matrix.Rotation(rotasi[2], 4, "Z")
    bmesh.ops.transform(bm, matrix=mat_rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=pusat, verts=bm.verts)
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    bersihkan_scene()

    mat_bodi = buat_material("BodiRemot", (0.09, 0.09, 0.10), roughness=0.58)
    mat_tombol = buat_material("TombolAbu", (0.45, 0.46, 0.48), roughness=0.72)
    mat_merah = buat_material("TombolPower", (0.78, 0.12, 0.10), roughness=0.50)
    mat_ir = buat_material("SensorIR", (0.18, 0.04, 0.06), roughness=0.25)

    semua = []
    # Badan remot utama
    semua.append(tambah_kotak("BadanRemot", (0.0, 0.0, 0.011), (0.056, 0.195, 0.020), mat_bodi, bevel=0.004))
    # Sensor IR di ujung depan
    semua.append(tambah_silinder("SensorIR", (0.0, -0.099, 0.011), 0.005, 0.008, (math.pi / 2, 0, 0), mat_ir))
    # Tombol Power merah
    semua.append(tambah_silinder("Power", (-0.016, -0.072, 0.022), 0.006, 0.005, (0, 0, 0), mat_merah))

    # Grid tombol angka 3x4
    for r in range(4):
        for c in range(3):
            tx = (c - 1) * 0.015
            ty = -0.048 + r * 0.018
            semua.append(tambah_kotak(f"Angka_{r}_{c}", (tx, ty, 0.022), (0.010, 0.010, 0.004), mat_tombol))

    # Tombol Vol & Ch vertikal di bagian bawah
    semua.append(tambah_kotak("TombolVol", (-0.014, 0.042, 0.022), (0.012, 0.036, 0.005), mat_tombol))
    semua.append(tambah_kotak("TombolCh", (0.014, 0.042, 0.022), (0.012, 0.036, 0.005), mat_tombol))

    # Gabung jadi 1 mesh ringan
    bpy.ops.object.select_all(action="DESELECT")
    for obj in semua:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = semua[0]
    bpy.ops.object.join()
    semua[0].name = "RemotTV"

    os.makedirs(os.path.dirname(KELUAR), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=KELUAR,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
    )
    print(f"Diekspor ke: {KELUAR}")


if __name__ == "__main__":
    main()
