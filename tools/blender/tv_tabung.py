"""Model 3D TV Tabung Jadul (CRT) + Meja Bufet Kayu (tv_tabung.glb) untuk Menjelang Fajar.
Titik asal di tengah bawah meja (0, 0, 0), menghadap ke +Z (layar menghadap +Z di Godot).
Mesh layar dipisah dengan nama 'LayarTV' supaya mudah dipasangi shader semut TV atau ViewportTexture video di Godot.

Jalankan:
    blender --background --python tools/blender/tv_tabung.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "tv_tabung.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.75, metallic=0.0):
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


def tambah_silinder(nama, pusat, radius, tinggi, rotasi, mat, segmen=12):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmen,
        radius1=radius,
        radius2=radius,
        depth=tinggi,
    )
    mat_rot = Matrix.Rotation(rotasi[0], 4, "X") @ Matrix.Rotation(rotasi[1], 4, "Y") @ Matrix.Rotation(rotasi[2], 4, "Z")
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


def buat_layar_crt(mat_layar):
    """Layar kaca CRT sedikit cembung menghadap -Y di Blender (= +Z di Godot), lengkap dengan UV 0..1."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nx, nz = 10, 8
    lebar, tinggi = 0.44, 0.34
    y_depan = -0.198
    z_tengah = 0.87

    grid = []
    for iz in range(nz + 1):
        baris = []
        v = iz / nz
        z_lokal = (v - 0.5) * tinggi
        for ix in range(nx + 1):
            u = ix / nx
            x_lokal = (u - 0.5) * lebar
            # Efek cembung tabung CRT di tengah layar
            r2 = ((u - 0.5) * 2.0) ** 2 + ((v - 0.5) * 2.0) ** 2
            cembung = 0.020 * max(0.0, 1.0 - 0.65 * r2)
            baris.append(bm.verts.new((x_lokal - 0.035, y_depan - cembung, z_tengah + z_lokal)))
        grid.append(baris)

    for iz in range(nz):
        for ix in range(nx):
            v00 = grid[iz][ix]
            v10 = grid[iz][ix + 1]
            v11 = grid[iz + 1][ix + 1]
            v01 = grid[iz + 1][ix]
            face = bm.faces.new((v00, v10, v11, v01))
            uvs = [
                (ix / nx, 1.0 - iz / nz),
                ((ix + 1) / nx, 1.0 - iz / nz),
                ((ix + 1) / nx, 1.0 - (iz + 1) / nz),
                (ix / nx, 1.0 - (iz + 1) / nz),
            ]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("LayarTV")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("LayarTV", mesh)
    obj.data.materials.append(mat_layar)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    bersihkan_scene()

    # Material (Blender -Y = Godot +Z depan)
    mat_kayu = buat_material("KayuMejaTV", (0.28, 0.16, 0.09), roughness=0.78)
    mat_kayu_gelap = buat_material("KayuGelap", (0.19, 0.10, 0.06), roughness=0.82)
    mat_kuningan = buat_material("Kuningan", (0.78, 0.62, 0.25), roughness=0.35, metallic=0.85)
    mat_plastik_tv = buat_material("PlastikTV", (0.11, 0.11, 0.12), roughness=0.62)
    mat_plastik_abu = buat_material("PlastikAbu", (0.22, 0.22, 0.24), roughness=0.68)
    mat_logam = buat_material("LogamAntena", (0.72, 0.74, 0.76), roughness=0.28, metallic=0.90)
    mat_led = buat_material("LedMerah", (0.85, 0.12, 0.10), roughness=0.3)
    mat_layar = buat_material("LayarCRT", (0.10, 0.13, 0.16), roughness=0.18)

    # --- 1. MEJA BUFET TV KAYU (1.04 x 0.58 x 0.46 m) ---
    # Papan atas & bawah
    tambah_kotak("MejaAtas", (0.0, 0.0, 0.56), (1.04, 0.46, 0.04), mat_kayu, bevel=0.006)
    tambah_kotak("MejaBawah", (0.0, 0.0, 0.14), (0.98, 0.42, 0.035), mat_kayu_gelap, bevel=0.004)
    tambah_kotak("RakTengah", (0.0, 0.0, 0.35), (0.94, 0.38, 0.025), mat_kayu_gelap)
    # Dinding samping & belakang bufet
    tambah_kotak("SisiKiri", (-0.48, 0.0, 0.35), (0.035, 0.42, 0.40), mat_kayu)
    tambah_kotak("SisiKanan", (0.48, 0.0, 0.35), (0.035, 0.42, 0.40), mat_kayu)
    tambah_kotak("SekatKiri", (-0.20, 0.0, 0.35), (0.025, 0.38, 0.39), mat_kayu_gelap)
    tambah_kotak("SekatKanan", (0.20, 0.0, 0.35), (0.025, 0.38, 0.39), mat_kayu_gelap)
    tambah_kotak("PapanBelakang", (0.0, 0.20, 0.35), (0.98, 0.02, 0.40), mat_kayu_gelap)
    # 2 Pintu lemari kecil kiri-kanan + kenop kuningan
    tambah_kotak("PintuKiri", (-0.34, -0.205, 0.35), (0.25, 0.02, 0.37), mat_kayu, bevel=0.004)
    tambah_kotak("PintuKanan", (0.34, -0.205, 0.35), (0.25, 0.02, 0.37), mat_kayu, bevel=0.004)
    tambah_silinder("KenopKiri", (-0.25, -0.222, 0.36), 0.012, 0.018, (math.pi / 2, 0, 0), mat_kuningan)
    tambah_silinder("KenopKanan", (0.25, -0.222, 0.36), 0.012, 0.018, (math.pi / 2, 0, 0), mat_kuningan)
    # 4 Kaki kayu
    for kx in (-0.44, 0.44):
        for ky in (-0.17, 0.17):
            tambah_kotak(f"Kaki_{kx}_{ky}", (kx, ky, 0.065), (0.055, 0.055, 0.13), mat_kayu_gelap)
    # Pemutar VCD jadul di rak tengah
    tambah_kotak("VcdPlayer", (0.0, -0.02, 0.39), (0.34, 0.24, 0.055), mat_plastik_tv, bevel=0.004)
    tambah_kotak("VcdTray", (-0.05, -0.141, 0.395), (0.14, 0.006, 0.018), mat_plastik_abu)

    # --- 2. TV TABUNG CRT (duduk di atas meja Y = 0.58 m) ---
    # Kaki karet alas TV
    tambah_kotak("AlasTV", (0.0, -0.02, 0.595), (0.56, 0.34, 0.03), mat_plastik_tv)
    # Kabinet depan TV (0.64 x 0.48 x 0.24 m)
    tambah_kotak("BodiDepanTV", (0.0, -0.08, 0.85), (0.64, 0.24, 0.48), mat_plastik_tv, bevel=0.018)
    # Tabung belakang CRT yang meruncing ke belakang (+Y)
    tambah_kotak("TabungTengah", (0.0, 0.09, 0.85), (0.48, 0.16, 0.36), mat_plastik_tv, bevel=0.015)
    tambah_kotak("TabungBelakang", (0.0, 0.19, 0.85), (0.30, 0.10, 0.24), mat_plastik_abu, bevel=0.01)
    # Bingkai dalam layar (bezel)
    tambah_kotak("BezelAtas", (-0.035, -0.196, 1.055), (0.49, 0.022, 0.038), mat_plastik_abu)
    tambah_kotak("BezelBawah", (-0.035, -0.196, 0.685), (0.49, 0.022, 0.038), mat_plastik_abu)
    tambah_kotak("BezelKiri", (-0.268, -0.196, 0.87), (0.038, 0.022, 0.40), mat_plastik_abu)
    tambah_kotak("BezelKanan", (0.198, -0.196, 0.87), (0.038, 0.022, 0.40), mat_plastik_abu)
    # Panel speaker & tombol putar di sisi kanan depan TV
    for i in range(6):
        tambah_kotak(f"KisiSpeaker_{i}", (0.265, -0.201, 0.99 - i * 0.028), (0.065, 0.008, 0.010), mat_plastik_abu)
    tambah_silinder("KenopChannel", (0.265, -0.206, 0.78), 0.018, 0.016, (math.pi / 2, 0, 0), mat_plastik_abu)
    tambah_silinder("KenopVolume", (0.265, -0.206, 0.72), 0.018, 0.016, (math.pi / 2, 0, 0), mat_plastik_abu)
    tambah_silinder("LedPower", (0.265, -0.203, 0.655), 0.007, 0.008, (math.pi / 2, 0, 0), mat_led)

    # Antena kelinci (V-shape) di atas TV
    tambah_silinder("PangkalAntena", (0.0, -0.02, 1.105), 0.045, 0.03, (0, 0, 0), mat_plastik_abu)
    tambah_silinder("AntenaKiri", (-0.15, 0.02, 1.29), 0.0055, 0.42, (0.12, -0.62, 0), mat_logam, segmen=8)
    tambah_silinder("AntenaKanan", (0.15, 0.02, 1.29), 0.0055, 0.42, (0.12, 0.62, 0), mat_logam, segmen=8)

    # Gabungkan semua bodi meja + TV + antena jadi 1 mesh ('BadanMejaTV'), pisahkan 'LayarTV' sendiri
    semua_bodi = [o for o in bpy.context.collection.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in semua_bodi:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = semua_bodi[0]
    bpy.ops.object.join()
    semua_bodi[0].name = "BadanMejaTV"

    # Layar TV terpisah agar bisa diberi shader semut / ViewportTexture video di Godot
    buat_layar_crt(mat_layar)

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
