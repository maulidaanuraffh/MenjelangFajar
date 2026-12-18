# C-01 Brankas - Sebelum Ayam Berkokok (Tubes Komgraf 3D)
# Pembuat: Maulida Nur Afifah (251511017)
#
# Kotak berongga dengan pintu berengsel. Diletakkan di balik panel geser
# lemari arsip B-01 di ruang kerja (level 3).
#
# Cara pakai:
#   Blender > tab Scripting > Open brankas.py > Run Script.
#   Adegan dikosongkan, model dibuat, lalu diekspor ke assets/models/brankas.glb.
# Satuan meter. Titik asal di tengah alas, sumbu +Y Blender = depan
# (glTF mengubahnya menjadi -Z di Godot, arah depan bawaan Godot).
#
# Struktur objek:
#   Brankas_Badan          dinding, rak dalam, engsel tetap
#   Brankas_Pintu_Engsel   empty di sumbu engsel; putar sumbu Z (Godot: Y)
#     Brankas_Pintu        daun pintu, tombol putar kode, gagang

import bpy
import math
import os
import sys
from mathutils import Matrix, Vector

# ---------------- ukuran (meter) ----------------
LEBAR = 0.46        # sumbu X
DALAM = 0.40        # sumbu Y
TINGGI = 0.50       # sumbu Z
TEBAL = 0.03        # tebal dinding
TEBAL_PINTU = 0.035
SUDUT_PINTU = 0.0   # derajat; 0 = tertutup saat diekspor


def kosongkan_adegan():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for kumpulan in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for blok in list(kumpulan):
            if blok.users == 0:
                kumpulan.remove(blok)


def bahan(nama, warna, logam=0.0, kasar=0.5):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Metallic"].default_value = logam
    bsdf.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*warna, 1.0)
    return m


def balok(nama, ukuran, posisi, mat, asal=(0, 0, 0)):
    """Balok berukuran `ukuran` dengan pusat di `posisi`.
    `asal` menggeser titik asal relatif terhadap pusat balok."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    ob = bpy.context.active_object
    ob.name = nama
    ob.data.transform(Matrix.Diagonal((*ukuran, 1.0)))
    ob.data.transform(Matrix.Translation(-Vector(asal)))
    ob.location = Vector(posisi) + Vector(asal)
    ob.data.materials.append(mat)
    return ob


def silinder(nama, r, panjang, posisi, mat, rotasi=(0, 0, 0), sisi=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sisi, radius=r, depth=panjang,
                                        location=posisi, rotation=rotasi)
    ob = bpy.context.active_object
    ob.name = nama
    ob.data.materials.append(mat)
    return ob


def gabung(objek, nama, terapkan_posisi=False):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objek:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objek[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = nama
    bpy.ops.object.transform_apply(location=terapkan_posisi, rotation=True, scale=True)
    return ob


def buat_brankas():
    besi = bahan("Besi_Hijau_Tua", (0.10, 0.16, 0.13), logam=0.7, kasar=0.45)
    dalam = bahan("Besi_Dalam", (0.05, 0.06, 0.06), logam=0.4, kasar=0.7)
    kuningan = bahan("Kuningan", (0.80, 0.58, 0.20), logam=1.0, kasar=0.3)

    W, D, H, t = LEBAR, DALAM, TINGGI, TEBAL
    depan = D / 2

    # badan berongga: alas, atap, dua sisi, belakang
    bagian = [
        balok("alas", (W, D, t), (0, 0, t / 2), besi),
        balok("atap", (W, D, t), (0, 0, H - t / 2), besi),
        balok("kiri", (t, D, H - 2 * t), (-W / 2 + t / 2, 0, H / 2), besi),
        balok("kanan", (t, D, H - 2 * t), (W / 2 - t / 2, 0, H / 2), besi),
        balok("belakang", (W - 2 * t, t, H - 2 * t), (0, -depan + t / 2, H / 2), dalam),
        # rak tengah tempat Buku Utang
        balok("rak", (W - 2 * t, D - 2 * t, 0.012), (0, 0.0, H * 0.45), dalam),
    ]
    # kaki pendek di empat sudut
    for sx in (-1, 1):
        for sy in (-1, 1):
            bagian.append(balok("kaki", (0.04, 0.04, 0.02),
                                (sx * (W / 2 - 0.04), sy * (depan - 0.04), -0.01), besi))
    # dua engsel di sisi kiri depan
    for z in (H * 0.22, H * 0.78):
        bagian.append(silinder("engsel", 0.012, 0.07, (-W / 2, depan, z), kuningan))
    badan = gabung(bagian, "Brankas_Badan", terapkan_posisi=True)

    # empty engsel: sumbu putar pintu di tepi kiri depan
    bpy.ops.object.empty_add(type='SINGLE_ARROW', location=(-W / 2, depan, H / 2))
    poros = bpy.context.active_object
    poros.name = "Brankas_Pintu_Engsel"
    poros.empty_display_size = 0.1

    # daun pintu, titik asal di tepi engsel
    pintu_bagian = [
        balok("daun", (W, TEBAL_PINTU, H), (0, depan + TEBAL_PINTU / 2, H / 2),
              besi, asal=(-W / 2, 0, 0)),
    ]
    # bingkai timbul di muka pintu
    tb = 0.02
    yb = depan + TEBAL_PINTU + 0.004
    for ukuran, pos in [((W - 0.06, 0.008, tb), (0, yb, H - 0.04)),
                        ((W - 0.06, 0.008, tb), (0, yb, 0.04)),
                        ((tb, 0.008, H - 0.06), (-W / 2 + 0.04, yb, H / 2)),
                        ((tb, 0.008, H - 0.06), (W / 2 - 0.04, yb, H / 2))]:
        pintu_bagian.append(balok("bingkai", ukuran, pos, besi))
    # tombol putar kode
    yk = depan + TEBAL_PINTU
    pintu_bagian.append(silinder("kode_alas", 0.055, 0.012, (0.05, yk + 0.006, H * 0.62),
                                 kuningan, rotasi=(math.pi / 2, 0, 0), sisi=32))
    pintu_bagian.append(silinder("kode_tombol", 0.035, 0.03, (0.05, yk + 0.02, H * 0.62),
                                 besi, rotasi=(math.pi / 2, 0, 0), sisi=32))
    for i in range(12):  # garis angka di sekeliling tombol
        a = i * math.tau / 12
        pintu_bagian.append(balok("garis", (0.004, 0.004, 0.012),
                                  (0.05 + math.sin(a) * 0.046, yk + 0.014,
                                   H * 0.62 + math.cos(a) * 0.046), besi))
    # gagang putar
    pintu_bagian.append(silinder("gagang_poros", 0.012, 0.04, (0.05, yk + 0.02, H * 0.33),
                                 kuningan, rotasi=(math.pi / 2, 0, 0)))
    pintu_bagian.append(balok("gagang", (0.11, 0.015, 0.018), (0.05, yk + 0.045, H * 0.33),
                              kuningan))
    pintu = gabung(pintu_bagian, "Brankas_Pintu")

    # titik asal pintu dipindah ke sumbu engsel, lalu dijadikan anak empty
    geser = Vector(poros.location) - pintu.matrix_world.to_translation()
    pintu.data.transform(Matrix.Translation(-geser))
    pintu.location = (0, 0, 0)
    pintu.parent = poros
    pintu.location = (0, 0, 0)
    poros.rotation_euler = (0, 0, math.radians(SUDUT_PINTU))

    # angkat setinggi kaki supaya titik asal tepat di lantai
    badan.data.transform(Matrix.Translation((0, 0, 0.02)))
    poros.location.z += 0.02
    return badan, poros, pintu


def folder_skrip():
    """Folder tempat skrip ini disimpan. Saat dijalankan dari Text Editor,
    __file__ hanya berisi nama teks (misalnya "buku.py.001"), jadi jalurnya
    diambil dari teks yang sedang dibuka."""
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
    bpy.ops.export_scene.gltf(filepath=jalur, export_format='GLB')
    print("Diekspor:", jalur)
    return jalur


def ringkasan():
    print("Ukuran brankas (m): %.2f x %.2f x %.2f" % (LEBAR, DALAM, TINGGI))
    for ob in bpy.data.objects:
        print("  %-22s dimensi %s" % (ob.name, tuple(round(v, 3) for v in ob.dimensions)))


if __name__ == "__main__":
    kosongkan_adegan()
    buat_brankas()
    ringkasan()
    ekspor("brankas.glb")
