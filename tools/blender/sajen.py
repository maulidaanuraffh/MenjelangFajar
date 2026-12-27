"""
A-04 · Sajen (Menjelang Fajar - Propleyer 2A)
Pembuat : Alvin Dwi Saputra (251511001)
Cara pakai:
  1. Buka Blender 3.6+ -> tab Scripting -> Open sajen.py -> Run Script.
  2. Atau terminal: blender --background --python tools/blender/sajen.py

Spesifikasi GDD:
- Tampah dari silinder dengan bingkai & ikatan bambu, alas daun pisang melingkar,
  tumpeng mini berhias, bunga berkelopak, telur, dan mangkuk dupa disusun melingkar
  dengan perulangan.
- Satu per level (+20 detik sebelum Buku Utang diambil).
- Titik asal di tengah alas (0, 0, 0), satuan meter.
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


def buat_material(nama, warna_rgba, roughness=0.65, emission_rgba=None, emission_strength=0.0):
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


def buat_bunga_berkelopak(induk_list, nama, x, y, z, mat_kelopak, mat_putik, skala=1.0):
    """Membuat satu kuntum bunga 5 kelopak + putik tengah agar detail (bukan bola polos)."""
    # Putik tengah
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.009 * skala, location=(x, y, z + 0.008 * skala))
    putik = bpy.context.active_object
    putik.name = f"{nama}_Putik"
    haluskan(putik)
    putik.data.materials.append(mat_putik)
    induk_list.append(putik)

    # 5 kelopak melingkar
    for k in range(5):
        a = (2.0 * math.pi * k) / 5.0
        kx = x + math.cos(a) * 0.015 * skala
        ky = y + math.sin(a) * 0.015 * skala
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=1.0, location=(kx, ky, z + 0.006 * skala))
        kelopak = bpy.context.active_object
        kelopak.name = f"{nama}_Kelopak_{k+1}"
        kelopak.scale = (0.015 * skala, 0.010 * skala, 0.005 * skala)
        kelopak.rotation_euler = (0.0, math.radians(-12.0), a)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        haluskan(kelopak)
        kelopak.data.materials.append(mat_kelopak)
        induk_list.append(kelopak)


def buat_telur(nama, x, y, z, sudut, mat):
    """Membuat bentuk telur asli (ujung atas lebih runcing dari pangkal)."""
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0)
    for v in bm.verts:
        # Bentuk oval telur di sumbu lokal X (ujung +X sedikit lebih runcing)
        t = v.co.x
        runcing = 1.0 - 0.18 * t
        v.co.x = t * 0.031
        v.co.y = v.co.y * 0.023 * runcing
        v.co.z = v.co.z * 0.022 * runcing
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = (x, y, z)
    obj.rotation_euler = (0.0, math.radians(-8.0), sudut)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.select_set(False)
    haluskan(obj)
    obj.data.materials.append(mat)
    return obj


def bangun_sajen():
    # Palet warna hangat tradisional Indonesia
    mat_bambu = buat_material("Sajen_Tampah", (0.54, 0.36, 0.17, 1.0), roughness=0.80)
    mat_bambu_gelap = buat_material("Sajen_Anyaman", (0.40, 0.25, 0.11, 1.0), roughness=0.84)
    mat_rotan = buat_material("Sajen_IkatanRotan", (0.28, 0.16, 0.07, 1.0), roughness=0.78)
    mat_daun = buat_material("Sajen_DaunPisang", (0.11, 0.32, 0.09, 1.0), roughness=0.52)
    mat_daun_muda = buat_material("Sajen_DaunMuda", (0.19, 0.44, 0.13, 1.0), roughness=0.48)
    mat_tumpeng = buat_material("Sajen_NasiKuning", (0.93, 0.71, 0.13, 1.0), roughness=0.72)
    mat_cabai = buat_material("Sajen_Cabai", (0.82, 0.08, 0.05, 1.0), roughness=0.35)
    mat_telur = buat_material("Sajen_Telur", (0.87, 0.74, 0.56, 1.0), roughness=0.42)
    mat_tempe = buat_material("Sajen_Lauk", (0.58, 0.32, 0.12, 1.0), roughness=0.68)
    mat_mangkuk = buat_material("Sajen_Mangkuk", (0.32, 0.16, 0.09, 1.0), roughness=0.75)
    mat_dupa = buat_material("Sajen_BatangDupa", (0.22, 0.14, 0.08, 1.0), roughness=0.85)
    mat_bara = buat_material(
        "Sajen_BaraDupa",
        (1.0, 0.35, 0.05, 1.0),
        roughness=0.20,
        emission_rgba=(1.0, 0.32, 0.05, 1.0),
        emission_strength=3.5,
    )
    mat_putik = buat_material("Bunga_Putik", (0.96, 0.80, 0.15, 1.0), roughness=0.50)

    mat_bunga_list = [
        buat_material("Bunga_MawarMerah", (0.76, 0.06, 0.11, 1.0), roughness=0.52),
        buat_material("Bunga_MelatiPutih", (0.96, 0.95, 0.88, 1.0), roughness=0.46),
        buat_material("Bunga_KenangaKuning", (0.94, 0.74, 0.12, 1.0), roughness=0.52),
    ]

    bagian = []

    # 1. Tampah dari silinder + bilah anyaman silang + bingkai tepi + ikatan rotan melingkar
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.225, depth=0.014, location=(0.0, 0.0, 0.007))
    tampah = bpy.context.active_object
    tampah.name = "Tampah_Alas"
    haluskan(tampah)
    tampah.data.materials.append(mat_bambu)
    bagian.append(tampah)

    # Bilah anyaman bambu tipis bersilang di dasar tampah
    for i in range(-4, 5):
        offset = i * 0.042
        panjang = 2.0 * math.sqrt(max(0.215 * 0.215 - offset * offset, 0.001))
        for orientasi in (0, 1):
            loc = (0.0, offset, 0.0145) if orientasi == 0 else (offset, 0.0, 0.0155)
            skala = (panjang, 0.014, 0.002) if orientasi == 0 else (0.014, panjang, 0.002)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
            bilah = bpy.context.active_object
            bilah.name = f"Bilah_{orientasi}_{i}"
            bilah.scale = skala
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            bilah.data.materials.append(mat_bambu_gelap)
            bagian.append(bilah)

    # Bingkai tepi tampah (2 tingkat agar tampak seperti anyaman tepi bambu)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=40, minor_segments=12, major_radius=0.224, minor_radius=0.014, location=(0.0, 0.0, 0.020)
    )
    bingkai1 = bpy.context.active_object
    bingkai1.name = "Tampah_BingkaiBawah"
    haluskan(bingkai1)
    bingkai1.data.materials.append(mat_bambu_gelap)
    bagian.append(bingkai1)

    bpy.ops.mesh.primitive_torus_add(
        major_segments=40, minor_segments=12, major_radius=0.230, minor_radius=0.011, location=(0.0, 0.0, 0.036)
    )
    bingkai2 = bpy.context.active_object
    bingkai2.name = "Tampah_BingkaiAtas"
    haluskan(bingkai2)
    bingkai2.data.materials.append(mat_bambu)
    bagian.append(bingkai2)

    # 16 ikatan rotan melingkar di sepanjang bibir tampah
    for i in range(16):
        sudut = (2.0 * math.pi * i) / 16.0
        rx = math.cos(sudut) * 0.228
        ry = math.sin(sudut) * 0.228
        bpy.ops.mesh.primitive_torus_add(
            major_segments=12,
            minor_segments=8,
            major_radius=0.017,
            minor_radius=0.004,
            location=(rx, ry, 0.028),
            rotation=(math.radians(90.0), 0.0, sudut),
        )
        ikat = bpy.context.active_object
        ikat.name = f"Ikatan_Rotan_{i+1}"
        haluskan(ikat)
        ikat.data.materials.append(mat_rotan)
        bagian.append(ikat)

    # 2. Alas daun pisang + 10 lipatan daun pisang (samir) melingkar di tepi
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.195, depth=0.004, location=(0.0, 0.0, 0.019))
    daun = bpy.context.active_object
    daun.name = "Daun_Pisang_Alas"
    haluskan(daun)
    daun.data.materials.append(mat_daun)
    bagian.append(daun)

    for i in range(10):
        sudut = (2.0 * math.pi * i) / 10.0
        dx = math.cos(sudut) * 0.192
        dy = math.sin(sudut) * 0.192
        bpy.ops.mesh.primitive_cone_add(
            vertices=4,
            radius1=0.042,
            radius2=0.004,
            depth=0.048,
            location=(dx, dy, 0.036),
            rotation=(math.radians(-68.0), 0.0, sudut - math.radians(90.0)),
        )
        lipat = bpy.context.active_object
        lipat.name = f"Lipat_Daun_{i+1}"
        lipat.scale = (1.0, 0.35, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        lipat.data.materials.append(mat_daun_muda if i % 2 == 0 else mat_daun)
        bagian.append(lipat)

    # 3. Tumpeng mini bertingkat di tengah + hiasan pucuk daun & cabai merah
    bpy.ops.mesh.primitive_cone_add(
        vertices=28, radius1=0.068, radius2=0.010, depth=0.120, location=(0.0, 0.0, 0.021 + 0.060)
    )
    tumpeng = bpy.context.active_object
    tumpeng.name = "Tumpeng_Mini"
    haluskan(tumpeng)
    tumpeng.data.materials.append(mat_tumpeng)
    bagian.append(tumpeng)

    # Topi daun pisang kecil di puncak tumpeng
    bpy.ops.mesh.primitive_cone_add(
        vertices=16, radius1=0.020, radius2=0.002, depth=0.032, location=(0.0, 0.0, 0.140)
    )
    pucuk = bpy.context.active_object
    pucuk.name = "Pucuk_Tumpeng"
    haluskan(pucuk)
    pucuk.data.materials.append(mat_daun_muda)
    bagian.append(pucuk)

    # Hiasan cabai merah kecil di samping tumpeng
    bpy.ops.mesh.primitive_cone_add(
        vertices=12, radius1=0.007, radius2=0.002, depth=0.038,
        location=(0.042, 0.025, 0.052), rotation=(math.radians(50.0), 0.0, math.radians(-30.0))
    )
    cabai = bpy.context.active_object
    cabai.name = "Hiasan_Cabai"
    haluskan(cabai)
    cabai.data.materials.append(mat_cabai)
    bagian.append(cabai)

    # 4. Telur ayam kampung (4 butir disusun melingkar dengan perulangan)
    jumlah_telur = 4
    radius_telur = 0.112
    for i in range(jumlah_telur):
        sudut = (2.0 * math.pi * i) / jumlah_telur + math.radians(45.0)
        x = math.cos(sudut) * radius_telur
        y = math.sin(sudut) * radius_telur
        bagian.append(buat_telur(f"Telur_{i+1}", x, y, 0.042, sudut, mat_telur))

    # Lauk kecil (potongan tempe/tahu goreng) di antara telur
    for i in range(3):
        sudut = (2.0 * math.pi * i) / 3.0 + math.radians(15.0)
        lx = math.cos(sudut) * 0.105
        ly = math.sin(sudut) * 0.105
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, 0.031))
        lauk = bpy.context.active_object
        lauk.name = f"Lauk_{i+1}"
        lauk.scale = (0.032, 0.022, 0.016)
        lauk.rotation_euler = (0.0, 0.0, sudut)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        lauk.data.materials.append(mat_tempe)
        bagian.append(lauk)

    # 5. Mangkuk kecil + 2 batang dupa menyala (bara merah emissive)
    mx, my = 0.0, 0.118
    bpy.ops.mesh.primitive_cone_add(
        vertices=20, radius1=0.020, radius2=0.034, depth=0.028, location=(mx, my, 0.035)
    )
    mangkuk = bpy.context.active_object
    mangkuk.name = "Mangkuk_Dupa"
    haluskan(mangkuk)
    mangkuk.data.materials.append(mat_mangkuk)
    bagian.append(mangkuk)

    for j, miring in enumerate((-12.0, 14.0)):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=8,
            radius=0.0025,
            depth=0.095,
            location=(mx + j * 0.008 - 0.004, my, 0.088),
            rotation=(math.radians(8.0), math.radians(miring), 0.0),
        )
        dupa = bpy.context.active_object
        dupa.name = f"Dupa_{j+1}"
        dupa.data.materials.append(mat_dupa)
        bagian.append(dupa)

        # Bara menyala di ujung dupa
        ujung_x = (mx + j * 0.008 - 0.004) + math.sin(math.radians(miring)) * 0.047
        ujung_y = my - math.sin(math.radians(8.0)) * 0.047
        ujung_z = 0.088 + math.cos(math.radians(miring)) * 0.047
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.0045, location=(ujung_x, ujung_y, ujung_z))
        bara = bpy.context.active_object
        bara.name = f"Bara_Dupa_{j+1}"
        bara.data.materials.append(mat_bara)
        bagian.append(bara)

    # 6. Bunga tujuh rupa berkelopak (12 kuntum disusun melingkar dengan perulangan)
    jumlah_bunga = 12
    radius_bunga = 0.162
    for i in range(jumlah_bunga):
        sudut = (2.0 * math.pi * i) / jumlah_bunga
        bx = math.cos(sudut) * radius_bunga
        by = math.sin(sudut) * radius_bunga
        mat_bunga = mat_bunga_list[i % len(mat_bunga_list)]
        skala_b = 1.05 if i % 3 == 0 else 0.90
        buat_bunga_berkelopak(bagian, f"Bunga_{i+1}", bx, by, 0.024, mat_bunga, mat_putik, skala=skala_b)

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
