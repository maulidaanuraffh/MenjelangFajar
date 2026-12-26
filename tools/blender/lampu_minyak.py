"""
B-04 Lampu Minyak (Propleyer-Menjelang Fajar)
Pembuat: Callista Rahma Putri (251511004)
Target : Blender 3.6+

Cara pakai:
1. Blender > Scripting > Open lampu_minyak.py > Run Script.
2. Terminal:
   blender --background --python tools/blender/lampu_minyak.py

Output: assets/models/lampu_minyak.glb
Satuan meter, sumbu vertikal Z, titik asal aset di lantai.
"""

import math
import os

import bpy

NAMA_BERKAS = "lampu_minyak.glb"
SEGMEN = 96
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
    lama = bpy.data.collections.get("Lampu_Minyak")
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
        if t.filepath and os.path.basename(t.filepath).lower() == "lampu_minyak.py":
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
        filepath=jalur, export_format="GLB", export_apply=True,
        export_yup=True, export_materials="EXPORT", use_selection=True
    )
    if "FINISHED" not in hasil or not os.path.isfile(jalur) or os.path.getsize(jalur) == 0:
        raise RuntimeError("Ekspor gagal: " + jalur)
    print("Diekspor:", jalur)
    return jalur


# 2. Material glTF
def material_logam(nama, warna, kasar, metalik):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Metallic"].default_value = metalik
    return mat


def buat_material():
    mat = {
        "perunggu": material_logam("MAT_Perunggu_Tua", (0.19, 0.105, 0.039), 0.48, 0.82),
        "kuningan": material_logam("MAT_Kuningan_Aus", (0.34, 0.22, 0.09), 0.39, 0.78),
        "gelap": material_logam("MAT_Logam_Gelap", (0.065, 0.046, 0.028), 0.52, 0.78),
        "sumbu": material_logam("MAT_Sumbu_Arang", (0.025, 0.014, 0.008), 0.94, 0),
    }
    kaca = material_logam("MAT_Kaca_Semprong", (0.94, 0.97, 0.93), 0.075, 0)
    p = kaca.node_tree.nodes.get("Principled BSDF")
    # Blender 3.6 menamai masukan ini "Transmission", Blender 4 "Transmission Weight".
    tembus = "Transmission Weight" if "Transmission Weight" in p.inputs else "Transmission"
    p.inputs[tembus].default_value = 1.0
    p.inputs["IOR"].default_value = 1.46
    mat["kaca"] = kaca
    api = bpy.data.materials.new("MAT_Emisi_Api")
    api.use_nodes = True
    nodes = api.node_tree.nodes
    nodes.clear()
    emisi = nodes.new("ShaderNodeEmission")
    emisi.inputs["Color"].default_value = (1.0, 0.30, 0.035, 1)
    emisi.inputs["Strength"].default_value = 8.0
    keluar = nodes.new("ShaderNodeOutputMaterial")
    api.node_tree.links.new(emisi.outputs["Emission"], keluar.inputs["Surface"])
    mat["api"] = api
    return mat


# 3. Revolusi profil radius dan tinggi
def buat_mesh_putar(nama, profil, segmen, material, variasi=None, pusat=None, bevel=0):
    """Profil berurutan mengelilingi penampang padat, dari luar bawah ke atas.
    Profil ditutup otomatis. Radius nol memakai satu titik agar tidak degenerat.
    variasi(r,z,theta) mengubah radius, pusat(z) menggeser pusat untuk api.
    """
    if segmen < 3 or len(profil) < 3:
        raise ValueError("Profil atau segmen tidak valid")
    z_asal = min(z for r, z in profil)
    verts, rings, faces = [], [], []
    for r, z in profil:
        if r < 0:
            raise ValueError("Radius tidak boleh negatif")
        dx, dy = pusat(z) if pusat else (0, 0)
        if r < 1e-9:
            rings.append([len(verts)])
            verts.append((dx, dy, z - z_asal))
        else:
            ring = []
            for i in range(segmen):
                a = TAU * i / segmen
                rr = variasi(r, z, a) if variasi else r
                ring.append(len(verts))
                verts.append((dx + rr * math.cos(a), dy + rr * math.sin(a), z - z_asal))
            rings.append(ring)
    for k, ring in enumerate(rings):
        berikut = rings[(k + 1) % len(rings)]
        if len(ring) == len(berikut) == 1:
            continue
        for i in range(segmen):
            j = (i + 1) % segmen
            if len(ring) == 1:
                faces.append((ring[0], berikut[j], berikut[i]))
            elif len(berikut) == 1:
                faces.append((ring[i], ring[j], berikut[0]))
            else:
                faces.append((ring[i], ring[j], berikut[j], berikut[i]))
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    obj.location.z = z_asal
    mesh.materials.append(material)
    for p in mesh.polygons:
        p.use_smooth = True
    if bevel:
        mod = obj.modifiers.new("Bevel_Logam", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(35)
    return obj


def variasi_alas(r, z, a):
    # Rusuk sangat dangkal di badan alas, mereda pada bibir dan permukaan datar.
    bobot = math.exp(-((z - 0.027) / 0.014) ** 2)
    return r * (1 + bobot * (0.005 * math.cos(24*a) + 0.002 * math.sin(7*a)))


def cincin(nama, r, z, tebal, tinggi, mat):
    profil = [(r-tebal/2, z-tinggi/2), (r+tebal/2, z-tinggi/2),
              (r+tebal/2, z+tinggi/2), (r-tebal/2, z+tinggi/2)]
    return buat_mesh_putar(nama, profil, SEGMEN, mat, bevel=0.0006)


# 4. Alas dan wadah minyak
def buat_alas(mat):
    profil = [
        (0, 0), (0.086, 0), (0.098, 0.002), (0.104, 0.006),
        (0.105, 0.011), (0.103, 0.015), (0.098, 0.018),
        (0.094, 0.019), (0.091, 0.024), (0.085, 0.030),
        (0.073, 0.037), (0.060, 0.042), (0.051, 0.047),
        (0.048, 0.052), (0.049, 0.056), (0.053, 0.059),
        (0.054, 0.063), (0.051, 0.066), (0.046, 0.068),
        (0.045, 0.073), (0, 0.073)
    ]
    return buat_mesh_putar("Lampu_Base", profil, SEGMEN, mat["perunggu"],
                           variasi=variasi_alas, bevel=0.0008)


def buat_wadah(mat):
    # Dinding dan dasar dalam membentuk reservoir berongga setebal sekitar 3 mm.
    profil = [
        (0, 0.069), (0.046, 0.069), (0.052, 0.073),
        (0.063, 0.078), (0.073, 0.086), (0.079, 0.096),
        (0.080, 0.111), (0.077, 0.124), (0.069, 0.135),
        (0.056, 0.145), (0.042, 0.152), (0.035, 0.158),
        (0.034, 0.169), (0.036, 0.171), (0.036, 0.176),
        (0.031, 0.176), (0.030, 0.169), (0.031, 0.158),
        (0.039, 0.149), (0.054, 0.142), (0.067, 0.132),
        (0.074, 0.122), (0.077, 0.110), (0.076, 0.098),
        (0.071, 0.089), (0.060, 0.082), (0.046, 0.077), (0, 0.077)
    ]
    return buat_mesh_putar("Lampu_Oil_Reservoir", profil, SEGMEN,
                           mat["perunggu"], bevel=0.0006)


def buat_sambungan(mat):
    cincin("Lampu_Base_Rim", 0.102, 0.011, 0.002, 0.003, mat["kuningan"])
    cincin("Lampu_Neck_Ring", 0.052, 0.062, 0.003, 0.003, mat["kuningan"])
    cincin("Lampu_Reservoir_Rim", 0.078, 0.109, 0.0025, 0.003, mat["kuningan"])
    cincin("Lampu_Filler_Collar", 0.034, 0.174, 0.003, 0.004, mat["gelap"])


# 5. Dudukan dan sumbu
def buat_dudukan(mat):
    profil = [
        (0.013, 0.174), (0.033, 0.174), (0.036, 0.179),
        (0.035, 0.184), (0.030, 0.187), (0.025, 0.191),
        (0.023, 0.199), (0.023, 0.208), (0.020, 0.213),
        (0.014, 0.215), (0.010, 0.215), (0.010, 0.180)
    ]
    buat_mesh_putar("Lampu_Wick_Holder", profil, 64, mat["gelap"], bevel=0.0006)
    cincin("Lampu_Burner_Band", 0.024, 0.200, 0.002, 0.003, mat["kuningan"])
    # Dudukan kaca berbentuk mangkuk terbuka dengan bibir penahan.
    profil_kaca = [(0.023, 0.194), (0.030, 0.194), (0.044, 0.197),
                   (0.052, 0.203), (0.055, 0.206), (0.055, 0.211),
                   (0.051, 0.211), (0.049, 0.207), (0.040, 0.202),
                   (0.023, 0.198)]
    buat_mesh_putar("Lampu_Chimney_Support", profil_kaca, SEGMEN,
                    mat["kuningan"], bevel=0.0006)
    wick = [(0, 0.208), (0.006, 0.208), (0.006, 0.233),
            (0.005, 0.237), (0, 0.237)]
    buat_mesh_putar("Lampu_Wick", wick, 32, mat["sumbu"])


# 6. Semprong kaca berdinding tipis
def buat_semprong(mat):
    luar = [
        (0.050, 0.208), (0.051, 0.214), (0.055, 0.224),
        (0.061, 0.238), (0.064, 0.252), (0.0645, 0.263),
        (0.062, 0.277), (0.057, 0.292), (0.050, 0.308),
        (0.043, 0.325), (0.039, 0.341), (0.038, 0.355),
        (0.038, 0.372), (0.039, 0.388), (0.042, 0.403),
        (0.046, 0.412), (0.0465, 0.415)
    ]
    # Jalur dalam kembali ke bawah, menutup ketebalan di kedua bibir.
    dalam = [(r-0.0022, z) for r, z in reversed(luar)]
    return buat_mesh_putar("Lampu_Glass_Chimney", luar + dalam, SEGMEN, mat["kaca"])


# 7. Api statis dengan sedikit lengkungan
def buat_api(mat):
    profil = [(0, 0.2365), (0.003, 0.237), (0.0065, 0.242),
              (0.008, 0.249), (0.0075, 0.257), (0.0055, 0.265),
              (0.0035, 0.274), (0.0015, 0.282), (0, 0.287)]
    def pusat(z):
        t = max(0, (z-0.2365) / 0.0505)
        return (0.005*t*t, 0.0015*t*t)
    return buat_mesh_putar("Lampu_Flame", profil, 40, mat["api"], pusat=pusat)


# 8. Validasi mesh tertutup dan program utama
def validasi_lampu():
    import bmesh
    wajib = {"Lampu_Base", "Lampu_Oil_Reservoir", "Lampu_Glass_Chimney",
             "Lampu_Wick_Holder", "Lampu_Wick", "Lampu_Flame"}
    if not wajib.issubset({o.name for o in KOLEKSI.objects}):
        raise RuntimeError("Komponen utama belum lengkap")
    for obj in KOLEKSI.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        try:
            if any(not e.is_manifold for e in bm.edges):
                raise RuntimeError("Mesh tidak tertutup: " + obj.name)
            if bm.calc_volume(signed=True) <= 0:
                raise RuntimeError("Arah normal tidak sesuai: " + obj.name)
        finally:
            bm.free()
    print("Validasi selesai:", len(KOLEKSI.objects), "objek tertutup.")


def main():
    global KOLEKSI
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    KOLEKSI = bpy.data.collections.new("Lampu_Minyak")
    bpy.context.scene.collection.children.link(KOLEKSI)
    mat = buat_material()
    buat_alas(mat)
    buat_wadah(mat)
    buat_sambungan(mat)
    buat_dudukan(mat)
    buat_semprong(mat)
    buat_api(mat)
    validasi_lampu()
    ekspor(NAMA_BERKAS)


if __name__ == "__main__":
    main()
