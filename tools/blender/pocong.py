"""
A-05 · Pocong (Menjelang Fajar - Propleyer 2A)
Pembuat : Alvin Dwi Saputra (251511001)
Cara pakai:
  1. Buka Blender 3.6+ -> tab Scripting -> Open pocong.py -> Run Script.
  2. Atau terminal: blender --background --python tools/blender/pocong.py

Spesifikasi GDD:
- Profil kain diputar 360 derajat, ditambah tiga ikatan dan simpul di kepala.
- Gaya kartunis (proporsi kepala bulat besar, badan gembul, mata besar ekspresif).
- Pemberi tugas dan petunjuk di halaman belakang dan semua level.
- Titik asal di tengah alas (0, 0, 0), satuan meter, wajah menghadap +Y.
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


def buat_material(nama, warna_rgba, roughness=0.75, emission_rgba=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=nama)
    if not mat.use_nodes:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = warna_rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if emission_rgba and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_rgba
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def haluskan(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def putar_profil(nama, titik_rz, langkah=32, material=None):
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

    haluskan(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def bangun_pocong():
    # Palet warna kartunis: kain gading cerah, tali coklat hangat, wajah gelap, mata kuning besar
    mat_kain = buat_material("Pocong_KainKafan", (0.93, 0.92, 0.85, 1.0), roughness=0.72)
    mat_tali = buat_material("Pocong_Tali", (0.58, 0.44, 0.28, 1.0), roughness=0.80)
    mat_wajah = buat_material("Pocong_Wajah", (0.12, 0.11, 0.13, 1.0), roughness=0.88)
    mat_mata = buat_material(
        "Pocong_Mata",
        (1.0, 0.86, 0.28, 1.0),
        roughness=0.18,
        emission_rgba=(1.0, 0.84, 0.26, 1.0),
        emission_strength=1.6,
    )
    mat_kilau = buat_material(
        "Pocong_KilauMata",
        (1.0, 1.0, 1.0, 1.0),
        roughness=0.10,
        emission_rgba=(1.0, 1.0, 1.0, 1.0),
        emission_strength=2.0,
    )

    # 1. Profil kain kafan gaya kartunis (badan gembul, kepala bulat besar, lekukan tali tegas)
    profil_kain = [
        (0.000, 0.000),  # pusat alas kaki
        (0.135, 0.000),  # alas kaki lebar stabil
        (0.165, 0.070),  # ujung bawah gembul
        (0.115, 0.160),  # lekukan ikatan 1 (kaki)
        (0.225, 0.340),  # bagian bawah badan gembul
        (0.255, 0.500),  # perut gembul
        (0.175, 0.650),  # lekukan ikatan 2 (pinggang)
        (0.265, 0.830),  # dada / bahu gembul
        (0.250, 0.940),  # bahu atas bulat
        (0.155, 1.020),  # lekukan ikatan 3 (leher)
        (0.235, 1.130),  # pipi kepala bulat besar
        (0.245, 1.230),  # tengah kepala
        (0.215, 1.330),  # dahi atas
        (0.130, 1.395),  # pangkal simpul kepala
        (0.072, 1.425),  # ikatan simpul kepala
        (0.000, 1.430),
    ]

    bagian = [putar_profil("Pocong_Badan", profil_kain, langkah=32, material=mat_kain)]

    # 2. Tiga ikatan tali tebal (kaki, pinggang, leher) + ikatan simpul kepala
    ikatan_data = [
        ("Ikatan_Kaki", 0.160, 0.125, 0.024),
        ("Ikatan_Pinggang", 0.650, 0.185, 0.026),
        ("Ikatan_Leher", 1.020, 0.165, 0.024),
        ("Ikatan_Simpul", 1.420, 0.078, 0.022),
    ]
    for nama, z, maj_r, min_r in ikatan_data:
        bpy.ops.mesh.primitive_torus_add(
            major_segments=28,
            minor_segments=12,
            major_radius=maj_r,
            minor_radius=min_r,
            location=(0.0, 0.0, z),
        )
        tali = bpy.context.active_object
        tali.name = nama
        haluskan(tali)
        tali.data.materials.append(mat_tali)
        bagian.append(tali)

    # 3. Simpul / jambul kain kartunis di puncak kepala (mekar ekspresif)
    for suf, tanda in [("Kiri", -1.0), ("Kanan", 1.0)]:
        bpy.ops.mesh.primitive_cone_add(
            vertices=18,
            radius1=0.036,
            radius2=0.082,
            depth=0.170,
            location=(tanda * 0.055, 0.0, 1.500),
            rotation=(0.0, tanda * math.radians(28.0), 0.0),
        )
        jambul = bpy.context.active_object
        jambul.name = f"Simpul_{suf}"
        haluskan(jambul)
        jambul.data.materials.append(mat_kain)
        bagian.append(jambul)

    # Tutup bulat di ujung jambul biar lebih lembut kartunis
    for suf, tanda in [("Kiri", -1.0), ("Kanan", 1.0)]:
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=16,
            ring_count=10,
            radius=0.078,
            location=(tanda * 0.092, 0.0, 1.570),
        )
        ujung = bpy.context.active_object
        ujung.name = f"Ujung_Simpul_{suf}"
        ujung.scale = (1.0, 0.85, 0.45)
        ujung.rotation_euler = (0.0, tanda * math.radians(28.0), 0.0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        haluskan(ujung)
        ujung.data.materials.append(mat_kain)
        bagian.append(ujung)

    # 4. Wajah kartunis menghadap +Y (bukaan oval lebar + mata besar bercahaya + kilau)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=14, radius=1.0, location=(0.0, 0.210, 1.210))
    wajah = bpy.context.active_object
    wajah.name = "Wajah"
    wajah.scale = (0.125, 0.045, 0.110)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    haluskan(wajah)
    wajah.data.materials.append(mat_wajah)
    bagian.append(wajah)

    for suf, tanda in [("Kiri", -1.0), ("Kanan", 1.0)]:
        # Mata kuning bulat besar
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=16,
            ring_count=12,
            radius=0.028,
            location=(tanda * 0.048, 0.248, 1.225),
        )
        mata = bpy.context.active_object
        mata.name = f"Mata_{suf}"
        mata.scale = (1.0, 0.65, 1.15)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        haluskan(mata)
        mata.data.materials.append(mat_mata)
        bagian.append(mata)

        # Kilau putih kecil di mata agar tampak hidup & kartunis
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=10,
            ring_count=8,
            radius=0.009,
            location=(tanda * 0.048 + 0.009, 0.265, 1.238),
        )
        kilau = bpy.context.active_object
        kilau.name = f"Kilau_Mata_{suf}"
        haluskan(kilau)
        kilau.data.materials.append(mat_kilau)
        bagian.append(kilau)

    # Gabungkan semua bagian menjadi satu objek "Pocong"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bagian:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.join()

    hasil = bpy.context.active_object
    hasil.name = "Pocong"
    hasil.data.name = "Pocong_Mesh"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    d = hasil.dimensions
    print(f"[A-05 Pocong] Ukuran: {d.x:.3f} x {d.y:.3f} x {d.z:.3f} m")
    return hasil


if __name__ == "__main__":
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bersihkan_adegan()
    bangun_pocong()
    ekspor("pocong.glb")
