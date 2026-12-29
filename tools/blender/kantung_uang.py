"""
B-05 Kantung Uang (Propleyer-Menjelang Fajar)
Pembuat: Callista Rahma Putri (251511004)
Target : Blender 3.6+

Cara pakai:
1. Blender > Scripting > Open kantung_uang.py > Run Script.
2. Terminal:
   blender --background --python tools/blender/kantung_uang.py

Output: assets/models/kantung_uang.glb
Satuan meter. Z ke atas, sisi simpul menghadap -Y.
"""

import math
import os

import bpy
import numpy as np
from mathutils import Vector

NAMA_BERKAS = "kantung_uang.glb"
TAU = 2 * math.pi
KOLEKSI = None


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
    lama = bpy.data.collections.get("Kantung_Uang")
    if lama:
        bpy.data.collections.remove(lama)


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
        if t.filepath and os.path.basename(t.filepath).lower() == "kantung_uang.py":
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


# 2. Material PBR dan tekstur tenun yang tertanam dalam GLB
def material(nama, warna, kasar, metal=0):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Metallic"].default_value = metal
    return mat


def tekstur_goni(mat):
    # Pola periodik halus, dengan variasi warna berfrekuensi rendah.
    n = 256
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    tenun = np.sin(TAU * 48 * x) * np.sin(TAU * 48 * y)
    variasi = (0.12 * tenun + 0.08 * np.cos(TAU * (3*x + y))
               + 0.045 * np.sin(TAU * (7*y - 2*x)))
    piksel = np.ones((n, n, 4), dtype=np.float32)
    for c, nilai in enumerate((0.43, 0.31, 0.20)):
        piksel[:, :, c] = np.clip(nilai * (1 + variasi), 0, 1)
    img = bpy.data.images.new("Goni_Tenun", width=n, height=n, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(piksel.ravel())
    img.update()
    img.pack()
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    node.location = (-320, 160)
    p = mat.node_tree.nodes.get("Principled BSDF")
    mat.node_tree.links.new(node.outputs["Color"], p.inputs["Base Color"])


def buat_material():
    goni = material("MAT_Goni_Tua", (0.15, 0.08, 0.035), 0.94)
    tekstur_goni(goni)
    return {
        "goni": goni,
        "tali": material("MAT_Rami_Tua", (0.13, 0.072, 0.028), 0.92),
        "serat": material("MAT_Rami_Terang", (0.19, 0.11, 0.046), 0.91),
        "emas": material("MAT_Emas_Tua", (0.40, 0.245, 0.070), 0.43, 0.82),
        "kuningan": material("MAT_Kuningan_Kusam", (0.29, 0.18, 0.055), 0.50, 0.78),
    }


# 3. Pembuat mesh putar
def mesh_baru(nama, verts, faces, mat, halus=True):
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    mesh.materials.append(mat)
    if halus:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def bentuk_kain(r, z, a):
    # Lipatan makin kuat di leher dan bibir mulut.
    leher = math.exp(-((z - 0.223) / 0.046)**2)
    dasar = math.exp(-((z - 0.032) / 0.035)**2)
    lipat = (0.025 + 0.105*leher + 0.038*dasar)
    rr = r * (1 + lipat*math.sin(7*a + 9*z)
              + 0.032*math.sin(11*a - 6*z) + 0.023*math.cos(3*a + 4*z))
    geser = 0.004 * math.sin(math.pi * z / 0.27)
    return (1.06*rr*math.cos(a) + geser, 0.94*rr*math.sin(a), z)


def buat_mesh_putar(nama, profil, segmen, material, bentuk=None):
    """Putar profil (radius, Z). Profil tertutup secara otomatis."""
    verts, rings, faces, uv_faces = [], [], [], []
    for r, z in profil:
        if r < 0:
            raise ValueError("Radius negatif")
        if r < 1e-8:
            rings.append([len(verts)])
            verts.append((0, 0, z))
        else:
            ring = []
            for i in range(segmen):
                a = TAU * i / segmen
                ring.append(len(verts))
                verts.append(bentuk(r, z, a) if bentuk else (r*math.cos(a), r*math.sin(a), z))
            rings.append(ring)
    z0 = min(z for r, z in profil)
    dz = max(z for r, z in profil) - z0 or 1
    for k, ring in enumerate(rings):
        k2 = (k + 1) % len(rings)
        berikut = rings[k2]
        if len(ring) == len(berikut) == 1:
            continue
        v1 = (profil[k][1] - z0) / dz
        v2 = (profil[k2][1] - z0) / dz
        for i in range(segmen):
            j = (i + 1) % segmen
            u1, u2 = i/segmen, (i+1)/segmen
            if len(ring) == 1:
                faces.append((ring[0], berikut[j], berikut[i]))
                uv_faces.append((((u1+u2)/2, v1), (u2, v2), (u1, v2)))
            elif len(berikut) == 1:
                faces.append((ring[i], ring[j], berikut[0]))
                uv_faces.append(((u1, v1), (u2, v1), ((u1+u2)/2, v2)))
            else:
                faces.append((ring[i], ring[j], berikut[j], berikut[i]))
                uv_faces.append(((u1, v1), (u2, v1), (u2, v2), (u1, v2)))
    obj = mesh_baru(nama, verts, faces, material)
    uv = obj.data.uv_layers.new(name="UVMap")
    for poly, koordinat in zip(obj.data.polygons, uv_faces):
        for indeks, nilai in zip(poly.loop_indices, koordinat):
            uv.data[indeks].uv = nilai
    return obj


# 4. Badan kantung dengan dinding dalam dan mulut terbuka
def buat_badan(mat):
    luar = [(0, 0.002), (0.058, 0.002), (0.080, 0.006),
            (0.101, 0.016), (0.116, 0.033), (0.128, 0.056),
            (0.134, 0.080), (0.133, 0.104), (0.126, 0.127),
            (0.113, 0.147), (0.096, 0.164), (0.075, 0.179),
            (0.055, 0.190), (0.044, 0.199), (0.040, 0.207),
            (0.042, 0.216), (0.050, 0.228), (0.061, 0.240),
            (0.066, 0.250), (0.065, 0.257)]
    # Ketebalan kain sekitar 3,5 mm. Jalur dalam kembali ke dasar.
    dalam = [(max(0, r-0.0035), max(z, 0.008)) for r, z in reversed(luar[2:])]
    profil = luar + dalam + [(0.050, 0.009), (0, 0.009)]
    obj = buat_mesh_putar("Kantung_Body", profil, 64, mat["goni"], bentuk_kain)
    mod = obj.modifiers.new("Haluskan_Kain", "SUBSURF")
    mod.levels = 1
    mod.render_levels = 1
    return obj


def interpolasi_radius(z):
    titik = [(0.13, 0.124), (0.147, 0.113), (0.164, 0.096),
             (0.179, 0.075), (0.190, 0.055), (0.199, 0.044),
             (0.207, 0.040), (0.216, 0.042), (0.228, 0.050),
             (0.240, 0.061), (0.250, 0.066), (0.257, 0.065)]
    if z <= titik[0][0]:
        return titik[0][1]
    for (z1, r1), (z2, r2) in zip(titik, titik[1:]):
        if z <= z2:
            return r1 + (r2-r1)*(z-z1)/(z2-z1)
    return titik[-1][1]


# 5. Tali mesh dengan tiga serat berpilin
def catmull_rom(titik, langkah=10):
    p = [Vector(v) for v in titik]
    q = [p[0]] + p + [p[-1]]
    hasil = []
    for i in range(1, len(q)-2):
        a, b, c, d = q[i-1:i+3]
        for j in range(langkah):
            t = j / langkah
            hasil.append(0.5*((2*b) + (-a+c)*t
                         + (2*a-5*b+4*c-d)*t*t
                         + (-a+3*b-3*c+d)*t*t*t))
    return hasil + [p[-1]]


def bingkai_jalur(jalur):
    hasil = []
    normal = None
    for i in range(len(jalur)):
        tangent = (jalur[min(i+1, len(jalur)-1)] - jalur[max(0, i-1)]).normalized()
        if normal is None:
            acuan = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((1, 0, 0))
            normal = tangent.cross(acuan).normalized()
        else:
            normal = (normal - tangent * normal.dot(tangent)).normalized()
        binormal = tangent.cross(normal).normalized()
        hasil.append((normal.copy(), binormal))
    return hasil


def tabung_jalur(nama, jalur, radius, mat, sisi=8):
    jalur = [Vector(p) for p in jalur]
    basis = bingkai_jalur(jalur)
    verts, faces = [], []
    for p, (n, b) in zip(jalur, basis):
        for j in range(sisi):
            a = TAU*j/sisi
            verts.append(tuple(p + radius*(n*math.cos(a) + b*math.sin(a))))
    for i in range(len(jalur)-1):
        for j in range(sisi):
            a, b = i*sisi+j, i*sisi+(j+1)%sisi
            faces.append((a, b, b+sisi, a+sisi))
    faces.append(tuple(reversed(range(sisi))))
    faces.append(tuple(range((len(jalur)-1)*sisi, len(jalur)*sisi)))
    return mesh_baru(nama, verts, faces, mat)


def buat_tali(nama, jalur, mat, pitch=0.018):
    jalur = [Vector(p) for p in jalur]
    basis = bingkai_jalur(jalur)
    jarak = [0.0]
    for a, b in zip(jalur, jalur[1:]):
        jarak.append(jarak[-1] + (b-a).length)
    bagian = []
    for strand in range(3):
        lintasan = []
        for p, (n, b), s in zip(jalur, basis, jarak):
            a = TAU * (s/pitch + strand/3)
            lintasan.append(p + 0.0024*(n*math.cos(a) + b*math.sin(a)))
        bagian.append(tabung_jalur(nama + "_Serat", lintasan, 0.0024,
                                   mat["serat"] if strand == 1 else mat["tali"]))
    # Satukan tiga serat agar setiap bagian tali tetap satu objek.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bagian:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bagian[0]
    bpy.ops.object.join()
    bagian[0].name = nama
    return bagian[0]


def buat_ikatan(mat):
    jalur = []
    # Dua putaran mengikuti radius leher yang berubah.
    for i in range(321):
        t = i/320
        a = -math.pi/2 + TAU*2*t
        z = 0.192 + 0.020*t
        r = interpolasi_radius(z)
        x, y, _ = bentuk_kain(r, z, a)
        jalur.append((x + 0.0045*math.cos(a), y + 0.0045*math.sin(a), z))
    buat_tali("Kantung_Rope", jalur, mat)
    simpul = [(0, -0.043, 0.203), (-0.014, -0.052, 0.211),
              (-0.018, -0.055, 0.203), (-0.009, -0.059, 0.195),
              (0.010, -0.055, 0.208), (0.018, -0.050, 0.204),
              (0.010, -0.054, 0.196), (-0.004, -0.061, 0.203),
              (0, -0.046, 0.209)]
    buat_tali("Kantung_Rope_Knot", catmull_rom(simpul, 14), mat)
    kiri = [(-0.007, -0.057, 0.199), (-0.023, -0.070, 0.186),
            (-0.042, -0.090, 0.168), (-0.052, -0.108, 0.146),
            (-0.063, -0.119, 0.126), (-0.077, -0.122, 0.112)]
    kanan = [(0.008, -0.056, 0.201), (0.022, -0.072, 0.184),
             (0.033, -0.091, 0.165), (0.045, -0.112, 0.145),
             (0.046, -0.123, 0.130)]
    buat_tali("Kantung_Rope_End_Left", catmull_rom(kiri, 18), mat)
    buat_tali("Kantung_Rope_End_Right", catmull_rom(kanan, 18), mat)


def buat_detail_mulut(mat):
    # Keliman kain bergulung di tepi mulut, mengikuti lipatan badan.
    jalur = [bentuk_kain(0.065, 0.256, TAU*i/128) for i in range(129)]
    tabung_jalur("Kantung_Fold_Detail", jalur, 0.0022, mat["tali"], 8)


# 6. Koin pipih berbingkai dan relief berlian
def buat_koin(indeks, posisi, rotasi, mat):
    r = 0.019 + (indeks % 3)*0.001
    h = 0.0025
    profil = [(0, -h), (r-0.001, -h), (r, -h+0.0007),
              (r, h-0.0007), (r-0.0007, h), (r-0.002, h),
              (r-0.0025, h-0.0008), (0, h-0.0008)]
    logam = mat["emas"] if indeks % 2 else mat["kuningan"]
    obj = buat_mesh_putar("Kantung_Coin_%02d" % indeks, profil, 40, logam)
    bevel = obj.modifiers.new("Bevel_Tepi_Koin", "BEVEL")
    bevel.width = 0.00045
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    # Relief kecil berupa berlian, ditanam sedikit ke muka koin.
    z = h - 0.0008
    v = [(0, -0.008, z-0.0002), (0.005, 0, z-0.0002),
         (0, 0.008, z-0.0002), (-0.005, 0, z-0.0002), (0, 0, z+0.001)]
    f = [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    relief = mesh_baru("Relief", v, f, logam, False)
    # Jadikan relief anak koin agar ikut berputar.
    relief.parent = obj
    relief.name = obj.name + "_Relief"
    obj.location = posisi
    obj.rotation_euler = tuple(math.radians(a) for a in rotasi)
    return obj


def buat_koin_kantung(mat):
    susunan = [((-0.010, 0.004, 0.238), (7, -6, 12)),
               ((0.009, -0.005, 0.245), (5, 7, -20)),
               ((-0.010, 0.007, 0.253), (8, -8, 30)),
               ((0.014, 0.009, 0.263), (20, 8, -12)),
               ((-0.025, -0.008, 0.267), (-14, -22, 16))]
    return [buat_koin(i, p, r, mat) for i, (p, r) in enumerate(susunan, 1)]


# 7. Validasi dan program utama
def validasi_kantung(badan, koin):
    import bmesh
    if len(koin) != 5 or badan.name != "Kantung_Body":
        raise RuntimeError("Komponen utama tidak lengkap")
    for obj in KOLEKSI.objects:
        if obj.type != "MESH" or not obj.data.materials:
            raise RuntimeError("Objek atau material tidak valid: " + obj.name)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        try:
            if any(not e.is_manifold for e in bm.edges):
                raise RuntimeError("Mesh tidak tertutup: " + obj.name)
            if bm.calc_volume(signed=True) <= 0:
                raise RuntimeError("Normal terbalik: " + obj.name)
        finally:
            bm.free()
    print("Validasi selesai. Koin:", len(koin), "| Objek:", len(KOLEKSI.objects))


def main():
    global KOLEKSI
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    KOLEKSI = bpy.data.collections.new("Kantung_Uang")
    bpy.context.scene.collection.children.link(KOLEKSI)
    mat = buat_material()
    badan = buat_badan(mat)
    buat_ikatan(mat)
    buat_detail_mulut(mat)
    koin = buat_koin_kantung(mat)
    validasi_kantung(badan, koin)
    ekspor(NAMA_BERKAS)


if __name__ == "__main__":
    main()
