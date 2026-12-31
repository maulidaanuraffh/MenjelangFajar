"""Model 3D Dispenser Tinggi + Galon Air 19L (dispenser.glb) untuk Menjelang Fajar.
Titik asal di tengah bawah dispenser (0, 0, 0), bagian depan (kran) menghadap -Y di Blender (= +Z di Godot).
Terdiri dari 2 mesh:
- BadanDispenser (bodi dispenser, lemari bawah, ceruk kran merah/biru, tatakan, LED, air di dalam galon)
- GalonKaca (botol galon 19L berlekuk khas Indonesia, semi-transparan kebiruan)

Jalankan:
    blender --background --python tools/blender/dispenser.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "dispenser.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.6, metallic=0.0, alpha=1.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if emission is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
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


def tambah_silinder(nama, pusat, radius1, radius2, tinggi, rotasi, mat, segmen=18):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmen,
        radius1=radius1,
        radius2=radius2,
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


def buat_profil_putar(nama, profil_rz, mat, segmen=22, tutup_bawah=True, tutup_atas=True):
    """Buat mesh hasil putaran (lathe) dari daftar (radius, z)."""
    bm = bmesh.new()
    cincin = []
    for r, z in profil_rz:
        ring = []
        for i in range(segmen):
            sudut = (2.0 * math.pi * i) / segmen
            ring.append(bm.verts.new((r * math.cos(sudut), r * math.sin(sudut), z)))
        cincin.append(ring)

    for j in range(len(cincin) - 1):
        r0 = cincin[j]
        r1 = cincin[j + 1]
        for i in range(segmen):
            ni = (i + 1) % segmen
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if tutup_bawah and profil_rz[0][0] > 0.001:
        bm.faces.new(list(reversed(cincin[0])))
    if tutup_atas and profil_rz[-1][0] > 0.001:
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


def gabung_objek(daftar_objek, nama_hasil):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in daftar_objek:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = daftar_objek[0]
    bpy.ops.object.join()
    hasil = bpy.context.view_layer.objects.active
    hasil.name = nama_hasil
    return hasil


def bangun():
    bersihkan_scene()

    # Palet warna dispenser rumahan Indonesia
    mat_bodi = buat_material("BodiPutihGading", (0.85, 0.84, 0.80), roughness=0.45)
    mat_aksen = buat_material("AksenBiruAbu", (0.24, 0.34, 0.44), roughness=0.42)
    mat_ceruk = buat_material("CerukGelap", (0.14, 0.15, 0.17), roughness=0.55)
    mat_karet = buat_material("KaretGelap", (0.09, 0.09, 0.10), roughness=0.80)
    mat_kran_panas = buat_material("KranPanas", (0.78, 0.16, 0.14), roughness=0.35)
    mat_kran_dingin = buat_material("KranDingin", (0.14, 0.42, 0.80), roughness=0.35)
    mat_led_merah = buat_material(
        "LedMerah", (0.95, 0.20, 0.15), roughness=0.2, emission=(1.0, 0.22, 0.15), emission_strength=2.2
    )
    mat_led_hijau = buat_material(
        "LedHijau", (0.20, 0.88, 0.35), roughness=0.2, emission=(0.22, 0.95, 0.38), emission_strength=1.8
    )
    mat_tutup_galon = buat_material("TutupGalon", (0.10, 0.32, 0.68), roughness=0.40)
    mat_air = buat_material("AirGalon", (0.48, 0.78, 0.94), roughness=0.15)
    mat_label = buat_material("LabelGalon", (0.12, 0.40, 0.78), roughness=0.45)
    mat_galon_kaca = buat_material("GalonKaca", (0.34, 0.70, 0.94), roughness=0.12, alpha=0.42)

    bagian_bodi = []

    # 1. Empat kaki karet (Z = 0.00 .. 0.025)
    for sx in (-0.13, 0.13):
        for sy in (-0.13, 0.13):
            bagian_bodi.append(
                tambah_silinder(f"Kaki_{sx}_{sy}", (sx, sy, 0.0125), 0.022, 0.022, 0.025, (0, 0, 0), mat_karet, segmen=10)
            )

    # 2. Badan utama dispenser (lebar X=0.34, dalam Y=0.34, tinggi Z=0.025..0.93)
    # Bagian bawah (lemari penyimpanan, Z=0.025..0.52)
    bagian_bodi.append(tambah_kotak("BodiBawah", (0.0, 0.0, 0.272), (0.34, 0.34, 0.495), mat_bodi, bevel=0.012))
    # Pintu lemari depan sedikit menonjol (hadap -Y)
    bagian_bodi.append(tambah_kotak("PintuLemari", (0.0, -0.172, 0.272), (0.30, 0.014, 0.44), mat_bodi, bevel=0.006))
    # Pegangan cekung pintu lemari
    bagian_bodi.append(tambah_kotak("PeganganPintu", (0.0, -0.180, 0.455), (0.09, 0.010, 0.020), mat_ceruk, bevel=0.003))

    # Bagian tengah di belakang ceruk kran (Z=0.52..0.77)
    bagian_bodi.append(tambah_kotak("BodiTengahBelakang", (0.0, 0.045, 0.645), (0.34, 0.25, 0.25), mat_bodi, bevel=0.010))
    # Dinding samping kiri & kanan ceruk kran
    bagian_bodi.append(tambah_kotak("DindingCerukKiri", (-0.145, -0.115, 0.645), (0.05, 0.11, 0.25), mat_bodi, bevel=0.006))
    bagian_bodi.append(tambah_kotak("DindingCerukKanan", (0.145, -0.115, 0.645), (0.05, 0.11, 0.25), mat_bodi, bevel=0.006))
    # Latar ceruk kran (gelap)
    bagian_bodi.append(tambah_kotak("LatarCeruk", (0.0, -0.082, 0.645), (0.24, 0.015, 0.23), mat_ceruk))

    # Tatakan tetesan air (drip tray) di dasar ceruk
    bagian_bodi.append(tambah_kotak("TatakanAir", (0.0, -0.135, 0.532), (0.25, 0.095, 0.024), mat_ceruk, bevel=0.004))
    for gx in (-0.09, -0.045, 0.0, 0.045, 0.09):
        bagian_bodi.append(tambah_kotak(f"Kisi_{gx}", (gx, -0.135, 0.546), (0.012, 0.075, 0.006), mat_karet))

    # 3. Bagian atas dispenser & panel aksen (Z=0.77..0.93)
    bagian_bodi.append(tambah_kotak("BodiAtas", (0.0, 0.0, 0.85), (0.34, 0.34, 0.16), mat_bodi, bevel=0.012))
    bagian_bodi.append(tambah_kotak("PanelDepanAtas", (0.0, -0.171, 0.85), (0.30, 0.012, 0.12), mat_aksen, bevel=0.005))

    # 3 lampu indikator kecil di panel atas (merah panas, hijau dingin)
    bagian_bodi.append(tambah_silinder("LedPanas", (-0.045, -0.178, 0.865), 0.008, 0.008, 0.006, (math.pi / 2, 0, 0), mat_led_merah, segmen=10))
    bagian_bodi.append(tambah_silinder("LedDingin", (0.045, -0.178, 0.865), 0.008, 0.008, 0.006, (math.pi / 2, 0, 0), mat_led_hijau, segmen=10))

    # 4. Dua kran air (panas kiri = merah, dingin kanan = biru)
    for nama_kran, kx, mat_k in (("Panas", -0.055, mat_kran_panas), ("Dingin", 0.055, mat_kran_dingin)):
        # Pangkal kran
        bagian_bodi.append(tambah_kotak(f"PangkalKran_{nama_kran}", (kx, -0.105, 0.742), (0.036, 0.048, 0.032), mat_bodi, bevel=0.004))
        # Cerat kran ke bawah
        bagian_bodi.append(tambah_silinder(f"CeratKran_{nama_kran}", (kx, -0.124, 0.715), 0.008, 0.010, 0.038, (0, 0, 0), mat_bodi, segmen=10))
        # Tuas tekan berwarna (merah/biru)
        bagian_bodi.append(tambah_kotak(f"TuasKran_{nama_kran}", (kx, -0.132, 0.752), (0.028, 0.022, 0.046), mat_k, bevel=0.004))

    # 5. Dudukan/corong leher galon di puncak dispenser (Z=0.93..0.97)
    bagian_bodi.append(
        buat_profil_putar(
            "CorongGalon",
            [
                (0.145, 0.930),
                (0.148, 0.955),
                (0.135, 0.968),
                (0.115, 0.968),
                (0.085, 0.942),
            ],
            mat_bodi,
            segmen=22,
            tutup_bawah=True,
            tutup_atas=False,
        )
    )
    # Tutup biru leher galon yang masuk ke corong
    bagian_bodi.append(tambah_silinder("TutupLeherGalon", (0.0, 0.0, 0.952), 0.032, 0.034, 0.036, (0, 0, 0), mat_tutup_galon, segmen=14))

    # 6. Isi air di dalam galon (sekitar 70% penuh, Z=0.975..1.255)
    bagian_bodi.append(
        buat_profil_putar(
            "IsiAirGalon",
            [
                (0.030, 0.972),
                (0.080, 1.005),
                (0.118, 1.045),
                (0.121, 1.120),
                (0.121, 1.250),
                (0.115, 1.255),
            ],
            mat_air,
            segmen=20,
            tutup_bawah=True,
            tutup_atas=True,
        )
    )

    # Pita label biru melingkar di badan galon (Z=1.14..1.21)
    bagian_bodi.append(
        buat_profil_putar(
            "LabelGalon",
            [
                (0.1355, 1.140),
                (0.1365, 1.175),
                (0.1355, 1.210),
            ],
            mat_label,
            segmen=22,
            tutup_bawah=False,
            tutup_atas=False,
        )
    )

    # Gabungkan semua bagian buram ke satu mesh 'BadanDispenser'
    gabung_objek(bagian_bodi, "BadanDispenser")

    # 7. Mesh terpisah: Botol Galon 19L bening kebiruan (terbalik di atas dispenser, Z=0.955..1.425)
    profil_galon = [
        (0.032, 0.955),
        (0.034, 0.985),
        (0.068, 1.005),
        (0.116, 1.038),
        (0.134, 1.068),
        (0.134, 1.105),
        # Cincin lekukan 1
        (0.126, 1.116),
        (0.134, 1.128),
        # Area tengah (tempat label)
        (0.134, 1.222),
        # Cincin lekukan 2
        (0.126, 1.234),
        (0.134, 1.246),
        # Badan atas galon (bagian dasar galon yang menghadap ke atas)
        (0.134, 1.320),
        # Cincin lekukan 3
        (0.127, 1.332),
        (0.134, 1.344),
        (0.133, 1.395),
        (0.122, 1.416),
        (0.095, 1.425),
    ]
    buat_profil_putar("GalonKaca", profil_galon, mat_galon_kaca, segmen=24, tutup_bawah=False, tutup_atas=True)

    # Ekspor GLB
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
