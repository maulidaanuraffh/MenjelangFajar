"""
A-04 · Sajen (Menjelang Fajar - Propleyer 2A)
Pembuat : Alvin Dwi Saputra (251511001)
Cara pakai:
  1. Buka Blender 3.6+ -> tab Scripting -> Open sajen.py -> Run Script.
  2. Atau terminal: blender --background --python tools/blender/sajen.py

Spesifikasi GDD:
- Tampah dari silinder, lalu bunga dan telur disusun melingkar dengan perulangan.
- Satu per level (+20 detik sebelum Buku Utang diambil).
- Titik asal di tengah alas (0, 0, 0), satuan meter.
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


def buat_material(nama, warna_rgba, roughness=0.65):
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


def bangun_sajen():
    mat_bambu = buat_material("Sajen_Tampah", (0.56, 0.39, 0.20, 1.0), roughness=0.78)
    mat_bingkai = buat_material("Sajen_Bingkai", (0.42, 0.27, 0.13, 1.0), roughness=0.75)
    mat_daun = buat_material("Sajen_DaunPisang", (0.14, 0.36, 0.12, 1.0), roughness=0.55)
    mat_tumpeng = buat_material("Sajen_NasiKuning", (0.92, 0.72, 0.14, 1.0), roughness=0.70)
    mat_telur = buat_material("Sajen_Telur", (0.86, 0.75, 0.60, 1.0), roughness=0.45)

    mat_bunga_list = [
        buat_material("Bunga_MawarMerah", (0.78, 0.08, 0.12, 1.0), roughness=0.55),
        buat_material("Bunga_MelatiPutih", (0.95, 0.94, 0.88, 1.0), roughness=0.50),
        buat_material("Bunga_KenangaKuning", (0.92, 0.76, 0.16, 1.0), roughness=0.55),
    ]

    bagian = []

    # 1. Tampah dari silinder (alas + bingkai tepi melingkar)
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.22, depth=0.016, location=(0.0, 0.0, 0.008))
    tampah = bpy.context.active_object
    tampah.name = "Tampah_Alas"
    haluskan(tampah)
    tampah.data.materials.append(mat_bambu)
    bagian.append(tampah)

    bpy.ops.mesh.primitive_torus_add(
        major_segments=36,
        minor_segments=12,
        major_radius=0.218,
        minor_radius=0.015,
        location=(0.0, 0.0, 0.022),
    )
    bingkai = bpy.context.active_object
    bingkai.name = "Tampah_Bingkai"
    haluskan(bingkai)
    bingkai.data.materials.append(mat_bingkai)
    bagian.append(bingkai)

    # Alas daun pisang tipis di atas tampah
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.198, depth=0.004, location=(0.0, 0.0, 0.018))
    daun = bpy.context.active_object
    daun.name = "Daun_Pisang"
    haluskan(daun)
    daun.data.materials.append(mat_daun)
    bagian.append(daun)

    # Tumpeng mini di tengah tampah
    bpy.ops.mesh.primitive_cone_add(
        vertices=24,
        radius1=0.068,
        radius2=0.005,
        depth=0.125,
        location=(0.0, 0.0, 0.020 + 0.0625),
    )
    tumpeng = bpy.context.active_object
    tumpeng.name = "Tumpeng_Mini"
    haluskan(tumpeng)
    tumpeng.data.materials.append(mat_tumpeng)
    bagian.append(tumpeng)

    # 2. Telur disusun melingkar dengan perulangan (4 butir)
    jumlah_telur = 4
    radius_telur = 0.115
    for i in range(jumlah_telur):
        sudut = (2.0 * math.pi * i) / jumlah_telur + math.radians(45.0)
        x = math.cos(sudut) * radius_telur
        y = math.sin(sudut) * radius_telur

        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=1.0, location=(x, y, 0.042))
        telur = bpy.context.active_object
        telur.name = f"Telur_{i+1}"
        telur.scale = (0.023, 0.030, 0.022)
        telur.rotation_euler = (0.0, 0.0, sudut)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        haluskan(telur)
        telur.data.materials.append(mat_telur)
        bagian.append(telur)

    # 3. Bunga tujuh rupa disusun melingkar di tepi tampah dengan perulangan (12 kuntum)
    jumlah_bunga = 12
    radius_bunga = 0.165
    for i in range(jumlah_bunga):
        sudut = (2.0 * math.pi * i) / jumlah_bunga
        x = math.cos(sudut) * radius_bunga
        y = math.sin(sudut) * radius_bunga
        mat_bunga = mat_bunga_list[i % len(mat_bunga_list)]

        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(x, y, 0.032))
        bunga = bpy.context.active_object
        bunga.name = f"Bunga_{i+1}"
        bunga.scale = (0.024, 0.024, 0.013)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        haluskan(bunga)
        bunga.data.materials.append(mat_bunga)
        bagian.append(bunga)

    # Gabungkan semua bagian menjadi satu objek "Sajen"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bagian:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.join()

    hasil = bpy.context.active_object
    hasil.name = "Sajen"
    hasil.data.name = "Sajen_Mesh"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    d = hasil.dimensions
    print(f"[A-04 Sajen] Ukuran: {d.x:.3f} x {d.y:.3f} x {d.z:.3f} m")
    return hasil


if __name__ == "__main__":
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bersihkan_adegan()
    bangun_sajen()
    ekspor("sajen.glb")
