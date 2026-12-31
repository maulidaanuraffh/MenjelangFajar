"""Model 3D Perlengkapan Meja Dapur: Tudung Saji + Mejikom (Magic Com) + Kabel & Colokan Tembok (perlengkapan_dapur.glb).
Titik asal (0, 0, 0) tepat di alas meja (MejaDapur1 di Z=16.28, Y=0.75; tembok utara berada di +0.28 m arah +Y Blender / -Z Godot).

Jalankan:
    blender --background --python tools/blender/perlengkapan_dapur.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "perlengkapan_dapur.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.6, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def tambah_kotak(nama, pusat, ukuran, rotasi, mat, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=ukuran, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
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
    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def tambah_silinder(nama, pusat, r1, r2, tinggi, rotasi, mat, segmen=20):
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


def tambah_profil_putar(nama, pusat_xy, profil_rz, mat, segmen=24):
    bm = bmesh.new()
    cincin = []
    cx, cy = pusat_xy
    for r, z in profil_rz:
        ring = []
        for i in range(segmen):
            a = (2.0 * math.pi * i) / segmen
            ring.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
        cincin.append(ring)
    for j in range(len(cincin) - 1):
        r0, r1 = cincin[j], cincin[j + 1]
        for i in range(segmen):
            ni = (i + 1) % segmen
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    if profil_rz[0][0] > 0.001:
        bm.faces.new(list(reversed(cincin[0])))
    if profil_rz[-1][0] > 0.001:
        bm.faces.new(cincin[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def tambah_kabel(nama, daftar_titik, radius, mat, segmen=10):
    """Membuat kabel/selang silinder menyambung mulus mengikuti urutan titik 3D."""
    bm = bmesh.new()
    vektor = [Vector(p) for p in daftar_titik]
    for i in range(len(vektor) - 1):
        p0, p1 = vektor[i], vektor[i + 1]
        arah = p1 - p0
        panjang = arah.length
        if panjang < 1e-5:
            continue
        tengah = (p0 + p1) * 0.5
        rot = Vector((0, 0, 1)).rotation_difference(arah.normalized()).to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segmen,
            radius1=radius,
            radius2=radius,
            depth=panjang,
        )
        bmesh.ops.transform(bm, matrix=Matrix.Translation(tengah) @ rot, verts=res["verts"])
    # Sambungan bola kecil di setiap tekukan agar mulus tanpa celah
    for p in vektor[1:-1]:
        res = bmesh.ops.create_uvsphere(bm, u_segments=segmen, v_segments=6, radius=radius * 1.04)
        bmesh.ops.translate(bm, vec=p, verts=res["verts"])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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

    mat_anyam = buat_material("AnyamanTudungSaji", (0.68, 0.52, 0.30), roughness=0.82)
    mat_pinggir = buat_material("LisTudungSaji", (0.42, 0.24, 0.12), roughness=0.78)

    mat_mj_putih = buat_material("MejikomPutih", (0.88, 0.87, 0.84), roughness=0.36)
    mat_mj_aksen = buat_material("MejikomMarun", (0.62, 0.14, 0.18), roughness=0.40)
    mat_mj_abu = buat_material("MejikomAbu", (0.28, 0.29, 0.31), roughness=0.48)
    mat_mj_krom = buat_material("MejikomKrom", (0.78, 0.80, 0.82), roughness=0.25, metallic=0.75)
    mat_led_warm = buat_material(
        "LedWarmMejikom", (0.95, 0.72, 0.16), roughness=0.2, emission=(1.0, 0.75, 0.18), emission_strength=2.6
    )
    mat_led_mati = buat_material("LedCookMati", (0.35, 0.10, 0.10), roughness=0.4)

    mat_stopkontak = buat_material("StopkontakPutih", (0.86, 0.85, 0.81), roughness=0.48)
    mat_lubang = buat_material("LubangStopkontak", (0.12, 0.12, 0.13), roughness=0.80)
    mat_kabel = buat_material("KabelHitam", (0.08, 0.08, 0.09), roughness=0.72)

    bagian = []

    # 1. Tudung Saji anyaman bambu di sisi kiri meja (x=-0.18, y=0.01)
    tx, ty = -0.18, 0.01
    bagian.append(
        tambah_profil_putar(
            "TudungSaji",
            (tx, ty),
            [
                (0.195, 0.002),
                (0.190, 0.035),
                (0.168, 0.085),
                (0.125, 0.132),
                (0.065, 0.162),
                (0.022, 0.172),
            ],
            mat_anyam,
            segmen=22,
        )
    )
    bagian.append(tambah_silinder("LisTudung", (tx, ty, 0.008), 0.198, 0.196, 0.014, (0, 0, 0), mat_pinggir, segmen=22))
    bagian.append(tambah_silinder("PeganganTudung", (tx, ty, 0.184), 0.018, 0.014, 0.026, (0, 0, 0), mat_pinggir, segmen=12))

    # 2. Mejikom (Magic Com / Rice Cooker) di sisi kanan meja (x=0.20, y=0.01)
    mx, my = 0.20, 0.01
    # Kaki karet kecil
    for a in (0.6, 2.5, 4.2, 5.7):
        bagian.append(
            tambah_silinder(
                f"KakiMJ_{a:.1f}",
                (mx + 0.09 * math.cos(a), my + 0.09 * math.sin(a), 0.006),
                0.015,
                0.016,
                0.012,
                (0, 0, 0),
                mat_mj_abu,
                segmen=8,
            )
        )
    # Bodi utama silinder putih + lis bawah + pita aksen marun
    bagian.append(
        tambah_profil_putar(
            "BodiMejikom",
            (mx, my),
            [
                (0.112, 0.010),
                (0.126, 0.028),
                (0.128, 0.175),
                (0.122, 0.188),
            ],
            mat_mj_putih,
            segmen=24,
        )
    )
    # Pita hiasan marun melingkar khas Magic Com Indonesia
    bagian.append(tambah_silinder("PitaMejikom", (mx, my, 0.115), 0.1295, 0.1295, 0.042, (0, 0, 0), mat_mj_aksen, segmen=24))
    # Tutup atas berkubah + engsel belakang + tombol buka tutup + katup uap
    bagian.append(
        tambah_profil_putar(
            "TutupMejikom",
            (mx, my),
            [
                (0.124, 0.188),
                (0.122, 0.208),
                (0.106, 0.226),
                (0.068, 0.236),
                (0.020, 0.240),
            ],
            mat_mj_putih,
            segmen=24,
        )
    )
    bagian.append(tambah_kotak("EngselTutup", (mx, my + 0.122, 0.194), (0.056, 0.026, 0.032), (0, 0, 0), mat_mj_abu, bevel=0.004))
    bagian.append(tambah_kotak("TombolBuka", (mx, my - 0.122, 0.194), (0.046, 0.016, 0.022), (0, 0, 0), mat_mj_krom, bevel=0.003))
    bagian.append(tambah_silinder("KatupUap", (mx + 0.038, my + 0.035, 0.238), 0.022, 0.020, 0.018, (0, 0, 0), mat_mj_abu, segmen=14))
    # Gagang jinjing melengkung di sisi kiri & kanan
    for sx in (-0.132, 0.132):
        bagian.append(tambah_kotak(f"KupingMJ_{sx}", (mx + sx, my, 0.165), (0.016, 0.036, 0.028), (0, 0, 0), mat_mj_abu, bevel=0.003))

    # Panel depan Cook/Warm menghadap -Y + sakelar + 2 LED (Warm menyala kuning!)
    bagian.append(tambah_kotak("PanelMJ", (mx, my - 0.126, 0.072), (0.066, 0.016, 0.076), (0, 0, 0), mat_mj_abu, bevel=0.004))
    bagian.append(tambah_kotak("TuasCook", (mx, my - 0.136, 0.054), (0.030, 0.016, 0.018), (0, 0, 0), mat_mj_putih, bevel=0.003))
    bagian.append(tambah_silinder("LedWarm", (mx - 0.014, my - 0.135, 0.090), 0.006, 0.006, 0.006, (math.pi / 2, 0, 0), mat_led_warm, segmen=10))
    bagian.append(tambah_silinder("LedCook", (mx + 0.014, my - 0.135, 0.090), 0.006, 0.006, 0.006, (math.pi / 2, 0, 0), mat_led_mati, segmen=10))

    # 3. Stopkontak / Colokan Listrik nempel rata di tembok utara (y = +0.28, tinggi z = 0.26 di atas meja)
    # MejaDapur1 di Z=16.28, tembok utara di Z=16.00 -> jarak tembok dari pusat meja = +0.28 di Blender +Y!
    sx_col, sy_wall, sz_col = mx + 0.02, 0.280, 0.260
    bagian.append(tambah_kotak("BoksStopkontak", (sx_col, sy_wall - 0.010, sz_col), (0.088, 0.020, 0.088), (0, 0, 0), mat_stopkontak, bevel=0.004))
    bagian.append(tambah_silinder("CekunganColokan", (sx_col, sy_wall - 0.020, sz_col), 0.026, 0.026, 0.006, (math.pi / 2, 0, 0), mat_lubang, segmen=16))
    # Kepala steker hitam tertancap masuk ke stopkontak
    bagian.append(tambah_silinder("StekerColokan", (sx_col, sy_wall - 0.036, sz_col), 0.018, 0.015, 0.036, (math.pi / 2, 0, 0), mat_kabel, segmen=14))
    bagian.append(tambah_silinder("LeherSteker", (sx_col, sy_wall - 0.056, sz_col - 0.010), 0.007, 0.009, 0.022, (0.65, 0, 0), mat_kabel, segmen=10))

    # 4. Kabel listrik hitam menyambung mulus dari belakang bawah Mejikom ke steker di tembok!
    titik_kabel = [
        (mx + 0.02, my + 0.118, 0.038),
        (mx + 0.03, my + 0.165, 0.032),
        (mx + 0.04, my + 0.215, 0.055),
        (sx_col + 0.01, sy_wall - 0.062, 0.125),
        (sx_col, sy_wall - 0.062, 0.205),
        (sx_col, sy_wall - 0.056, sz_col - 0.010),
    ]
    bagian.append(tambah_kabel("KabelMejikom", titik_kabel, 0.0048, mat_kabel, segmen=8))

    gabung_objek(bagian, "PerlengkapanDapur")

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
