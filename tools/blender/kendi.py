"""
A-02 · Kendi (Menjelang Fajar - Propleyer 2A)
Pembuat : Alvin Dwi Saputra (251511001)
Cara pakai:
  1. Buka Blender 3.6+ -> tab Scripting -> Open kendi.py -> Run Script.
  2. Atau terminal: blender --background --python tools/blender/kendi.py

Spesifikasi GDD:
- Garis profil diputar 360 derajat pada sumbu tegak (Z).
- Dipakai di Level 1 (dapur, dekat kantong uang L1-1).
- Titik asal di tengah alas (0, 0, 0), satuan meter, sisi cerat menghadap +Y.
"""

import math
import os
import bpy
import bmesh


def bersihkan_adegan():
    if bpy.context.active_object and bpy.context.active_object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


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
    bpy.ops.export_scene.gltf(filepath=jalur, export_format="GLB", export_apply=True)
    print("Diekspor:", jalur)


def buat_material(nama, warna_rgba, roughness=0.78):
    mat = bpy.data.materials.new(name=nama)
    if not mat.use_nodes:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = warna_rgba
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def putar_profil(nama, titik_rz, langkah=32, material=None):
    """Membuat mesh dari daftar titik (radius_x, tinggi_z) lalu memutarnya 360 derajat."""
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    verts = [bm.verts.new((r, 0.0, z)) for r, z in titik_rz]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]

    bmesh.ops.spin(
        bm,
        geom=verts + edges,
        cent=(0.0, 0.0, 0.0),
        axis=(0.0, 0.0, 1.0),
        angle=math.radians(360.0),
        steps=langkah,
        use_merge=True,
    )
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    if material:
        obj.data.materials.append(material)
    return obj


def bangun_kendi():
    mat_tanah_liat = buat_material("Gerabah_Kendi", (0.52, 0.22, 0.11, 1.0), roughness=0.78)
    mat_gelap = buat_material("Gerabah_Dalam", (0.16, 0.07, 0.04, 1.0), roughness=0.90)

    # Profil kendi (radius, tinggi) dalam meter — tinggi total 0,36 m
    profil_badan = [
        (0.000, 0.000),  # pusat alas bawah
        (0.068, 0.000),  # tepi alas
        (0.075, 0.015),  # kaki bawah
        (0.105, 0.060),  # perut bawah
        (0.125, 0.120),  # perut terlebar
        (0.118, 0.175),  # bahu bawah
        (0.088, 0.220),  # bahu atas
        (0.044, 0.255),  # pangkal leher
        (0.036, 0.295),  # leher ramping
        (0.042, 0.330),  # leher atas
        (0.058, 0.352),  # bibir luar
        (0.055, 0.360),  # puncak bibir
        (0.045, 0.358),  # tepi dalam bibir
        (0.030, 0.325),  # rongga leher
        (0.000, 0.305),  # dasar rongga atas
    ]

    badan = putar_profil("Kendi_Badan", profil_badan, langkah=36, material=mat_tanah_liat)

    # Cerat (corong air samping khas kendi tradisional) menghadap +Y
    bpy.ops.mesh.primitive_cone_add(
        vertices=20,
        radius1=0.028,
        radius2=0.014,
        depth=0.095,
        location=(0.0, 0.122, 0.205),
        rotation=(math.radians(-52.0), 0.0, 0.0),
    )
    cerat = bpy.context.active_object
    cerat.name = "Kendi_Cerat"
    for poly in cerat.data.polygons:
        poly.use_smooth = True
    cerat.data.materials.append(mat_tanah_liat)

    # Lubang ujung cerat (aksen gelap)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16,
        radius=0.010,
        depth=0.006,
        location=(0.0, 0.160, 0.235),
        rotation=(math.radians(-52.0), 0.0, 0.0),
    )
    lubang = bpy.context.active_object
    lubang.name = "Kendi_Lubang_Cerat"
    lubang.data.materials.append(mat_gelap)

    # Gabungkan menjadi satu objek "Kendi"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (badan, cerat, lubang):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = badan
    bpy.ops.object.join()

    hasil = bpy.context.active_object
    hasil.name = "Kendi"
    hasil.data.name = "Kendi_Mesh"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    d = hasil.dimensions
    print(f"[A-02 Kendi] Ukuran: {d.x:.3f} x {d.y:.3f} x {d.z:.3f} m")
    return hasil


if __name__ == "__main__":
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bersihkan_adegan()
    bangun_kendi()
    ekspor("kendi.glb")
