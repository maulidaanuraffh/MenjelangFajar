"""
B-01 · Lemari (Menjelang Fajar - Propleyer 2A)
Pembuat: Callista Rahma Putri (251511004)
Target  : Blender 3.6+

Cara pakai:
1. Blender > Scripting > Open lemari.py > Run Script.
2. Terminal:
   blender --background --python tools/blender/lemari.py

Output:
   assets/models/lemari.glb

Orientasi:
   X = kiri / kanan
   Y = depan / belakang
   Z = atas / bawah
   Bagian depan lemari menghadap -Y.

Ukuran perkiraan:
   Lebar  : 1.40 m
   Kedalaman : 0.66 m
   Tinggi : 2.10 m
"""

import math
import os

import bpy
import bmesh
from mathutils import Vector, Matrix


# ============================================================
# 1. KONFIGURASI
# ============================================================

NAMA_ASET = "Lemari"
NAMA_BERKAS = "lemari.glb"

LEBAR = 1.40
DALAM = 0.60
TEBAL = 0.045

# Posisi permukaan depan badan.
DEPAN = -DALAM / 2
BELAKANG = DALAM / 2

DASAR_BADAN = 0.18
PUNCAK_BADAN = 1.96

# Pintu dan panel dibuat terpisah.
TEBAL_PINTU = 0.035
CELAH_PINTU = 0.006

# Jarak antara badan dan atap.
CELAH_ATAP = 0.045

# Jarak geser yang disarankan untuk panel bawah.
JARAK_PANEL = 0.38


# ============================================================
# 2. FUNGSI DASAR DARI PROGRAM AWAL
# ============================================================

def bersihkan_adegan():
    """Menghapus objek lama agar hasil tidak bertumpuk."""

    if bpy.context.active_object:
        if bpy.context.active_object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)

    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def folder_skrip():
    """Mencari lokasi file Python, termasuk dari Blender Text Editor."""

    try:
        f = os.path.abspath(__file__)

        if os.path.isfile(f):
            return os.path.dirname(f)

    except NameError:
        pass

    sd = getattr(bpy.context, "space_data", None)
    teks = getattr(sd, "text", None)

    if teks is not None and teks.filepath:
        return os.path.dirname(
            os.path.abspath(bpy.path.abspath(teks.filepath))
        )

    for t in bpy.data.texts:
        if t.filepath:
            return os.path.dirname(
                os.path.abspath(bpy.path.abspath(t.filepath))
            )

    # Jika skrip belum disimpan, gunakan folder file .blend.
    if bpy.data.filepath:
        return os.path.dirname(bpy.data.filepath)

    return os.getcwd()


def ekspor(nama_berkas):
    """Mengekspor seluruh model ke GLB."""

    keluar = os.path.normpath(
        os.path.join(
            folder_skrip(),
            "..",
            "..",
            "assets",
            "models"
        )
    )

    os.makedirs(keluar, exist_ok=True)

    jalur = os.path.join(keluar, nama_berkas)

    bpy.ops.object.select_all(action="DESELECT")

    for obj in bpy.context.scene.objects:
        if obj.type in {"MESH", "EMPTY"}:
            obj.select_set(True)

    bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',
        filepath=jalur,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        use_selection=True
    )

    if not os.path.isfile(jalur):
        raise RuntimeError("Ekspor GLB gagal: " + jalur)

    print("Diekspor:", jalur)

    return jalur


# ============================================================
# 3. MATERIAL
# ============================================================

def material_principled(
    nama,
    warna,
    roughness=0.5,
    metallic=0.0
):
    """Membuat material PBR yang didukung ekspor glTF."""

    mat = bpy.data.materials.new(nama)
    mat.diffuse_color = (*warna, 1.0)
    mat.use_nodes = True

    bsdf = mat.node_tree.nodes.get("Principled BSDF")

    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    return mat


def buat_material():
    """
    Warna kayu dibuat berlapis secara visual.

    Material glTF menggunakan nilai PBR sederhana.
    Serat kayu ditambahkan sebagai detail geometri tipis
    agar tetap terlihat setelah ekspor.
    """

    return {
        "kayu": material_principled(
            "MAT_Kayu_Cokelat_Tua",
            (0.075, 0.032, 0.017),
            roughness=0.67
        ),

        "panel": material_principled(
            "MAT_Kayu_Panel",
            (0.105, 0.046, 0.023),
            roughness=0.62
        ),

        "lis": material_principled(
            "MAT_Kayu_Lis",
            (0.125, 0.058, 0.029),
            roughness=0.57
        ),

        "serat": material_principled(
            "MAT_Kayu_Serat",
            (0.060, 0.024, 0.012),
            roughness=0.72
        ),

        "besi": material_principled(
            "MAT_Besi_Tua",
            (0.055, 0.047, 0.038),
            roughness=0.42,
            metallic=0.78
        ),

        "kuningan": material_principled(
            "MAT_Kuningan_Tua",
            (0.28, 0.17, 0.064),
            roughness=0.38,
            metallic=0.78
        ),

        "dalam": material_principled(
            "MAT_Kayu_Interior",
            (0.048, 0.021, 0.012),
            roughness=0.76
        )
    }


# ============================================================
# 4. FUNGSI GEOMETRI
# ============================================================

def beri_material(obj, material):
    if material:
        obj.data.materials.clear()
        obj.data.materials.append(material)


def terapkan_skala(obj):
    """Menerapkan skala tanpa mengubah posisi origin."""

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )


def tambah_bevel(obj, lebar=0.008, segmen=2):
    """Membulatkan tepi agar menangkap cahaya."""

    mod = obj.modifiers.new("Bevel_Tepi", "BEVEL")
    mod.width = lebar
    mod.segments = segmen

    mod.limit_method = "ANGLE"

    normal = obj.modifiers.new(
        "Weighted_Normal",
        "WEIGHTED_NORMAL"
    )

    normal.keep_sharp = True
    normal.weight = 40


def buat_balok(
    nama,
    posisi,
    ukuran,
    material,
    bevel=0.008
):
    """Membuat bagian lemari dari primitive cube."""

    bpy.ops.mesh.primitive_cube_add(location=posisi)

    obj = bpy.context.object
    obj.name = nama

    obj.dimensions = ukuran

    terapkan_skala(obj)
    beri_material(obj, material)

    if bevel > 0:
        tambah_bevel(obj, bevel)

    return obj


def buat_silinder(
    nama,
    posisi,
    radius,
    tinggi,
    material,
    rotasi=(0, 0, 0),
    sisi=16
):
    """Membuat silinder untuk engsel dan gagang."""

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=sisi,
        radius=radius,
        depth=tinggi,
        location=posisi,
        rotation=rotasi
    )

    obj = bpy.context.object
    obj.name = nama

    terapkan_skala(obj)
    beri_material(obj, material)

    tambah_bevel(
        obj,
        min(radius * 0.18, 0.004),
        2
    )

    return obj


def jadikan_anak(obj, induk):
    """Memasang parent sambil mempertahankan posisi dunia."""

    matriks_dunia = obj.matrix_world.copy()

    obj.parent = induk

    obj.matrix_world = matriks_dunia


def atur_origin_dan_pivot(obj, posisi_pivot):
    """
    Memindahkan origin tanpa memindahkan bentuk mesh.

    Pintu menggunakan posisi engsel sebagai origin.
    """

    bpy.context.view_layer.update()

    matriks_lama = obj.matrix_world.copy()
    matriks_baru = matriks_lama.copy()

    matriks_baru.translation = Vector(posisi_pivot)

    perubahan = matriks_baru.inverted() @ matriks_lama

    obj.data.transform(perubahan)

    obj.matrix_world = matriks_baru
    obj.data.update()

    bpy.context.view_layer.update()


def perbaiki_normal(obj):
    """Menghitung ulang normal mesh ke arah luar."""

    if obj.type != "MESH":
        return

    bm = bmesh.new()
    bm.from_mesh(obj.data)

    if bm.faces:
        bmesh.ops.recalc_face_normals(
            bm,
            faces=list(bm.faces)
        )

    bm.to_mesh(obj.data)
    bm.free()

    obj.data.update()


# ============================================================
# 5. BADAN UTAMA LEMARI
# ============================================================

def buat_body_lemari(mat):
    """
    Badan berbentuk kabinet terbuka di bagian depan.

    Setiap papan berasal dari cube agar struktur interior
    tetap memiliki ruang dan pintu dapat bergerak.
    """

    tinggi = PUNCAK_BADAN - DASAR_BADAN
    tengah_z = (PUNCAK_BADAN + DASAR_BADAN) / 2

    # Dinding kiri dan kanan.
    kiri = buat_balok(
        "Lemari_Body_Left",
        (-LEBAR / 2 + TEBAL / 2, 0, tengah_z),
        (TEBAL, DALAM, tinggi),
        mat["kayu"]
    )

    kanan = buat_balok(
        "Lemari_Body_Right",
        (LEBAR / 2 - TEBAL / 2, 0, tengah_z),
        (TEBAL, DALAM, tinggi),
        mat["kayu"]
    )

    # Dinding belakang.
    belakang = buat_balok(
        "Lemari_Body_Back",
        (0, BELAKANG - 0.018, tengah_z),
        (LEBAR - 2 * TEBAL, 0.036, tinggi),
        mat["dalam"]
    )

    # Lantai ruang utama.
    lantai = buat_balok(
        "Lemari_Body",
        (0, 0, 0.51),
        (LEBAR - 2 * TEBAL, DALAM - 0.025, 0.05),
        mat["kayu"]
    )

    # Papan paling atas badan.
    atas = buat_balok(
        "Lemari_Body_Upper",
        (0, 0, PUNCAK_BADAN - 0.025),
        (LEBAR, DALAM, 0.05),
        mat["kayu"]
    )

    # Rak interior.
    buat_balok(
        "Lemari_Shelf",
        (0, 0.015, 1.20),
        (LEBAR - 2 * TEBAL, DALAM - 0.07, 0.035),
        mat["dalam"]
    )

    # Alas bawah tempat panel geser berada.
    buat_balok(
        "Lemari_Base_Board",
        (0, 0, DASAR_BADAN + 0.025),
        (LEBAR - 2 * TEBAL, DALAM, 0.05),
        mat["kayu"]
    )

    # Penyekat ruang panel bawah.
    buat_balok(
        "Lemari_Lower_Back",
        (0, BELAKANG - 0.04, 0.36),
        (LEBAR - 2 * TEBAL, 0.035, 0.26),
        mat["dalam"]
    )

    return [kiri, kanan, belakang, lantai, atas]


# ============================================================
# 6. KAKI DAN ATAP
# ============================================================

def buat_kaki_lemari(mat):
    """Empat kaki kayu pendek menopang lemari."""

    for sisi_x, x in (
        ("Left", -0.57),
        ("Right", 0.57)
    ):
        for sisi_y, y in (
            ("Front", -0.22),
            ("Back", 0.22)
        ):
            buat_balok(
                f"Lemari_Foot_{sisi_x}_{sisi_y}",
                (x, y, 0.095),
                (0.14, 0.14, 0.19),
                mat["kayu"],
                bevel=0.016
            )

    buat_balok(
        "Lemari_Base_Trim",
        (0, 0, 0.18),
        (1.44, 0.63, 0.045),
        mat["lis"],
        bevel=0.009
    )


def buat_atap(mat):
    """
    Atap terpisah dengan celah yang terlihat jelas.

    Penyangga kecil menjaga atap tampak tersambung
    dengan badan lemari.
    """

    z_bawah = PUNCAK_BADAN + CELAH_ATAP

    for label, x in (
        ("Left", -0.63),
        ("Right", 0.63)
    ):
        buat_balok(
            f"Lemari_Top_Support_{label}",
            (
                x,
                0.01,
                PUNCAK_BADAN + CELAH_ATAP / 2
            ),
            (0.065, 0.20, CELAH_ATAP + 0.006),
            mat["kayu"],
            bevel=0.003
        )

    buat_balok(
        "Lemari_Top",
        (0, 0, z_bawah + 0.035),
        (1.5, 0.70, 0.07),
        mat["kayu"],
        bevel=0.014
    )

    buat_balok(
        "Lemari_Top_Trim",
        (0, 0, z_bawah + 0.077),
        (1.53, 0.7, 0.025),
        mat["lis"],
        bevel=0.008
    )


# ============================================================
# 7. PINTU DAN DETAIL PINTU
# ============================================================

def buat_serat_pintu(pintu, mat, cx, cz, lebar, tinggi, depan_y):
    """
    Serat kayu sederhana berupa garis tipis.

    Semua detail menjadi anak pintu sehingga ikut berputar.
    """

    posisi_rel = (-0.32, -0.12, 0.20, 0.36)

    for i, rel in enumerate(posisi_rel):
        panjang = tinggi * (0.32 + 0.07 * (i % 3))

        serat = buat_balok(
            f"{pintu.name}_Serat_{i + 1}",
            (
                cx + rel * lebar,
                depan_y,
                cz + (i % 2 - 0.5) * tinggi * 0.18
            ),
            (0.0025, 0.0015, panjang),
            mat["serat"],
            bevel=0
        )

        jadikan_anak(serat, pintu)


def buat_detail_pintu(pintu, mat, cx, cz, lebar, tinggi, sisi):
    """Menambahkan panel timbul, lis, dan gagang."""

    muka_y = DEPAN - TEBAL_PINTU

    # Panel tengah yang sedikit menonjol.
    panel = buat_balok(
        f"Lemari_Door_Panel_{sisi}",
        (cx, muka_y - 0.008, cz),
        (lebar - 0.15, 0.016, tinggi - 0.18),
        mat["panel"],
        bevel=0.014
    )

    jadikan_anak(panel, pintu)

    # Lis vertikal.
    for label, x in (
        ("L", cx - lebar / 2 + 0.043),
        ("R", cx + lebar / 2 - 0.043)
    ):
        lis = buat_balok(
            f"Lemari_Door_Trim_{sisi}_{label}",
            (x, muka_y - 0.008, cz),
            (0.035, 0.018, tinggi - 0.045),
            mat["lis"],
            bevel=0.005
        )

        jadikan_anak(lis, pintu)

    # Lis horizontal.
    for label, z in (
        ("Bottom", cz - tinggi / 2 + 0.045),
        ("Top", cz + tinggi / 2 - 0.045)
    ):
        lis = buat_balok(
            f"Lemari_Door_Trim_{sisi}_{label}",
            (cx, muka_y - 0.008, z),
            (lebar - 0.10, 0.018, 0.04),
            mat["lis"],
            bevel=0.005
        )

        jadikan_anak(lis, pintu)

    # Gagang ditempatkan dekat tengah lemari.
    arah = 1 if sisi == "Left" else -1

    x_gagang = cx + arah * (lebar / 2 - 0.085)
    z_gagang = cz

    plat = buat_balok(
        f"Lemari_Handle_Plate_{sisi}",
        (x_gagang, muka_y - 0.022, z_gagang),
        (0.042, 0.014, 0.23),
        mat["besi"],
        bevel=0.009
    )

    jadikan_anak(plat, pintu)

    # Dudukan gagang.
    for label, z in (
        ("Upper", z_gagang + 0.075),
        ("Lower", z_gagang - 0.075)
    ):
        dudukan = buat_silinder(
            f"Lemari_Handle_Mount_{sisi}_{label}",
            (x_gagang, muka_y - 0.047, z),
            0.013,
            0.055,
            mat["kuningan"],
            rotasi=(math.pi / 2, 0, 0)
        )

        jadikan_anak(dudukan, pintu)

    gagang = buat_silinder(
        f"Lemari_Handle_{sisi}",
        (x_gagang, muka_y - 0.075, z_gagang),
        0.012,
        0.16,
        mat["kuningan"]
    )

    jadikan_anak(gagang, pintu)

    buat_serat_pintu(
        pintu,
        mat,
        cx,
        cz,
        lebar - 0.17,
        tinggi - 0.20,
        muka_y - 0.017
    )


def buat_pintu_lemari(mat):
    """
    Membuat dua pintu dengan origin tepat pada engsel.

    Pintu kiri dibuka dengan rotasi Z negatif.
    Pintu kanan dibuka dengan rotasi Z positif.
    """

    bawah = 0.55
    atas = PUNCAK_BADAN - 0.055

    tinggi = atas - bawah
    cz = (atas + bawah) / 2

    lebar = (LEBAR - 0.04 - CELAH_PINTU) / 2

    posisi = (
        (
            "Left",
            -(lebar / 2 + CELAH_PINTU / 2),
            -LEBAR / 2 + 0.018
        ),
        (
            "Right",
            lebar / 2 + CELAH_PINTU / 2,
            LEBAR / 2 - 0.018
        )
    )

    pintu_list = []

    for sisi, cx, pivot_x in posisi:

        pintu = buat_balok(
            f"Lemari_Door_{sisi}",
            (
                cx,
                DEPAN - TEBAL_PINTU / 2,
                cz
            ),
            (lebar, TEBAL_PINTU, tinggi),
            mat["kayu"],
            bevel=0.008
        )

        # Sumbu engsel berada di sisi luar pintu.
        pivot = (
            pivot_x,
            DEPAN - TEBAL_PINTU / 2,
            cz
        )

        atur_origin_dan_pivot(pintu, pivot)

        buat_detail_pintu(
            pintu,
            mat,
            cx,
            cz,
            lebar,
            tinggi,
            sisi
        )

        pintu["fungsi"] = "Pintu berengsel"
        pintu["sumbu_rotasi"] = "Z"
        pintu["sudut_buka_derajat"] = (
            -100.0 if sisi == "Left" else 100.0
        )

        pintu_list.append(pintu)

    return pintu_list


# ============================================================
# 8. ENGSEL
# ============================================================

def buat_engsel(mat):
    """
    Engsel fisik berada di sisi kiri dan kanan badan.

    Posisi silinder mengikuti sumbu pivot pintu.
    """

    posisi = (
        ("Left", -LEBAR / 2 + 0.018),
        ("Right", LEBAR / 2 - 0.018)
    )

    for sisi, x in posisi:

        for nomor, z in enumerate((0.77, 1.67), start=1):

            buat_silinder(
                f"Lemari_Hinge_{sisi}_{nomor}",
                (
                    x,
                    DEPAN - TEBAL_PINTU / 2,
                    z
                ),
                0.018,
                0.115,
                mat["besi"]
            )

            # Cincin kuningan pada engsel.
            buat_silinder(
                f"Lemari_Hinge_Ring_{sisi}_{nomor}",
                (
                    x,
                    DEPAN - TEBAL_PINTU / 2,
                    z
                ),
                0.0195,
                0.013,
                mat["kuningan"]
            )


# ============================================================
# 9. PANEL BAWAH YANG DAPAT DIGESER
# ============================================================

def buat_panel_bawah(mat):
    """
    Panel bawah terpisah.

    Origin berada di tengah panel.
    Translasi sepanjang -Y membuka panel.
    Translasi sepanjang +Y menutup panel.
    """

    lebar_panel = LEBAR - 2 * TEBAL - 0.022
    tinggi_panel = 0.27

    z = 0.355
    y = DEPAN - 0.022

    panel = buat_balok(
        "Lemari_Bottom_Panel",
        (0, y, z),
        (lebar_panel, 0.04, tinggi_panel),
        mat["panel"],
        bevel=0.009
    )

    # Lis ikut bergerak bersama panel.
    for label, z_lis in (
        ("Top", z + tinggi_panel / 2 - 0.026),
        ("Bottom", z - tinggi_panel / 2 + 0.026)
    ):
        lis = buat_balok(
            f"Lemari_Bottom_Trim_{label}",
            (0, y - 0.024, z_lis),
            (lebar_panel - 0.04, 0.012, 0.025),
            mat["lis"],
            bevel=0.004
        )

        jadikan_anak(lis, panel)

    pegangan = buat_balok(
        "Lemari_Bottom_Handle",
        (0, y - 0.062, z),
        (0.19, 0.045, 0.024),
        mat["kuningan"],
        bevel=0.009
    )

    jadikan_anak(pegangan, panel)

    panel["fungsi"] = "Panel geser"
    panel["arah_buka"] = "-Y"
    panel["jarak_buka_meter"] = JARAK_PANEL

    return panel


# ============================================================
# 10. DETAIL BADAN
# ============================================================

def buat_detail_lemari(mat):
    """Lis sederhana untuk memperkuat gaya klasik gothic."""

    for sisi, x in (
        ("Left", -LEBAR / 2 + 0.025),
        ("Right", LEBAR / 2 - 0.025)
    ):
        buat_balok(
            f"Lemari_Front_Column_{sisi}",
            (
                x,
                DEPAN - 0.008,
                (DASAR_BADAN + PUNCAK_BADAN) / 2
            ),
            (
                0.028,
                0.024,
                PUNCAK_BADAN - DASAR_BADAN - 0.035
            ),
            mat["lis"],
            bevel=0.004
        )

    # Lis pemisah antara pintu dan panel bawah.
    buat_balok(
        "Lemari_Middle_Trim",
        (0, DEPAN - 0.012, 0.525),
        (LEBAR - 0.03, 0.035, 0.045),
        mat["lis"],
        bevel=0.006
    )


# ============================================================
# 11. HIERARKI DAN VALIDASI
# ============================================================

def buat_root():
    """Root untuk memindahkan seluruh aset di game engine."""

    root = bpy.data.objects.new("Lemari_A05", None)
    bpy.context.collection.objects.link(root)

    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15

    root["asset_id"] = "A-05"
    root["nama"] = "Lemari"
    root["game"] = "Menjelang Fajar"
    root["pembuat"] = "Callista Rahma Putri (251511004)"

    return root


def susun_hierarki(root):
    """Memasang objek utama ke root tanpa merusak parent pintu."""

    for obj in list(bpy.context.scene.objects):

        if obj == root:
            continue

        if obj.parent is None:
            jadikan_anak(obj, root)


def validasi_lemari(pintu_list, panel):
    """Memeriksa pivot, objek interaktif, dan normal."""

    assert len(pintu_list) == 2
    assert panel.type == "MESH"

    for pintu in pintu_list:

        assert pintu.type == "MESH"
        assert pintu.name.startswith("Lemari_Door_")

        posisi = pintu.matrix_world.translation

        # Pivot harus berada dekat sisi luar lemari.
        assert abs(
            abs(posisi.x) - (LEBAR / 2 - 0.018)
        ) < 0.001, "Pivot pintu tidak sesuai."

        print(
            "Pivot:",
            pintu.name,
            tuple(round(v, 4) for v in posisi)
        )

    for obj in bpy.context.scene.objects:

        if obj.type == "MESH":
            perbaiki_normal(obj)

    assert CELAH_ATAP > 0

    print("Validasi selesai.")
    print("Panel:", panel.name)
    print("Celah atap:", CELAH_ATAP, "meter")


# ============================================================
# 12. PROGRAM UTAMA
# ============================================================

def main():

    print("Membuat aset A-05 - Lemari")

    bersihkan_adegan()

    # Satuan Blender menggunakan meter.
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    mat = buat_material()

    root = buat_root()

    buat_body_lemari(mat)
    buat_kaki_lemari(mat)
    buat_atap(mat)

    pintu_list = buat_pintu_lemari(mat)

    buat_engsel(mat)

    panel = buat_panel_bawah(mat)

    buat_detail_lemari(mat)

    susun_hierarki(root)

    bpy.context.view_layer.update()

    validasi_lemari(pintu_list, panel)

    # Pilih root agar aset mudah ditemukan di Outliner.
    bpy.ops.object.select_all(action="DESELECT")

    root.select_set(True)
    bpy.context.view_layer.objects.active = root

    jalur = ekspor(NAMA_BERKAS)

    print("Aset berhasil dibuat.")
    print("Lokasi GLB:", jalur)


if __name__ == "__main__":
    main()