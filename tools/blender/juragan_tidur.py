"""
B-02 Ranjang, varian terisi: Juragan Broto tidur (Menjelang Fajar - Propleyer 2A)
Ranjang : Callista Rahma Putri (ranjang.py)
Juragan : Maulida Nur Afifah
Target  : Blender 3.6+

Rangka, kasur, dan bantal tetap memakai ranjang.glb. Skrip ini hanya membuat
Juragan dan selimut lurik yang mengikuti bentuk badannya. Di RanjangJuragan.tscn
selimut polos milik ranjang.glb disembunyikan dan diganti selimut ini.

Cara pakai:
   blender --background --python tools/blender/juragan_tidur.py

Output:
   assets/models/juragan_tidur.glb
      Kepala   kepala, leher, dan dada
      Selimut  selimut dan lengan, titik asal di atas kasur supaya bisa dibuat
               naik turun seperti bernapas

Kepala ranjang di +Y (di Godot menjadi -Z). Juragan berbaring di sisi +X, dekat
nakas tempat kunci ruang kerja disimpan.
"""

import importlib.util
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

NAMA_BERKAS = "juragan_tidur.glb"
TENGAH = 0.37                                   # sumbu badan, di depan bantal kanan
TEPI_SELIMUT = 0.44
POSISI_KEPALA = Vector((0.385, 0.735, 1.035))
MIRING_KEPALA = (math.radians(14), math.radians(20))   # ke arah kaki, ke arah nakas

# Potongan badan dari kaki ke dada: (y, tinggi di atas kasur, setengah lebar)
PROFIL = [(-0.90, 0.00, 0.17), (-0.78, 0.12, 0.18), (-0.62, 0.12, 0.17), (-0.35, 0.15, 0.20),
          (-0.10, 0.23, 0.25), (0.08, 0.36, 0.29), (0.22, 0.37, 0.30), (0.36, 0.28, 0.28),
          (0.50, 0.23, 0.27)]


def muat_ranjang():
    jalur = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ranjang.py")
    spek = importlib.util.spec_from_file_location("ranjang", jalur)
    modul = importlib.util.module_from_spec(spek)
    spek.loader.exec_module(modul)
    return modul


r = muat_ranjang()


# 1. Bahan
def bahan_bergambar(nama, warna, kasar, piksel):
    """Material dengan tekstur kecil dari larik numpy (tinggi, lebar, 3) bernilai sRGB."""
    mat = r.material(nama, warna, kasar)
    t, l, _ = piksel.shape
    img = bpy.data.images.new(nama + "_Texture", width=l, height=t, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.dstack([piksel, np.ones((t, l))]).astype(np.float32).ravel())
    img.update()
    img.pack()
    simpul = mat.node_tree.nodes.new("ShaderNodeTexImage")
    simpul.image = img
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    mat.node_tree.links.new(simpul.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def gambar_lurik():
    """Garis memanjang merah tua, krem, dan hitam. Lengkungnya memperjelas bentuk badan."""
    n = 256
    garis = np.empty((n, 3))
    garis[:] = (0.42, 0.10, 0.09)
    for awal, lebar, warna in ((0, 14, (0.10, 0.07, 0.07)), (20, 5, (0.80, 0.66, 0.42)),
                               (64, 5, (0.62, 0.42, 0.20)), (96, 22, (0.24, 0.06, 0.07)),
                               (128, 5, (0.80, 0.66, 0.42)), (170, 8, (0.10, 0.07, 0.07)),
                               (208, 5, (0.62, 0.42, 0.20))):
        garis[awal:awal + lebar] = warna
    anyaman = 1 + 0.05 * np.sin(np.arange(n) * math.pi / 2)[:, None, None]
    return np.clip(np.repeat(garis[None], n, axis=0) * anyaman, 0, 1)


def buat_bahan():
    return {
        "kulit": r.material("Juragan_Kulit", (0.76, 0.53, 0.38), 0.75),
        "kulit_tua": r.material("Juragan_Kulit_Tua", (0.68, 0.44, 0.31), 0.75),
        "bibir": r.material("Juragan_Bibir", (0.56, 0.27, 0.22), 0.6),
        "hitam": r.material("Juragan_Hitam", (0.09, 0.08, 0.08), 0.7),
        "rambut": r.material("Juragan_Rambut", (0.13, 0.12, 0.12), 0.8),
        "singlet": r.material("Juragan_Singlet", (0.86, 0.83, 0.76), 0.9),
        "emas": r.material("Juragan_Emas", (0.85, 0.65, 0.25), 0.3, 1.0),
        "akik": r.material("Juragan_Akik", (0.62, 0.05, 0.07), 0.2),
        "lurik": bahan_bergambar("Juragan_Lurik", (0.42, 0.10, 0.09), 0.93, gambar_lurik()),
    }


# 2. Bentuk dasar
def bola(nama, pusat, jari, mat, ruas=20, cincin=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=ruas, ring_count=cincin, radius=1)
    obj = bpy.context.object
    obj.name = nama
    obj.data.transform(Matrix.Translation(pusat) @ Matrix.Diagonal((*jari, 1)))
    r.beri_material(obj, mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def haluskan(titik, langkah=5):
    """Lengkung Catmull-Rom melalui semua titik. Tiap titik boleh membawa jari-jari."""
    p = [np.array(t, float) for t in titik]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    hasil = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(langkah):
            t = i / langkah
            hasil.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                + (3 * b - a - 3 * c + d) * t ** 3))
    return hasil + [p[-2]]


def tabung(nama, titik, mat, ruas=10):
    """Tabung membulat sepanjang titik (x, y, z, jari-jari)."""
    jalur = haluskan(titik)
    pusat = [Vector(t[:3]) for t in jalur]
    jari = [max(t[3], 0.0005) for t in jalur]
    arah = [(b - a).normalized() for a, b in zip([pusat[0]] + pusat, pusat[1:] + [pusat[-1]])]
    # Ujung dibulatkan dengan cincin tambahan yang mengecil.
    awal = [(pusat[0] - arah[0] * jari[0] * s, jari[0] * c, arah[0]) for s, c in ((0.95, 0.3), (0.6, 0.8))]
    akhir = [(pusat[-1] + arah[-1] * jari[-1] * s, jari[-1] * c, arah[-1]) for s, c in ((0.6, 0.8), (0.95, 0.3))]
    cincin = awal + list(zip(pusat, jari, arah)) + akhir
    verts, faces = [], []
    samping = arah[0].orthogonal().normalized()
    for p, j, a in cincin:
        samping = (samping - a * samping.dot(a)).normalized()
        atas = a.cross(samping)
        verts += [p + (samping * math.cos(2 * math.pi * k / ruas) + atas * math.sin(2 * math.pi * k / ruas)) * j
                  for k in range(ruas)]
    for i in range(len(cincin) - 1):
        for k in range(ruas):
            a, b = i * ruas + k, i * ruas + (k + 1) % ruas
            faces.append((a, b, b + ruas, a + ruas))
    faces.append(tuple(reversed(range(ruas))))
    faces.append(tuple(range(len(verts) - ruas, len(verts))))
    return r.mesh_baru(nama, verts, faces, mat)


def gabung(objek, nama, titik_asal=Vector((0, 0, 0))):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objek:
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for mod in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.objects.active = objek[0]
    bpy.ops.object.join()
    hasil = bpy.context.object
    hasil.data.transform(hasil.matrix_world)
    hasil.matrix_world = Matrix.Translation(titik_asal)
    hasil.data.transform(Matrix.Translation(-titik_asal))
    hasil.name = hasil.data.name = nama
    return hasil


# 3. Selimut dan lengan
def tinggi_tubuh(x, y):
    """Tinggi selimut di atas kasur karena ada badan di bawahnya."""
    y = min(max(y, PROFIL[0][0]), PROFIL[-1][0])
    for (ya, ta, la), (yb, tb, lb) in zip(PROFIL, PROFIL[1:]):
        if y <= yb:
            s = (y - ya) / (yb - ya)
            s = s * s * (3 - 2 * s)
            tinggi, lebar = ta + s * (tb - ta), la + s * (lb - la)
            break
    hasil = tinggi * math.exp(-abs((x - TENGAH) / lebar) ** 2.6)
    for sisi in (-1, 1):                                        # dua telapak kaki
        hasil += 0.085 * math.exp(-((x - TENGAH - sisi * 0.10) / 0.075) ** 2 - ((y + 0.75) / 0.10) ** 2)
    return hasil


def selimut_lurik(mat):
    nx, ny = 61, 55
    verts, faces, rata = [], [], []
    for j in range(ny):
        v = j / (ny - 1)
        for i in range(nx):
            u = 2 * i / (nx - 1) - 1
            x0 = u * (0.985 + 0.02 * math.sin(7 * v + 1.5 * u))
            y0 = -1.16 + v * (1.16 + TEPI_SELIMUT) + 0.020 * math.sin(4 * u + 2) * v ** 6
            x, turun_x = r.belokkan_tepi(x0, 0.805, 0.06)
            y, turun_y = r.belokkan_tepi(y0, 1.005, 0.06) if y0 < -0.94 else (y0, 0.0)
            tubuh = tinggi_tubuh(x, y)
            lipat = (0.008 * (1 + math.sin(12 * x + 4 * y)) + 0.006 * (1 + math.sin(19 * y - 6 * x))
                     + 0.012 * math.exp(-((v - 0.97) / 0.03) ** 2))
            z = r.ATAS_KASUR + 0.010 + lipat + tubuh - math.hypot(turun_x, turun_y)
            verts.append((x, y, max(r.TINGGI_KOLONG + 0.030, z)))
            rata.append((x0, y0))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    obj = r.mesh_baru("Selimut_Lurik", verts, faces, mat["lurik"])
    uv = obj.data.uv_layers.active.data
    for loop in obj.data.loops:                                 # garis tidak melar di sisi yang menjuntai
        x0, y0 = rata[loop.vertex_index]
        uv[loop.index].uv = (x0 * 2.2, y0 * 2.2)
    tebal = obj.modifiers.new("Tebal_Kain", "SOLIDIFY")
    tebal.thickness = 0.010
    tebal.offset = -1
    return obj


def di_atas_selimut(x, y, jari, tekan=0.7):
    return (x, y, r.ATAS_KASUR + 0.024 + tinggi_tubuh(x, y) + jari * tekan, jari)


def lengan(mat):
    """Lengan kanan terkulai di atas perut, lengkap dengan cincin akik."""
    b = [tabung("Lengan", [(TENGAH + 0.225, 0.50, r.ATAS_KASUR + 0.115, 0.058),
                           di_atas_selimut(TENGAH + 0.275, 0.38, 0.056),
                           di_atas_selimut(TENGAH + 0.295, 0.25, 0.052),
                           di_atas_selimut(TENGAH + 0.235, 0.16, 0.046),
                           di_atas_selimut(TENGAH + 0.150, 0.13, 0.036),
                           di_atas_selimut(TENGAH + 0.090, 0.13, 0.030)], mat["kulit"], 14)]
    _, _, z, _ = di_atas_selimut(TENGAH + 0.055, 0.13, 0.022)
    b.append(bola("Telapak", (TENGAH + 0.055, 0.13, z), (0.052, 0.046, 0.024), mat["kulit"]))
    for i, (geser, panjang) in enumerate(((-0.033, 0.055), (-0.011, 0.072), (0.011, 0.075), (0.033, 0.062))):
        y = 0.13 + geser
        jari = [di_atas_selimut(TENGAH + 0.055 - s, y + geser * s * 2, 0.0115)
                for s in (0.02, 0.045, 0.045 + panjang * 0.5, 0.045 + panjang)]
        b.append(tabung("Jari_%d" % i, jari, mat["kulit"], 8))
        if i == 2:
            x, yy, zz, _ = di_atas_selimut(TENGAH - 0.010, y + geser * 0.13, 0.0115)
            b.append(bola("Cincin", (x, yy, zz), (0.006, 0.0145, 0.0145), mat["emas"], 14, 8))
            b.append(bola("Akik", (x, yy, zz + 0.014), (0.009, 0.008, 0.006), mat["akik"], 12, 8))
    b.append(tabung("Jempol", [di_atas_selimut(TENGAH + 0.085, 0.165, 0.014),
                               di_atas_selimut(TENGAH + 0.055, 0.190, 0.013),
                               di_atas_selimut(TENGAH + 0.025, 0.196, 0.011)], mat["kulit"], 8))
    return b


# 4. Dada dan kepala
def letak_kepala():
    """Wajah menghadap +Z dan ubun-ubun ke +Y, lalu dimiringkan di atas bantal."""
    putar = Matrix.Rotation(MIRING_KEPALA[1], 4, "Y") @ Matrix.Rotation(MIRING_KEPALA[0], 4, "X")
    return Matrix.Translation(POSISI_KEPALA) @ putar


def kulit_menyatu(mat):
    """Kepala, leher, dan bahu dilebur jadi satu kulit supaya tidak ada sambungan."""
    kulit, letak, z = mat["kulit"], letak_kepala(), r.ATAS_KASUR
    wajah = [bola("Tengkorak", (0, 0, 0), (0.104, 0.132, 0.108), kulit, 28, 18),
             bola("Rahang", (0, -0.060, 0.010), (0.100, 0.084, 0.086), kulit, 24, 14),
             bola("Dagu_Lipat", (0, -0.118, 0.012), (0.082, 0.052, 0.066), kulit, 24, 14),
             bola("Dagu", (0, -0.108, 0.056), (0.044, 0.034, 0.032), kulit),
             bola("Hidung", (0, 0.003, 0.118), (0.026, 0.024, 0.025), kulit),
             tabung("Batang_Hidung", [(0, 0.050, 0.098, 0.011), (0, 0.022, 0.110, 0.014),
                                      (0, 0.004, 0.118, 0.018)], kulit)]
    for s in (-1, 1):
        wajah.append(bola("Pipi", (s * 0.050, -0.034, 0.064), (0.046, 0.046, 0.038), kulit))
        wajah.append(bola("Cuping", (s * 0.022, -0.002, 0.108), (0.014, 0.015, 0.014), kulit, 14, 8))
        wajah.append(bola("Telinga", (s * 0.106, 0.000, -0.008), (0.015, 0.036, 0.025), kulit, 16, 10))
    for obj in wajah:
        obj.matrix_world = letak @ obj.matrix_world

    pangkal, tengkuk = letak @ Vector((0, -0.040, -0.020)), letak @ Vector((0, -0.105, -0.022))
    badan = [tabung("Leher", [(*pangkal, 0.084), (*tengkuk, 0.084), (TENGAH, 0.565, z + 0.098, 0.088),
                              (TENGAH, 0.470, z + 0.085, 0.095)], kulit, 20),
             bola("Dada", (TENGAH, 0.380, z + 0.085), (0.235, 0.215, 0.120), kulit, 28, 16)]
    for s in (-1, 1):
        badan.append(tabung("Pundak", [(TENGAH + s * 0.035, 0.585, z + 0.098, 0.066),
                                       (TENGAH + s * 0.115, 0.540, z + 0.092, 0.070),
                                       (TENGAH + s * 0.190, 0.490, z + 0.085, 0.076),
                                       (TENGAH + s * 0.235, 0.400, z + 0.075, 0.066),
                                       (TENGAH + s * 0.255, 0.270, z + 0.062, 0.054)], kulit, 16))
    hasil = gabung(wajah + badan, "Kulit")
    lebur = hasil.modifiers.new("Lebur", "REMESH")
    lebur.mode = "VOXEL"
    lebur.voxel_size = 0.0075
    lebur.use_smooth_shade = True
    halus = hasil.modifiers.new("Halus", "SMOOTH")
    halus.factor = 0.5
    halus.iterations = 5
    ringan = hasil.modifiers.new("Ringan", "DECIMATE")
    ringan.ratio = 0.35
    return gabung([hasil], "Kulit")


def singlet(mat, kulit):
    """Kain yang dijatuhkan ke dada. Tepi atasnya membentuk leher rendah dan dua tali."""
    permukaan = BVHTree.FromObject(kulit, bpy.context.evaluated_depsgraph_get())
    tepi = [(0.0, 0.462), (0.045, 0.472), (0.080, 0.520), (0.090, 0.606), (0.130, 0.602), (0.144, 0.520),
            (0.165, 0.470), (0.200, 0.445)]
    nx, ny = 73, 19
    verts, faces = [], []
    for j in range(ny):
        for i in range(nx):
            dx = 0.200 * (2 * i / (nx - 1) - 1)
            atas = np.interp(abs(dx), [a for a, _ in tepi], [b for _, b in tepi])
            x, y = TENGAH + dx, 0.36 + (atas - 0.36) * j / (ny - 1)
            kena = permukaan.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))[0]
            verts.append((x, y, kena.z + 0.002))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    obj = r.mesh_baru("Singlet", verts, faces, mat["singlet"])
    tebal = obj.modifiers.new("Tebal_Kain", "SOLIDIFY")
    tebal.thickness = 0.005
    tebal.offset = 1
    return obj


def rambut(mat):
    """Rambut pendek dengan garis dahi yang mulai mundur."""
    ruas, cincin = 48, 12
    jx, jy, jz = 0.109, 0.138, 0.114
    verts, faces = [], []
    for i in range(cincin):
        for k in range(ruas):
            a = 2 * math.pi * k / ruas
            depan, belakang = max(math.sin(a), 0), max(-math.sin(a), 0)
            pelipis = math.degrees(math.acos(max(-1, min(1, math.sin(a)))))
            garis = 0.030 + 0.050 * depan ** 1.3 - 0.085 * belakang + 0.014 * math.exp(-((pelipis - 38) / 15) ** 2)
            t = math.acos(garis / jy) * (1 - i / (cincin - 1)) + 0.03 * i / (cincin - 1)
            g = 1 + 0.010 * math.sin(k * math.pi / 2 + i * 0.9) * math.sin(t)
            verts.append((jx * g * math.sin(t) * math.cos(a), jy * math.cos(t), jz * g * math.sin(t) * math.sin(a)))
    for i in range(cincin - 1):
        for k in range(ruas):
            a, b = i * ruas + k, i * ruas + (k + 1) % ruas
            faces.append((a, a + ruas, b + ruas, b))
    faces.append(tuple(range((cincin - 1) * ruas, cincin * ruas)))
    kap = r.mesh_baru("Rambut", verts, faces, mat["rambut"])
    tebal = kap.modifiers.new("Tebal", "SOLIDIFY")
    tebal.thickness = 0.008
    tebal.offset = -1
    return kap


def kepala(mat):
    """Bagian wajah yang warnanya berbeda dari kulit. Kumis dan alisnya mengikuti potret di ruang kerja."""
    tua, hitam = mat["kulit_tua"], mat["hitam"]
    b = [bola("Mulut", (0, -0.066, 0.092), (0.026, 0.015, 0.012), hitam, 16, 10),
         tabung("Bibir", [(-0.027, -0.066, 0.094, 0.004), (-0.014, -0.081, 0.097, 0.007), (0.014, -0.081, 0.097, 0.007),
                          (0.027, -0.066, 0.094, 0.004)], mat["bibir"], 8)]
    for s in (-1, 1):
        b.append(bola("Lubang_Telinga", (s * 0.116, -0.003, -0.004), (0.005, 0.018, 0.012), tua, 12, 8))
        b.append(bola("Kelopak", (s * 0.040, 0.030, 0.090), (0.024, 0.017, 0.013), tua, 16, 10))
        b.append(tabung("Bulu_Mata", [(s * 0.019, 0.022, 0.099, 0.0018), (s * 0.040, 0.014, 0.100, 0.0028),
                                      (s * 0.061, 0.023, 0.088, 0.0018)], hitam, 6))
        b.append(tabung("Alis", [(s * 0.014, 0.047, 0.103, 0.005), (s * 0.040, 0.060, 0.094, 0.0075),
                                 (s * 0.068, 0.055, 0.077, 0.003)], hitam, 8))
        b.append(tabung("Kumis", [(s * 0.003, -0.034, 0.108, 0.010), (s * 0.034, -0.046, 0.108, 0.0135),
                                  (s * 0.070, -0.043, 0.100, 0.010), (s * 0.096, -0.022, 0.096, 0.006),
                                  (s * 0.098, 0.000, 0.102, 0.002)], hitam, 10))
    b.append(rambut(mat))
    letak = letak_kepala()
    for obj in b:
        obj.matrix_world = letak @ obj.matrix_world
    return b


def main():
    r.bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    mat = buat_bahan()
    akar = bpy.data.objects.new("JuraganTidur", None)
    bpy.context.collection.objects.link(akar)
    kulit = kulit_menyatu(mat)
    bagian = [gabung([kulit, singlet(mat, kulit)] + kepala(mat), "Kepala"),
              gabung([selimut_lurik(mat)] + lengan(mat), "Selimut", Vector((0, 0, r.ATAS_KASUR)))]
    for obj in bagian:
        obj.parent = akar
    r.ekspor(NAMA_BERKAS)


if __name__ == "__main__":
    main()
