"""
B-03 Radio Baterai (Menjelang Fajar - Propleyer 2A)
Pembuat: Callista Rahma Putri (251511004)
Target  : Blender 3.6+

Cara pakai:
1. Blender > Scripting > Open radio.py > Run Script.
2. Terminal:
   blender --background --python tools/blender/radio.py

Output:
   assets/models/radio.glb

Orientasi:
   X = kiri / kanan
   Y = depan / belakang
   Z = atas / bawah
   Bagian depan radio menghadap -Y.

Ukuran casing (perkiraan):
   Lebar       : 0.34 m
   Kedalaman   : 0.11 m
   Tinggi      : 0.20 m
"""

import math
import os

import bpy
from mathutils import Vector


NAMA_BERKAS = "radio.glb"
LEBAR = 0.34
DALAM = 0.11
TINGGI = 0.20
DEPAN = -DALAM / 2
DASAR = 0.008
ATAS = DASAR + TINGGI


# 1. Pembersihan dan ekspor
def bersihkan_adegan():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)


def folder_skrip():
    try:
        f = os.path.abspath(__file__)
        if os.path.isfile(f):
            return os.path.dirname(f)
    except NameError:
        pass
    sd = getattr(bpy.context, "space_data", None)
    teks = getattr(sd, "text", None)
    if teks and teks.filepath:
        return os.path.dirname(os.path.abspath(bpy.path.abspath(teks.filepath)))
    for t in bpy.data.texts:
        if t.filepath and os.path.basename(t.filepath).lower() == "radio.py":
            return os.path.dirname(os.path.abspath(bpy.path.abspath(t.filepath)))
    if bpy.data.filepath:
        return os.path.dirname(bpy.data.filepath)
    return os.getcwd()


def ekspor(nama_berkas):
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    jalur = os.path.join(keluar, nama_berkas)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in {"MESH", "EMPTY"}:
            obj.select_set(True)
    hasil = bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',
        filepath=jalur, export_format="GLB", export_apply=True,
        export_yup=True, export_materials="EXPORT", use_selection=True
    )
    if "FINISHED" not in hasil or not os.path.isfile(jalur) or os.path.getsize(jalur) == 0:
        raise RuntimeError("Ekspor gagal: " + jalur)
    print("Diekspor:", jalur)
    return jalur


# 2. Material PBR sederhana untuk glTF
def material(nama, warna, kasar, logam=0.0):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1)
    bsdf.inputs["Roughness"].default_value = kasar
    bsdf.inputs["Metallic"].default_value = logam
    return mat


def buat_material():
    return {
        "casing": material("MAT_Casing_Cokelat_Gelap", (0.060, 0.035, 0.025), 0.72),
        "bingkai": material("MAT_Bingkai_Tua", (0.105, 0.070, 0.044), 0.58, 0.32),
        "hitam": material("MAT_Hitam_Mat", (0.018, 0.017, 0.016), 0.79),
        "kisi": material("MAT_Kisi_Logam", (0.040, 0.038, 0.034), 0.54, 0.65),
        "tombol": material("MAT_Tombol_Bakelit", (0.027, 0.025, 0.022), 0.49),
        "perak": material("MAT_Perak_Kusam", (0.40, 0.42, 0.41), 0.38, 0.82),
        "tanda": material("MAT_Tanda_Gading", (0.52, 0.43, 0.29), 0.67),
        "layar": material("MAT_Skala_Asap", (0.039, 0.034, 0.026), 0.35, 0.15),
    }


# 3. Pembantu geometri
def beri_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def tambah_bevel(obj, lebar, segmen=3):
    bevel = obj.modifiers.new("Bevel_Tepi", "BEVEL")
    bevel.width = lebar
    bevel.segments = segmen
    normal = obj.modifiers.new("Normal_Tepi", "WEIGHTED_NORMAL")
    normal.keep_sharp = True


def buat_balok(nama, posisi, ukuran, mat, bevel=0.0, segmen=3):
    bpy.ops.mesh.primitive_cube_add(location=posisi)
    obj = bpy.context.object
    obj.name = nama
    obj.dimensions = ukuran
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    beri_material(obj, mat)
    if bevel:
        tambah_bevel(obj, bevel, segmen)
    return obj


def buat_silinder(nama, posisi, radius, panjang, mat, arah=(0, 0, 1), sisi=32, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sisi, radius=radius, depth=panjang, location=posisi)
    obj = bpy.context.object
    obj.name = nama
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(Vector(arah).normalized()).to_euler()
    beri_material(obj, mat)
    if bevel:
        tambah_bevel(obj, bevel, 2)
    return obj


def jadikan_anak(obj, induk):
    bpy.context.view_layer.update()
    dunia = obj.matrix_world.copy()
    obj.parent = induk
    obj.matrix_world = dunia


def buat_teks(nama, isi, posisi, ukuran, mat):
    # Teks dikonversi menjadi mesh agar ikut terbawa dalam GLB.
    data = bpy.data.curves.new(nama, "FONT")
    data.body = isi
    data.size = ukuran
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.extrude = 0.00008
    obj = bpy.data.objects.new(nama, data)
    bpy.context.collection.objects.link(obj)
    obj.location = posisi
    obj.rotation_euler = (math.pi / 2, 0, 0)
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    return bpy.context.object


# 4. Casing dan detail sambungan
def buat_casing(mat):
    buat_balok("Radio_Body", (0, 0, DASAR + TINGGI / 2),
               (LEBAR, DALAM, TINGGI), mat["casing"], 0.013, 5)
    # Sambungan casing belakang dan pelat muka.
    buat_balok("Radio_Back_Seam", (0, 0.043, 0.108),
               (0.337, 0.007, 0.196), mat["hitam"], 0.012, 4)
    buat_balok("Radio_Front_Plate", (0, DEPAN - 0.001, 0.108),
               (0.326, 0.009, 0.185), mat["bingkai"], 0.011, 4)
    buat_balok("Radio_Front_Inset", (0, -0.060, 0.108),
               (0.313, 0.004, 0.172), mat["casing"], 0.009, 4)
    # Bantalan kecil menopang casing di permukaan.
    for x in (-0.125, 0.125):
        for y in (-0.032, 0.032):
            buat_balok("Radio_Foot", (x, y, DASAR / 2),
                       (0.030, 0.022, DASAR), mat["hitam"], 0.003)
    # Sekrup pada empat sudut muka.
    for i, (x, z) in enumerate(((-0.148, 0.032), (0.148, 0.032),
                                 (-0.148, 0.184), (0.148, 0.184)), 1):
        buat_silinder("Radio_Screw_%02d" % i, (x, -0.064, z), 0.0033,
                      0.0025, mat["kisi"], (0, -1, 0), 16, 0.0006)
        buat_balok("Radio_Screw_Slot_%02d" % i, (x, -0.0654, z),
                   (0.0041, 0.0005, 0.0008), mat["hitam"], 0.0002)


# 5. Kisi pengeras suara
def buat_kisi(mat):
    cx, cz = -0.061, 0.095
    buat_balok("Radio_Speaker_Frame", (cx, -0.065, cz),
               (0.184, 0.009, 0.126), mat["bingkai"], 0.008, 4)
    buat_balok("Radio_Speaker_Recess", (cx, -0.070, cz),
               (0.173, 0.005, 0.115), mat["hitam"], 0.006, 4)
    # Penopang vertikal berada di belakang kisi horizontal.
    for i in range(5):
        x = cx - 0.066 + i * 0.033
        buat_balok("Radio_Grille_Support_%02d" % (i + 1), (x, -0.073, cz),
                   (0.0025, 0.003, 0.101), mat["kisi"], 0.0008, 2)
    # Bilah berulang dengan jarak tetap dan celah fisik di antaranya.
    for i in range(10):
        z = cz - 0.047 + i * (0.094 / 9)
        buat_balok("Radio_Grille_Slat_%02d" % (i + 1), (cx, -0.076, z),
                   (0.159, 0.0055, 0.0042), mat["kisi"], 0.0015, 3)


def buat_skala(mat):
    buat_balok("Radio_Dial_Frame", (-0.061, -0.065, 0.173),
               (0.184, 0.008, 0.024), mat["bingkai"], 0.004)
    buat_balok("Radio_Dial_Window", (-0.061, -0.0695, 0.173),
               (0.174, 0.003, 0.018), mat["layar"], 0.003)
    for i in range(25):
        x = -0.139 + i * 0.0065
        tinggi = 0.008 if i % 4 == 0 else 0.004
        buat_balok("Radio_Dial_Tick_%02d" % (i + 1), (x, -0.0715, 0.170 + tinggi / 2),
                   (0.0008, 0.001, tinggi), mat["tanda"], 0)
    buat_balok("Radio_Dial_Indicator", (-0.048, -0.0725, 0.174),
               (0.0015, 0.001, 0.012), mat["tanda"], 0.0003)


# 6. Tepat dua tombol kontrol
def buat_tombol(mat):
    hasil = []
    for nama, z, radius, panjang in (("Volume", 0.067, 0.024, 0.018),
                                     ("Tuning", 0.148, 0.027, 0.021)):
        x = 0.112
        buat_silinder("Radio_" + nama + "_Bezel", (x, -0.065, z),
                      radius + 0.004, 0.006, mat["bingkai"], (0, -1, 0), 40, 0.0015)
        tombol = buat_silinder("Radio_Knob_" + nama, (x, -0.069 - panjang / 2, z),
                               radius, panjang, mat["tombol"], (0, -1, 0), 40, 0.0025)
        muka = -0.069 - panjang
        tanda = buat_balok("Radio_" + nama + "_Marker", (x, muka - 0.0005, z + radius * 0.53),
                           (0.0025, 0.0018, radius * 0.48), mat["tanda"], 0.0005)
        jadikan_anak(tanda, tombol)
        if nama == "Tuning":
            # Cincin kecil pada muka tuning membedakannya dari volume.
            cincin = buat_silinder("Radio_Tuning_Center", (x, muka - 0.0003, z),
                                    radius * 0.43, 0.0016, mat["perak"], (0, -1, 0), 32, 0.0006)
            jadikan_anak(cincin, tombol)
        hasil.append(tombol)
    buat_teks("Radio_Label_Volume", "VOL", (0.112, -0.064, 0.034), 0.008, mat["tanda"])
    buat_teks("Radio_Label_Tuning", "TUNE", (0.112, -0.064, 0.184), 0.008, mat["tanda"])
    return hasil


# 7. Satu antena teleskopik bertingkat
def buat_antena(mat):
    buat_silinder("Radio_Antenna_Socket", (0.132, 0.020, ATAS + 0.003),
                  0.012, 0.012, mat["hitam"], sisi=24, bevel=0.002)
    awal = Vector((0.132, 0.020, ATAS + 0.008))
    arah = Vector((0.18, 0.04, 1)).normalized()
    # Profil cincin membentuk satu mesh batang bertingkat.
    profil = [(0, 0.0065), (0.016, 0.0065), (0.018, 0.0048),
              (0.112, 0.0048), (0.114, 0.0035), (0.222, 0.0035),
              (0.224, 0.0023), (0.315, 0.0023), (0.318, 0.0035),
              (0.324, 0.0035), (0.326, 0.0018)]
    rot = Vector((0, 0, 1)).rotation_difference(arah)
    verts, faces = [], []
    n = 16
    for z, r in profil:
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append((r * math.cos(a), r * math.sin(a), z))
    faces.append(tuple(reversed(range(n))))
    for j in range(len(profil) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range((len(profil) - 1) * n, len(profil) * n)))
    mesh = bpy.data.meshes.new("Radio_Antenna_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Radio_Antenna", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = awal
    obj.rotation_euler = rot.to_euler()
    beri_material(obj, mat["perak"])
    for p in mesh.polygons:
        p.use_smooth = len(p.vertices) == 4
    return obj


# 8. Detail kecil pemakaian
def buat_detail_radio(mat):
    # Goresan pendek pada bingkai, jauh dari kisi dan kontrol.
    for i, (x, z, panjang) in enumerate(((-0.110, 0.198, 0.011),
                                         (-0.091, 0.198, 0.006),
                                         (0.025, 0.019, 0.009)), 1):
        obj = buat_balok("Radio_Wear_%02d" % i, (x, -0.0608, z),
                         (panjang, 0.001, 0.0007), mat["bingkai"], 0.0002)
        obj.rotation_euler.y = math.radians(-8)


def gabungkan_detail(prefiks, nama):
    """Gabungkan detail statis sejenis untuk mengurangi jumlah objek di Godot."""
    objek = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(prefiks)]
    if not objek:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objek:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objek[0]
    bpy.ops.object.join()
    bpy.context.object.name = nama


def validasi_radio(tombol, antena):
    bpy.context.view_layer.update()
    if len(tombol) != 2 or len({o.name for o in tombol}) != 2:
        raise ValueError("Radio harus memiliki tepat dua tombol kontrol.")
    if antena.type != "MESH" or antena.location.z < ATAS:
        raise ValueError("Antena tidak sesuai.")
    mesh_obj = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if any(not o.data.materials for o in mesh_obj):
        raise ValueError("Ada mesh tanpa material.")
    print("Validasi selesai. Mesh:", len(mesh_obj), "| Tombol:", len(tombol))


def main():
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    mat = buat_material()
    root = bpy.data.objects.new("Radio_Baterai", None)
    bpy.context.collection.objects.link(root)
    root["nama"] = "Radio Baterai"
    root["game"] = "Menjelang Fajar"
    buat_casing(mat)
    buat_kisi(mat)
    buat_skala(mat)
    tombol = buat_tombol(mat)
    antena = buat_antena(mat)
    buat_detail_radio(mat)
    gabungkan_detail("Radio_Grille_Slat_", "Radio_Grille_Slats")
    gabungkan_detail("Radio_Grille_Support_", "Radio_Grille_Supports")
    gabungkan_detail("Radio_Dial_Tick_", "Radio_Dial_Ticks")
    for obj in list(bpy.context.scene.objects):
        if obj != root and obj.parent is None:
            jadikan_anak(obj, root)
    validasi_radio(tombol, antena)
    ekspor(NAMA_BERKAS)


if __name__ == "__main__":
    main()
