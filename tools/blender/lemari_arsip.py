"""
B-01 Lemari, varian arsip untuk ruang kerja (Menjelang Fajar - Propleyer 2A)
Lemari dasar : Callista Rahma Putri (lemari.py)
Varian arsip : Maulida Nur Afifah
Target       : Blender 3.6+

Bentuk, kayu, dan gagangnya diambil dari lemari.py. Bedanya, ruang bawah
ditinggikan sampai 0,8 m supaya brankas C-01 muat, dan panel bawahnya dibelah
dua. Panel kanan dapat digeser ke kiri (PanelGeser.cs).

Cara pakai:
   blender --background --python tools/blender/lemari_arsip.py

Output:
   assets/models/lemari_arsip.glb        badan, pintu, dan panel tetap
   assets/models/lemari_arsip_panel.glb  panel geser, titik asal di tengah panel

Bagian depan menghadap +Y (di Godot menjadi -Z), titik asal badan di lantai.
"""

import importlib.util
import os

import bpy
from mathutils import Matrix, Vector

# Pemetaan tinggi (m) dari lemari biasa ke lemari arsip, diisi garis lurus di antaranya.
TINGGI = [(0.18, 0.0), (0.22, 0.08), (0.49, 0.80), (0.50, 0.805), (0.547, 0.855), (1.96, 1.96)]

# Kaki dan alas dibuang supaya brankas berdiri di lantai dan pintunya bisa berayun.
DIBUANG = ("Lemari_Foot_", "Lemari_Base_", "Lemari_Lower_Back", "Lemari_Bottom_")

LEBAR_PANEL = 0.66
PUSAT_PANEL = (0.322, 0.3225, 0.44)  # sama dengan posisi PanelGeser di LemariArsip.tscn


def muat_lemari():
    jalur = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lemari.py")
    spek = importlib.util.spec_from_file_location("lemari", jalur)
    modul = importlib.util.module_from_spec(spek)
    spek.loader.exec_module(modul)
    return modul


def petakan(z):
    if z <= TINGGI[0][0]:
        return TINGGI[0][1]
    for (a, b), (c, d) in zip(TINGGI, TINGGI[1:]):
        if z <= c:
            return b + (z - a) / (c - a) * (d - b)
    return z


def terapkan_modifier(obj):
    """Mengubah objek menjadi mesh jadi di koordinat dunia."""
    graf = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graf))
    mesh.transform(obj.matrix_world)
    baru = bpy.data.objects.new(obj.name + "_Arsip", mesh)
    return baru


def balok(nama, ukuran, pusat, material, tumpul=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.name = nama
    obj.data.transform(Matrix.Diagonal((*ukuran, 1)))
    obj.data.transform(Matrix.Translation(pusat))
    obj.data.materials.append(material)
    sudut = obj.modifiers.new("Tumpul", "BEVEL")
    sudut.width = tumpul
    sudut.segments = 2
    bpy.ops.object.modifier_apply(modifier=sudut.name)
    return obj


def panel(nama, pusat, mat, bergagang):
    """Satu daun panel dengan lis atas, bawah, dan samping seperti pintu lemari.py."""
    x, y, z = pusat
    kayu, lis = mat["panel"], mat["lis"]
    bagian = [balok(nama, (LEBAR_PANEL, 0.026, 0.72), pusat, kayu)]
    for tanda in (-1, 1):
        bagian.append(balok(nama + "_LisDatar", (LEBAR_PANEL - 0.04, 0.012, 0.035),
                            (x, y + 0.016, z + tanda * 0.325), lis, 0.003))
        bagian.append(balok(nama + "_LisTegak", (0.035, 0.012, 0.615),
                            (x + tanda * 0.2925, y + 0.016, z), lis, 0.003))
    if bergagang:
        bagian.append(balok(nama + "_Gagang", (0.022, 0.026, 0.19),
                            (x - 0.2, y + 0.04, z), mat["kuningan"], 0.006))
        for tanda in (-1, 1):
            bagian.append(balok(nama + "_Dudukan", (0.018, 0.03, 0.018),
                                (x - 0.2, y + 0.024, z + tanda * 0.07), mat["kuningan"], 0.003))
    return bagian


def gabung(nama, objek):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objek:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objek[0]
    bpy.ops.object.join()
    hasil = bpy.context.active_object
    hasil.name = hasil.data.name = nama
    return hasil


def main():
    lemari = muat_lemari()
    lemari.bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bahan = lemari.buat_material()
    lemari.buat_body_lemari(bahan)
    lemari.buat_atap(bahan)
    lemari.buat_pintu_lemari(bahan)
    lemari.buat_engsel(bahan)
    lemari.buat_detail_lemari(bahan)
    bpy.context.view_layer.update()

    asli = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    badan = []
    for obj in asli:
        if not obj.name.startswith(DIBUANG):
            baru = terapkan_modifier(obj)
            for titik in baru.data.vertices:
                x, y, z = titik.co
                titik.co = Vector((-x, -y, petakan(z)))  # depan diputar ke +Y
            badan.append(baru)
    for obj in list(bpy.data.objects):
        if obj not in badan:
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in badan:
        bpy.context.scene.collection.objects.link(obj)

    m = bpy.data.materials
    mat = {"panel": m["MAT_Kayu_Panel"], "lis": m["MAT_Kayu_Lis"],
           "dalam": m["MAT_Kayu_Interior"], "kuningan": m["MAT_Kuningan_Tua"]}
    badan.append(balok("Sekat", (0.03, 0.55, 0.80), (0, -0.01, 0.40), mat["dalam"]))
    badan += panel("PanelTetap", (-PUSAT_PANEL[0], 0.277, PUSAT_PANEL[2]), mat, False)
    geser = panel("PanelGeser", PUSAT_PANEL, mat, True)

    utuh = gabung("LemariArsip", badan)
    daun = gabung("LemariArsip_Panel", geser)
    daun.data.transform(Matrix.Translation(-Vector(PUSAT_PANEL)))

    # ekspor() milik lemari.py mengekspor seluruh isi adegan, jadi satu per satu.
    koleksi = bpy.context.scene.collection
    for obj, berkas in ((utuh, "lemari_arsip.glb"), (daun, "lemari_arsip_panel.glb")):
        for lain in (utuh, daun):
            for k in list(lain.users_collection):
                k.objects.unlink(lain)
        koleksi.objects.link(obj)
        obj.location = (0, 0, 0)
        lemari.ekspor(berkas)


if __name__ == "__main__":
    main()
