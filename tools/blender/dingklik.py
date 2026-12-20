"""
A-01 · Dingklik (Menjelang Fajar - Propleyer 2A)
Pembuat : Alvin Dwi Saputra (251511001)
Cara pakai:
  1. Buka Blender 3.6+ -> tab Scripting -> Open dingklik.py -> Run Script.
  2. Atau terminal: blender --background --python tools/blender/dingklik.py

Spesifikasi GDD:
- Papan atas dan empat kaki dari balok, tepi ditumpulkan (bevel).
- Tinggi total tepat 0,35 m (pijakan Ucil di Level 1 & Level 3).
- Titik asal di tengah alas (0, 0, 0), satuan meter, menghadap +Y.
"""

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


def buat_material(nama, warna_rgba, roughness=0.68):
    mat = bpy.data.materials.new(name=nama)
    if not mat.use_nodes:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = warna_rgba
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def buat_balok_bevel(nama, ukuran, pusat, mat, bevel_width=0.004, segments=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=pusat)
    obj = bpy.context.active_object
    obj.name = nama
    obj.scale = ukuran
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = bevel_width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bpy.ops.object.modifier_apply(modifier=bev.name)

    obj.data.materials.append(mat)
    return obj


def bangun_dingklik():
    tinggi_total = 0.35       # Wajib 0,35 m sesuai GDD
    panjang_papan = 0.50      # Sumbu X
    lebar_papan = 0.28        # Sumbu Y
    tebal_papan = 0.04

    tinggi_kaki = tinggi_total - tebal_papan  # 0,31 m
    lebar_kaki = 0.045
    jarak_tepi_x = 0.055
    jarak_tepi_y = 0.045

    mat_papan = buat_material("Kayu_Papan", (0.30, 0.15, 0.065, 1.0), roughness=0.60)
    mat_kaki = buat_material("Kayu_Kaki", (0.20, 0.095, 0.04, 1.0), roughness=0.72)

    bagian = []

    # Papan atas (Z = 0,31 .. 0,35 m)
    bagian.append(
        buat_balok_bevel(
            "Papan_Atas",
            (panjang_papan, lebar_papan, tebal_papan),
            (0.0, 0.0, tinggi_kaki + tebal_papan * 0.5),
            mat_papan,
            bevel_width=0.005,
        )
    )

    # Empat kaki balok (Z = 0,00 .. 0,31 m)
    kx = panjang_papan * 0.5 - jarak_tepi_x
    ky = lebar_papan * 0.5 - jarak_tepi_y
    kz = tinggi_kaki * 0.5
    for nama, x, y in [
        ("Kaki_Depan_Kiri", -kx, ky),
        ("Kaki_Depan_Kanan", kx, ky),
        ("Kaki_Belakang_Kiri", -kx, -ky),
        ("Kaki_Belakang_Kanan", kx, -ky),
    ]:
        bagian.append(
            buat_balok_bevel(nama, (lebar_kaki, lebar_kaki, tinggi_kaki), (x, y, kz), mat_kaki, bevel_width=0.003)
        )

    # Rangka penguat bawah papan (apron depan & belakang)
    tinggi_apron = 0.045
    tebal_apron = 0.022
    panjang_apron = kx * 2.0 - lebar_kaki
    z_apron = tinggi_kaki - tinggi_apron * 0.5
    for suf, tanda in [("Depan", 1.0), ("Belakang", -1.0)]:
        bagian.append(
            buat_balok_bevel(
                f"Apron_{suf}",
                (panjang_apron, tebal_apron, tinggi_apron),
                (0.0, tanda * ky, z_apron),
                mat_kaki,
                bevel_width=0.002,
            )
        )

    # Palang penghubung kaki samping & tengah
    tinggi_palang = 0.03
    tebal_palang = 0.022
    z_palang = 0.095
    for suf, tanda in [("Kiri", -1.0), ("Kanan", 1.0)]:
        bagian.append(
            buat_balok_bevel(
                f"Palang_{suf}",
                (tebal_palang, ky * 2.0 - lebar_kaki, tinggi_palang),
                (tanda * kx, 0.0, z_palang),
                mat_kaki,
                bevel_width=0.002,
            )
        )
    bagian.append(
        buat_balok_bevel(
            "Palang_Tengah",
            (kx * 2.0, tebal_palang, tinggi_palang),
            (0.0, 0.0, z_palang),
            mat_kaki,
            bevel_width=0.002,
        )
    )

    # Gabungkan semua bagian menjadi satu objek "Dingklik"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bagian:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.join()

    hasil = bpy.context.active_object
    hasil.name = "Dingklik"
    hasil.data.name = "Dingklik_Mesh"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    d = hasil.dimensions
    print(f"[A-01 Dingklik] Ukuran: {d.x:.3f} x {d.y:.3f} x {d.z:.3f} m")
    return hasil


if __name__ == "__main__":
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bersihkan_adegan()
    bangun_dingklik()
    ekspor("dingklik.glb")
