"""Model 3D Pohon Kampung Low-Poly (pohon.glb) untuk Menjelang Fajar.
Menghasilkan pohon tropis berbatang bercabang dengan akar melebar dan tajuk daun berlapis.
Titik asal di pangkal batang (0, 0, 0), tinggi ~4.4 m.

Jalankan:
    blender --background --python tools/blender/pohon.py
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "pohon.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.9):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def tambah_segmen_batang(bm, titik_daftar, radius_daftar, segmen=7):
    """Membangun tabung melengkung (batang/cabang) sepanjang daftar titik dan radius."""
    cincin = []
    for idx, (pt, rad) in enumerate(zip(titik_daftar, radius_daftar)):
        if idx == 0:
            arah = (titik_daftar[1] - pt).normalized()
        elif idx == len(titik_daftar) - 1:
            arah = (pt - titik_daftar[idx - 1]).normalized()
        else:
            arah = (titik_daftar[idx + 1] - titik_daftar[idx - 1]).normalized()

        ref = Vector((1, 0, 0)) if abs(arah.x) < 0.8 else Vector((0, 1, 0))
        u = arah.cross(ref).normalized()
        v = arah.cross(u).normalized()

        verts = []
        for s in range(segmen):
            sudut = 2.0 * math.pi * s / segmen
            # Sedikit tekstur lekukan kulit kayu di pangkal
            fluktuasi = 1.0 + (0.14 * math.sin(sudut * 3.0) if idx == 0 else 0.0)
            r = rad * fluktuasi
            pos = pt + (u * math.cos(sudut) + v * math.sin(sudut)) * r
            verts.append(bm.verts.new(pos))
        cincin.append(verts)

    for i in range(len(cincin) - 1):
        c0, c1 = cincin[i], cincin[i + 1]
        for s in range(segmen):
            sn = (s + 1) % segmen
            bm.faces.new((c0[s], c0[sn], c1[sn], c1[s]))

    # Tutup ujung atas
    bm.faces.new(cincin[-1])


def buat_batang(mat_kulit):
    bm = bmesh.new()

    # Batang utama sedikit melengkung organik
    titik_utama = [
        Vector((0.0, 0.0, 0.0)),
        Vector((0.04, 0.02, 0.55)),
        Vector((0.08, -0.03, 1.35)),
        Vector((0.03, -0.05, 2.15)),
        Vector((-0.02, 0.01, 2.85)),
    ]
    rad_utama = [0.30, 0.21, 0.17, 0.14, 0.09]
    tambah_segmen_batang(bm, titik_utama, rad_utama, segmen=8)

    # 4 akar permukaan menyebar di pangkal
    for k in range(4):
        ang = k * (math.pi * 0.5) + 0.35
        dx, dy = math.cos(ang), math.sin(ang)
        titik_akar = [
            Vector((dx * 0.12, dy * 0.12, 0.38)),
            Vector((dx * 0.34, dy * 0.34, 0.14)),
            Vector((dx * 0.52, dy * 0.52, -0.02)),
        ]
        tambah_segmen_batang(bm, titik_akar, [0.11, 0.08, 0.04], segmen=5)

    # 4 cabang utama menyebar ke tajuk
    cabang_specs = [
        (Vector((0.05, -0.04, 1.95)), Vector((0.62, 0.32, 2.70)), Vector((0.95, 0.52, 3.10))),
        (Vector((0.04, -0.04, 2.05)), Vector((-0.58, 0.38, 2.75)), Vector((-0.88, 0.62, 3.15))),
        (Vector((0.02, -0.02, 2.20)), Vector((0.45, -0.58, 2.95)), Vector((0.72, -0.82, 3.30))),
        (Vector((0.00, 0.00, 2.35)), Vector((-0.52, -0.45, 3.05)), Vector((-0.78, -0.68, 3.45))),
    ]
    for p0, p1, p2 in cabang_specs:
        tambah_segmen_batang(bm, [p0, p1, p2], [0.10, 0.075, 0.045], segmen=6)

    mesh = bpy.data.meshes.new("BatangPohon")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("Batang", mesh)
    obj.data.materials.append(mat_kulit)
    bpy.context.collection.objects.link(obj)
    return obj


def buat_gumpalan_daun(nama, pusat, skala, seed, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * skala[0] + pusat[0]
        v.co.y = v.co.y * skala[1] + pusat[1]
        v.co.z = v.co.z * skala[2] + pusat[2]

    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    bersihkan_scene()

    mat_kulit = buat_material("KulitKayu", (0.24, 0.16, 0.10), roughness=0.95)
    mat_daun_gelap = buat_material("DaunGelap", (0.11, 0.23, 0.09), roughness=0.92)
    mat_daun_sedang = buat_material("DaunSedang", (0.16, 0.30, 0.12), roughness=0.90)
    mat_daun_terang = buat_material("DaunTerang", (0.21, 0.36, 0.14), roughness=0.88)

    semua = [buat_batang(mat_kulit)]

    # Tajuk berlapis (9 gumpalan daun rimbun bertingkat)
    gumpalan = [
        ("TajukTengah", (0.0, 0.0, 3.65), (1.15, 1.10, 0.85), 11, mat_daun_sedang),
        ("TajukPuncak", (-0.08, 0.06, 4.20), (0.82, 0.78, 0.62), 22, mat_daun_terang),
        ("TajukCabang1", (0.98, 0.52, 3.15), (0.88, 0.82, 0.65), 33, mat_daun_gelap),
        ("TajukCabang2", (-0.92, 0.60, 3.22), (0.85, 0.80, 0.64), 44, mat_daun_sedang),
        ("TajukCabang3", (0.76, -0.82, 3.35), (0.86, 0.84, 0.66), 55, mat_daun_gelap),
        ("TajukCabang4", (-0.80, -0.68, 3.45), (0.82, 0.78, 0.62), 66, mat_daun_sedang),
        ("TajukBawah1", (0.45, 0.88, 2.85), (0.68, 0.65, 0.52), 77, mat_daun_gelap),
        ("TajukBawah2", (-0.52, -0.15, 2.92), (0.72, 0.70, 0.54), 88, mat_daun_gelap),
        ("TajukAtasDepan", (0.38, -0.30, 3.92), (0.74, 0.72, 0.58), 99, mat_daun_terang),
    ]
    for nama, pusat, skala, seed, mat in gumpalan:
        semua.append(buat_gumpalan_daun(nama, pusat, skala, seed, mat))

    # Gabungkan jadi 1 mesh tunggal agar ringan untuk GPU instancing (MultiMesh)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in semua:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = semua[0]
    bpy.ops.object.join()
    semua[0].name = "Pohon"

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
