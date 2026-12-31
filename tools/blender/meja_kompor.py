"""Model 3D Meja Kompor + Kompor Gas 2 Tungku + Panci + Ketel + Tabung Gas 3kg (meja_kompor.glb).
Titik asal di tengah bawah meja (0, 0, 0), bagian depan (knop kompor) menghadap -Y di Blender (= +Z di Godot).

Jalankan:
    blender --background --python tools/blender/meja_kompor.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "meja_kompor.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.65, metallic=0.0):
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


def tambah_silinder(nama, pusat, r1, r2, tinggi, rotasi, mat, segmen=18):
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


def tambah_profil_putar(nama, pusat_xy, profil_rz, mat, segmen=20):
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


def tambah_selang(nama, daftar_titik, radius, mat, segmen=10):
    """Membuat selang gas melengkung menyambung mulus mengikuti urutan titik 3D."""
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
    for p in vektor[1:-1]:
        res = bmesh.ops.create_uvsphere(bm, u_segments=segmen, v_segments=6, radius=radius * 1.05)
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

    mat_kayu = buat_material("KayuMejaKompor", (0.34, 0.20, 0.10), roughness=0.72)
    mat_kayu_tua = buat_material("KayuRangkaKompor", (0.22, 0.12, 0.06), roughness=0.78)
    mat_kompor = buat_material("BodiKompor", (0.20, 0.21, 0.23), roughness=0.42, metallic=0.45)
    mat_atas_kompor = buat_material("PlatKompor", (0.62, 0.64, 0.66), roughness=0.35, metallic=0.65)
    mat_besi_gelap = buat_material("TungkuBesi", (0.09, 0.09, 0.10), roughness=0.65, metallic=0.35)
    mat_knop = buat_material("KnopKompor", (0.76, 0.16, 0.12), roughness=0.38)
    mat_alum = buat_material("AluminiumPanci", (0.72, 0.74, 0.76), roughness=0.30, metallic=0.72)
    mat_gagang = buat_material("GagangBakelit", (0.08, 0.08, 0.09), roughness=0.55)
    mat_lpg = buat_material("TabungLPGHijau", (0.26, 0.62, 0.28), roughness=0.42, metallic=0.15)
    mat_selang = buat_material("SelangGas", (0.10, 0.10, 0.11), roughness=0.80)

    bagian = []

    # 1. Meja kayu kompor (lebar 1.16, dalam 0.54, tinggi 0.75)
    bagian.append(tambah_kotak("PapanAtas", (0.0, 0.0, 0.732), (1.16, 0.54, 0.036), mat_kayu, bevel=0.006))
    # 4 kaki meja
    for kx in (-0.53, 0.53):
        for ky in (-0.22, 0.22):
            bagian.append(tambah_kotak(f"Kaki_{kx}_{ky}", (kx, ky, 0.36), (0.055, 0.055, 0.72), mat_kayu_tua, bevel=0.004))
    # Rak bawah di Z=0.14 (kiri & kanan untuk tabung gas + panci cadangan)
    bagian.append(tambah_kotak("RakBawah", (0.0, 0.0, 0.14), (1.06, 0.46, 0.025), mat_kayu, bevel=0.004))
    # Palang atas
    bagian.append(tambah_kotak("PalangDepan", (0.0, -0.22, 0.68), (1.04, 0.03, 0.06), mat_kayu_tua))
    bagian.append(tambah_kotak("PalangBelakang", (0.0, 0.22, 0.68), (1.04, 0.03, 0.06), mat_kayu_tua))

    # 2. Kompor gas 2 tungku di atas meja (lebar 0.72, dalam 0.40, tinggi 0.11 -> Z=0.75..0.86)
    cx_k = -0.10
    bagian.append(tambah_kotak("BodiKompor", (cx_k, 0.02, 0.805), (0.72, 0.40, 0.105), mat_kompor, bevel=0.008))
    bagian.append(tambah_kotak("PlatKomporAtas", (cx_k, 0.02, 0.860), (0.70, 0.38, 0.010), mat_atas_kompor, bevel=0.003))
    # 2 tungku + kisi penopang panci + 2 knop depan
    for tx in (cx_k - 0.18, cx_k + 0.18):
        bagian.append(tambah_silinder(f"Tungku_{tx}", (tx, 0.02, 0.870), 0.055, 0.050, 0.016, (0, 0, 0), mat_besi_gelap, segmen=14))
        for sudut in (0.0, math.pi / 4, math.pi / 2, 3 * math.pi / 4):
            bagian.append(
                tambah_silinder(
                    f"Kisi_{tx}_{sudut}",
                    (tx, 0.02, 0.876),
                    0.006,
                    0.006,
                    0.20,
                    (math.pi / 2, 0.0, sudut),
                    mat_besi_gelap,
                    segmen=6,
                )
            )
        # Knop putar depan kompor (hadap -Y)
        bagian.append(tambah_silinder(f"Knop_{tx}", (tx, -0.186, 0.808), 0.020, 0.018, 0.022, (math.pi / 2, 0, 0), mat_knop, segmen=12))

    # 3. Panci aluminium bertutup di tungku kiri (cx_k - 0.18)
    px = cx_k - 0.18
    bagian.append(tambah_silinder("BadanPanci", (px, 0.02, 0.945), 0.095, 0.102, 0.13, (0, 0, 0), mat_alum, segmen=18))
    bagian.append(tambah_silinder("TutupPanci", (px, 0.02, 1.015), 0.104, 0.060, 0.022, (0, 0, 0), mat_alum, segmen=18))
    bagian.append(tambah_silinder("KenopTutupPanci", (px, 0.02, 1.035), 0.014, 0.016, 0.022, (0, 0, 0), mat_gagang, segmen=10))
    for gx in (-0.115, 0.115):
        bagian.append(tambah_kotak(f"KupingPanci_{gx}", (px + gx, 0.02, 0.98), (0.030, 0.036, 0.016), mat_gagang, bevel=0.003))

    # 4. Ketel / cerek air di tungku kanan (cx_k + 0.18)
    kx_c = cx_k + 0.18
    bagian.append(
        tambah_profil_putar(
            "BadanKetel",
            (kx_c, 0.02),
            [
                (0.082, 0.882),
                (0.092, 0.915),
                (0.088, 0.965),
                (0.056, 1.005),
                (0.048, 1.015),
            ],
            mat_alum,
            segmen=18,
        )
    )
    bagian.append(tambah_silinder("TutupKetel", (kx_c, 0.02, 1.022), 0.046, 0.015, 0.018, (0, 0, 0), mat_gagang, segmen=12))
    # Corong ketel
    bagian.append(tambah_silinder("CorongKetel", (kx_c + 0.095, 0.02, 0.965), 0.016, 0.010, 0.085, (0, 0.85, 0), mat_alum, segmen=10))
    # Gagang melengkung atas ketel
    bagian.append(tambah_kotak("GagangKetelAtas", (kx_c, 0.02, 1.065), (0.11, 0.016, 0.016), mat_gagang, bevel=0.004))
    bagian.append(tambah_kotak("GagangKetelKiri", (kx_c - 0.052, 0.02, 1.032), (0.014, 0.014, 0.065), mat_gagang))
    bagian.append(tambah_kotak("GagangKetelKanan", (kx_c + 0.052, 0.02, 1.032), (0.014, 0.014, 0.065), mat_gagang))

    # 5. Tabung Gas LPG 3kg ("Gas Melon" hijau) di rak bawah kanan (x=0.33, y=0.0, z_alas=0.153)
    lx, ly = 0.33, 0.02
    bagian.append(
        tambah_profil_putar(
            "TabungLPG",
            (lx, ly),
            [
                (0.095, 0.153),
                (0.098, 0.180),
                (0.125, 0.215),
                (0.130, 0.275),
                (0.130, 0.375),
                (0.115, 0.430),
                (0.068, 0.458),
                (0.055, 0.462),
            ],
            mat_lpg,
            segmen=20,
        )
    )
    # Cincin pelindung kepala tabung gas + regulator + selang menyambung rapi ke belakang kompor
    bagian.append(tambah_silinder("LeherLPG", (lx, ly, 0.488), 0.068, 0.065, 0.058, (0, 0, 0), mat_lpg, segmen=16))
    bagian.append(tambah_silinder("RegulatorLPG", (lx, ly, 0.502), 0.024, 0.024, 0.048, (0, 0, 0), mat_atas_kompor, segmen=12))
    # Nepel sambungan selang di belakang kanan kompor (bodi kompor belakang di y = 0.22)
    bagian.append(tambah_silinder("NepelKompor", (0.14, 0.228, 0.805), 0.011, 0.011, 0.026, (math.pi / 2, 0, 0), mat_atas_kompor, segmen=10))
    # Selang hitam menyambung penuh dari regulator tabung -> belakang meja -> masuk nepel kompor
    titik_selang = [
        (lx, ly + 0.018, 0.512),
        (lx, ly + 0.135, 0.525),
        (lx - 0.01, 0.250, 0.585),
        (lx - 0.03, 0.258, 0.720),
        (lx - 0.06, 0.255, 0.798),
        (0.20, 0.248, 0.805),
        (0.14, 0.236, 0.805),
        (0.14, 0.220, 0.805),
    ]
    bagian.append(tambah_selang("SelangGasPenuh", titik_selang, 0.0085, mat_selang, segmen=10))

    gabung_objek(bagian, "MejaKompor")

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
