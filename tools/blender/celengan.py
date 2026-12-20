"""
A-03 · Celengan Ayam (Menjelang Fajar - Propleyer 2A)
Pembuat : Alvin Dwi Saputra (251511001)
Cara pakai:
  1. Buka Blender 3.6+ -> tab Scripting -> Open celengan.py -> Run Script.
  2. Atau terminal: blender --background --python tools/blender/celengan.py

Spesifikasi GDD:
- Bola untuk badan dan kepala, kerucut untuk paruh, jengger dari deretan bola.
- Dipakai di Level 1 (ruang tengah, dekat kantong uang L1-2).
- Titik asal di tengah alas (0, 0, 0), satuan meter, kepala menghadap +Y.
"""

import math
import os
import bpy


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


def buat_material(nama, warna_rgba, roughness=0.45):
    mat = bpy.data.materials.new(name=nama)
    if not mat.use_nodes:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = warna_rgba
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def haluskan(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def buat_bola(nama, lokasi, skala, mat, seg=24, ring=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1.0, location=lokasi)
    obj = bpy.context.active_object
    obj.name = nama
    obj.scale = skala
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    haluskan(obj)
    obj.data.materials.append(mat)
    return obj


def bangun_celengan():
    mat_badan = buat_material("Celengan_Badan", (0.92, 0.85, 0.68, 1.0), roughness=0.38)
    mat_sayap = buat_material("Celengan_Sayap", (0.76, 0.56, 0.30, 1.0), roughness=0.45)
    mat_merah = buat_material("Celengan_Jengger", (0.78, 0.10, 0.08, 1.0), roughness=0.40)
    mat_paruh = buat_material("Celengan_Paruh", (0.90, 0.55, 0.08, 1.0), roughness=0.42)
    mat_hitam = buat_material("Celengan_Hitam", (0.04, 0.04, 0.04, 1.0), roughness=0.30)

    bagian = []

    # Alas silinder rendah agar berdiri rata di Z = 0
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.068, depth=0.024, location=(0.0, -0.005, 0.012))
    alas = bpy.context.active_object
    alas.name = "Alas"
    haluskan(alas)
    alas.data.materials.append(mat_sayap)
    bagian.append(alas)

    # Badan dari bola lonjong
    bagian.append(buat_bola("Badan", (0.0, -0.005, 0.092), (0.085, 0.110, 0.080), mat_badan))

    # Sayap kiri & kanan dari bola pipih
    for suf, tanda in [("Kiri", -1.0), ("Kanan", 1.0)]:
        sayap = buat_bola(f"Sayap_{suf}", (tanda * 0.080, -0.015, 0.092), (0.022, 0.062, 0.044), mat_sayap)
        bagian.append(sayap)

    # Kepala dari bola (menghadap +Y)
    bagian.append(buat_bola("Kepala", (0.0, 0.088, 0.170), (0.048, 0.052, 0.050), mat_badan))

    # Paruh dari kerucut mengarah ke +Y
    bpy.ops.mesh.primitive_cone_add(
        vertices=18,
        radius1=0.018,
        radius2=0.002,
        depth=0.042,
        location=(0.0, 0.148, 0.168),
        rotation=(math.radians(-90.0), 0.0, 0.0),
    )
    paruh = bpy.context.active_object
    paruh.name = "Paruh"
    haluskan(paruh)
    paruh.data.materials.append(mat_paruh)
    bagian.append(paruh)

    # Jengger merah dari deretan bola di atas kepala
    jengger_titik = [
        (0.0, 0.112, 0.218, 0.014),
        (0.0, 0.095, 0.228, 0.017),
        (0.0, 0.075, 0.224, 0.015),
        (0.0, 0.058, 0.214, 0.012),
    ]
    for i, (x, y, z, r) in enumerate(jengger_titik):
        bagian.append(buat_bola(f"Jengger_{i+1}", (x, y, z), (r * 0.65, r, r * 1.15), mat_merah, seg=14, ring=10))

    # Pial merah kecil di bawah paruh
    bagian.append(buat_bola("Pial", (0.0, 0.128, 0.143), (0.010, 0.012, 0.015), mat_merah, seg=12, ring=8))

    # Mata kiri & kanan
    for suf, tanda in [("Kiri", -1.0), ("Kanan", 1.0)]:
        bagian.append(
            buat_bola(f"Mata_{suf}", (tanda * 0.036, 0.118, 0.180), (0.008, 0.008, 0.008), mat_hitam, seg=12, ring=8)
        )

    # Celah lubang koin di punggung
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.012, 0.171))
    celah = bpy.context.active_object
    celah.name = "Lubang_Koin"
    celah.scale = (0.007, 0.044, 0.006)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    celah.data.materials.append(mat_hitam)
    bagian.append(celah)

    # Gabungkan semua bagian menjadi satu objek "CelenganAyam"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bagian:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.join()

    hasil = bpy.context.active_object
    hasil.name = "CelenganAyam"
    hasil.data.name = "CelenganAyam_Mesh"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    d = hasil.dimensions
    print(f"[A-03 Celengan Ayam] Ukuran: {d.x:.3f} x {d.y:.3f} x {d.z:.3f} m")
    return hasil


if __name__ == "__main__":
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bersihkan_adegan()
    bangun_celengan()
    ekspor("celengan.glb")
