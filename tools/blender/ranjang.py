"""
B-02 Ranjang (Menjelang Fajar - Propleyer 2A)
Pembuat: Callista Rahma Putri (251511004)
Target  : Blender 3.6+

Cara pakai:
1. Blender > Scripting > Open ranjang.py > Run Script.
2. Terminal:
   blender --background --python tools/blender/ranjang.py

Output:
   assets/models/ranjang.glb

Orientasi:
   X = kiri / kanan
   Y = depan / belakang
   Z = atas / bawah
   Bagian depan ranjang menghadap -Y.

Ukuran keseluruhan (perkiraan):
   Lebar       : 1.73 m
   Kedalaman   : 2.14 m
   Tinggi      : 1.34 m

Ukuran kasur:
   Lebar       : 1.60 m
   Panjang     : 2.00 m
   Tebal       : 0.25 m

Tinggi kolong  : 0.60 m
"""

import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Vector

NAMA_BERKAS = "ranjang.glb"
TINGGI_KOLONG = 0.60
LEBAR_KASUR = 1.60
PANJANG_KASUR = 2.00
TEBAL_KASUR = 0.25
ATAS_KASUR = TINGGI_KOLONG + TEBAL_KASUR


# 1. Pembersihan dan ekspor, mengikuti struktur lemari.py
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
        if t.filepath and os.path.basename(t.filepath).lower() == "ranjang.py":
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


# 2. Material PBR dan tekstur kecil yang dipak untuk glTF
def tekstur_prosedural(nama, jenis, warna):
    n = 256
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    tau = 2 * math.pi
    if jenis == "kayu":
        # Gelombang periodik menghasilkan serat halus yang dapat diulang.
        fase = tau * (22 * x + 0.28 * np.sin(tau * y)
                       + 0.12 * np.sin(tau * (3 * y + 2 * x)))
        variasi = (0.075 * np.sin(fase) + 0.035 * np.sin(2 * fase)
                   + 0.055 * np.sin(tau * (4 * x + y)))
    else:
        variasi = (0.025 * np.sin(tau * 64 * x) * np.sin(tau * 64 * y)
                   + 0.035 * np.sin(tau * (3 * x + 2 * y)))
    piksel = np.ones((n, n, 4), dtype=np.float32)
    for c in range(3):
        piksel[:, :, c] = np.clip(warna[c] * (1 + variasi), 0, 1)
    img = bpy.data.images.new(nama, width=n, height=n, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(piksel.ravel())
    img.update()
    img.pack()
    return img


def material(nama, warna_srgb, kasar, logam=0.0, jenis=None):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    # Nilai warna gambar memakai sRGB. Warna shader konstan memakai linear.
    linear = tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92
                   for v in warna_srgb)
    mat.diffuse_color = (*linear, 1)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*linear, 1)
    bsdf.inputs["Roughness"].default_value = kasar
    bsdf.inputs["Metallic"].default_value = logam
    if jenis:
        img = tekstur_prosedural(nama + "_Texture", jenis, warna_srgb)
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        node.location = (-320, 160)
        mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def buat_material():
    return {
        "kayu": material("MAT_Kayu_Tua", (0.26, 0.15, 0.095), 0.68, jenis="kayu"),
        "lis": material("MAT_Lis_Kayu", (0.32, 0.20, 0.13), 0.60, jenis="kayu"),
        "besi": material("MAT_Besi_Tua", (0.27, 0.23, 0.18), 0.43, 0.72),
        "kasur": material("MAT_Kasur", (0.76, 0.73, 0.65), 0.88, jenis="kain"),
        "selimut": material("MAT_Selimut", (0.29, 0.28, 0.26), 0.93, jenis="kain"),
        "bantal": material("MAT_Bantal", (0.72, 0.68, 0.58), 0.90, jenis="kain"),
        "jahit": material("MAT_Jahitan", (0.53, 0.48, 0.39), 0.87),
    }


# 3. Pembantu geometri
def beri_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def tambah_bevel(obj, lebar, segmen=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = lebar
    mod.segments = segmen
    mod = obj.modifiers.new("Normal", "WEIGHTED_NORMAL")
    mod.keep_sharp = True


def buat_balok(nama, posisi, ukuran, mat, bevel=0.0, segmen=2):
    bpy.ops.mesh.primitive_cube_add(location=posisi)
    obj = bpy.context.object
    obj.name = nama
    obj.dimensions = ukuran
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    beri_material(obj, mat)
    if bevel:
        tambah_bevel(obj, bevel, segmen)
    return obj


def mesh_baru(nama, verts, faces, mat, halus=True):
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    beri_material(obj, mat)
    # UV planar untuk kain. Tekstur tidak memerlukan node prosedural di Godot.
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        p = mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (p.x * 1.5, p.y * 1.5)
    if halus:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def buat_garis(nama, titik, radius, mat, tutup=False):
    # Tabung tipis untuk lis dan jahitan, dikonversi menjadi mesh.
    kurva = bpy.data.curves.new(nama, "CURVE")
    kurva.dimensions = "3D"
    kurva.bevel_depth = radius
    kurva.bevel_resolution = 2
    kurva.resolution_u = 1
    kurva.use_fill_caps = True
    spline = kurva.splines.new("POLY")
    spline.points.add(len(titik) - 1)
    for p, xyz in zip(spline.points, titik):
        p.co = (*xyz, 1)
    spline.use_cyclic_u = tutup
    obj = bpy.data.objects.new(nama, kurva)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    return bpy.context.object


# 4. Rangka dan kaki
def buat_kaki_ranjang(mat):
    for label, x, y in (("LF", -0.76, -0.94), ("RF", 0.76, -0.94),
                        ("LB", -0.76, 0.94), ("RB", 0.76, 0.94)):
        verts = []
        # Kaki meruncing dengan bahu pada bagian atas.
        for z, r in ((0.0, 0.047), (0.08, 0.050), (0.39, 0.067), (0.58, 0.075)):
            verts.extend((x + dx * r, y + dy * r, z)
                         for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
        faces = [(3, 2, 1, 0), (12, 13, 14, 15)]
        for k in range(3):
            for i in range(4):
                a, b = k * 4 + i, k * 4 + (i + 1) % 4
                faces.append((a, b, b + 4, a + 4))
        obj = mesh_baru("Ranjang_Leg_" + label, verts, faces, mat["kayu"], False)
        tambah_bevel(obj, 0.009)
        buat_balok("Ranjang_Leg_Collar_" + label, (x, y, 0.43),
                   (0.145, 0.145, 0.035), mat["lis"], 0.006)


def buat_rangka_ranjang(mat):
    # Balok hanya di tepi dan tepat di bawah kasur.
    for sisi, x in (("Left", -0.79), ("Right", 0.79)):
        buat_balok("Ranjang_Frame_" + sisi, (x, 0, 0.555),
                   (0.075, 2.04, 0.09), mat["kayu"], 0.012)
    for sisi, y in (("Foot", -0.99), ("Head", 0.99)):
        buat_balok("Ranjang_Frame_" + sisi, (0, y, 0.555),
                   (1.51, 0.075, 0.09), mat["kayu"], 0.012)
    # Bilah penyangga berada di dalam rangka, bagian atas tepat z=0,60.
    for i in range(9):
        y = -0.88 + i * 0.22
        buat_balok("Ranjang_Slat_%02d" % (i + 1), (0, y, 0.585),
                   (1.51, 0.085, 0.03), mat["kayu"], 0.004)


def buat_detail_ranjang(mat):
    # Sandaran kepala klasik dengan puncak dan lis lengkung sederhana.
    for sisi, x in (("Left", -0.79), ("Right", 0.79)):
        buat_balok("Ranjang_Head_Post_" + sisi, (x, 1.035, 0.91),
                   (0.115, 0.115, 0.80), mat["kayu"], 0.015)
        buat_balok("Ranjang_Head_Cap_" + sisi, (x, 1.035, 1.31),
                   (0.15, 0.15, 0.055), mat["lis"], 0.012)
    # Papan dengan garis atas melengkung meruncing di tengah.
    profil = []
    for i in range(33):
        x = -0.745 + 1.49 * i / 32
        z = 1.13 + 0.18 * (1 - abs(x / 0.745)) ** 0.75
        profil.append((x, z))
    outline = [(-0.745, 0.66), (0.745, 0.66)] + list(reversed(profil))
    verts = [(x, y, z) for y in (1.005, 1.065) for x, z in outline]
    n = len(outline)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    obj = mesh_baru("Ranjang_Headboard", verts, faces, mat["kayu"], False)
    tambah_bevel(obj, 0.009)
    buat_garis("Ranjang_Headboard_Trim", [(x, 0.999, z - 0.016) for x, z in profil],
               0.012, mat["lis"])
    buat_balok("Ranjang_Headboard_Rail", (0, 0.999, 0.73),
               (1.49, 0.035, 0.045), mat["lis"], 0.007)
    # Lis muka berada di bawah kasur agar tidak menembus selimut.
    buat_balok("Ranjang_Footboard_Trim", (0, -1.035, 0.555),
               (1.48, 0.025, 0.045), mat["lis"], 0.006)


# 5. Kasur
def buat_kasur(mat):
    obj = buat_balok("Ranjang_Mattress", (0, 0, TINGGI_KOLONG + TEBAL_KASUR / 2),
                     (LEBAR_KASUR, PANJANG_KASUR, TEBAL_KASUR),
                     mat["kasur"], 0.065, 4)
    # Jahitan mengikuti sudut kasur yang membulat.
    pts = []
    r = 0.065
    for cx, cy, awal in ((0.8-r, 1-r, 0), (-0.8+r, 1-r, 90),
                         (-0.8+r, -1+r, 180), (0.8-r, -1+r, 270)):
        for j in range(7):
            a = math.radians(awal + 90 * j / 6)
            pts.append((cx + (r + 0.001) * math.cos(a),
                        cy + (r + 0.001) * math.sin(a), 0.725))
    buat_garis("Ranjang_Mattress_Piping", pts, 0.0025, mat["jahit"], True)
    return obj


# 6. Selimut berupa grid melengkung, dengan lipatan dan ujung tak simetris
def belokkan_tepi(v, batas, radius):
    """Ubah koordinat datar menjadi lengkungan seperempat lingkaran lalu jatuhan."""
    tanda = -1 if v < 0 else 1
    d = abs(v) - (batas - radius)
    if d <= 0:
        return v, 0.0
    sudut = min(d / radius, math.pi / 2)
    posisi = batas - radius + radius * math.sin(sudut)
    turun = radius * (1 - math.cos(sudut))
    if d > radius * math.pi / 2:
        turun += d - radius * math.pi / 2
    return tanda * posisi, turun


def buat_selimut(mat):
    nx, ny = 65, 57
    verts, faces = [], []
    for j in range(ny):
        v = j / (ny - 1)
        # Ujung kaki lebih panjang, sisi kanan dan kiri sedikit berbeda.
        for i in range(nx):
            u = 2 * i / (nx - 1) - 1
            lebar = 0.99 + 0.025 * math.sin(8 * v + 1.2 * u)
            x0 = u * lebar
            y0 = -1.16 + v * 1.62 + 0.022 * math.sin(5 * u + 1) * v**6
            x, dx = belokkan_tepi(x0, 0.805, 0.06)
            # Hanya ujung kaki yang menjuntai.
            if y0 < -0.94:
                yy, dy = belokkan_tepi(y0, 1.005, 0.06)
            else:
                yy, dy = y0, 0.0
            jatuh = math.hypot(dx, dy)
            lipat = (0.012 * (1 + math.sin(13 * x + 3 * yy))
                     + 0.009 * (1 + math.sin(20 * yy - 5 * x + 0.8))
                     + 0.008 * math.exp(-((yy - 0.43) / 0.085)**2))
            z = ATAS_KASUR + 0.008 + lipat - jatuh
            # Batas aman memperhitungkan ketebalan modifier.
            z = max(TINGGI_KOLONG + 0.012, z)
            verts.append((x, yy, z))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    obj = mesh_baru("Ranjang_Blanket", verts, faces, mat["selimut"])
    solid = obj.modifiers.new("Tebal_Kain", "SOLIDIFY")
    solid.thickness = 0.008
    solid.offset = -1
    return obj


# 7. Bantal berisi volume dengan cekungan kepala
def buat_bantal(mat):
    hasil = []
    for indeks, cx, cy, sudut in ((1, -0.39, 0.74, -0.055), (2, 0.39, 0.73, 0.07)):
        n = 25
        verts, faces = [], []
        dasar = ATAS_KASUR + 0.002
        for sisi in (1, -1):
            for j in range(n):
                v = 2 * j / (n - 1) - 1
                for i in range(n):
                    u = 2 * i / (n - 1) - 1
                    # Pemetaan persegi membulat dan sedikit tidak simetris.
                    xx = 0.345 * u * (1 - 0.13 * v**6)
                    yy = 0.222 * v * (1 - 0.15 * u**6)
                    xx += 0.008 * math.sin(3 * v + indeks) * (1 - u*u)
                    yy += 0.006 * math.sin(4 * u + indeks)
                    puff = max(0, (1-u*u) * (1-v*v)) ** 0.42
                    cekung = math.exp(-((u - 0.13 * indeks)**2 / 0.22
                                        + (v + 0.10)**2 / 0.32))
                    kerut = (0.012 * math.sin(19*u + 4*v + indeks)
                             * math.exp(-((abs(v)-0.80)/0.19)**2)
                             + 0.009 * math.sin(17*v - 3*u)
                             * math.exp(-((abs(u)-0.82)/0.18)**2))
                    # Bagian bawah rata agar bertumpu pada kasur.
                    if sisi == 1:
                        z = dasar + 0.055 + 0.105*puff - 0.069*cekung*puff + kerut*puff
                    else:
                        z = dasar + 0.055 - 0.054*puff
                    x = cx + xx*math.cos(sudut) - yy*math.sin(sudut)
                    y = cy + xx*math.sin(sudut) + yy*math.cos(sudut)
                    verts.append((x, y, z + sisi * 0.002))
        lapis = n*n
        for j in range(n-1):
            for i in range(n-1):
                a = j*n+i
                q = (a, a+1, a+n+1, a+n)
                faces.append(q)
                faces.append(tuple(k+lapis for k in reversed(q)))
        batas = (list(range(n)) + [j*n+n-1 for j in range(1,n)]
                 + list(range(n*n-2, n*n-n-1, -1))
                 + [j*n for j in range(n-2,0,-1)])
        for k, a in enumerate(batas):
            b = batas[(k+1) % len(batas)]
            faces.append((a, a+lapis, b+lapis, b))
        obj = mesh_baru("Ranjang_Pillow_%02d" % indeks, verts, faces, mat["bantal"])
        hasil.append(obj)
        titik = [(verts[k][0], verts[k][1], dasar+0.055) for k in batas]
        buat_garis("Ranjang_Pillow_Seam_%02d" % indeks, titik, 0.0018, mat["jahit"], True)
    return hasil


# 8. Pemeriksaan dan program utama
def validasi_ranjang(kasur, selimut, bantal):
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    def batas_z(obj):
        evaluasi = obj.evaluated_get(deps)
        mesh = evaluasi.to_mesh()
        try:
            zs = [(evaluasi.matrix_world @ v.co).z for v in mesh.vertices]
            return min(zs), max(zs)
        finally:
            evaluasi.to_mesh_clear()
    # Bevel tidak mengubah bidang bawah kasur di bagian tengah.
    z_min, _ = batas_z(kasur)
    if abs(z_min - TINGGI_KOLONG) > 0.0001:
        raise ValueError("Batas bawah kasur tidak tepat 0,60 m: %s" % z_min)
    z_selimut, _ = batas_z(selimut)
    if z_selimut < TINGGI_KOLONG - 0.0001:
        raise ValueError("Selimut melewati batas kolong: %s" % z_selimut)
    if len(bantal) != 2:
        raise ValueError("Jumlah bantal tidak sesuai")
    # Normal mesh tertutup diperiksa dan diarahkan keluar.
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj != selimut:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            if all(e.is_manifold for e in bm.edges):
                bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
                bm.to_mesh(obj.data)
                obj.data.update()
            bm.free()
    print("Validasi kolong:", z_min, "m; selimut minimum:", z_selimut, "m")


def main():
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    mat = buat_material()
    root = bpy.data.objects.new("Ranjang", None)
    bpy.context.collection.objects.link(root)
    buat_kaki_ranjang(mat)
    buat_rangka_ranjang(mat)
    buat_detail_ranjang(mat)
    kasur = buat_kasur(mat)
    selimut = buat_selimut(mat)
    bantal = buat_bantal(mat)
    for obj in list(bpy.context.scene.objects):
        if obj != root and obj.parent is None:
            obj.parent = root
    validasi_ranjang(kasur, selimut, bantal)
    ekspor(NAMA_BERKAS)


if __name__ == "__main__":
    main()
