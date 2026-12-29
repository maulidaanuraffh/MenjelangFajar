"""
Akta Tanah · Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | A4 mendatar, sisi atas menghadap +Z.
Buka di Scripting atau jalankan:
  blender --background --python tools/blender/akta_tanah.py
Output: assets/models/akta_tanah.glb
"""

import math
import os
import random

import bpy
import numpy as np

LEBAR, PANJANG = 0.210, 0.297
TEBAL = 0.00055
JARAK = 0.00067
JUMLAH = 5
Z_ATEP = (JUMLAH - 1) * JARAK + TEBAL
Z_TINTA = Z_ATEP + 0.00006
KOLEKSI = None


def bersihkan_adegan():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    lama = bpy.data.collections.get("Akta_Tanah")
    if lama:
        bpy.data.collections.remove(lama)


def folder_proyek():
    # Cari root dari lokasi script, termasuk ketika dibuka lewat Text Editor.
    sumber = [globals().get("__file__")]
    sumber.extend(bpy.path.abspath(t.filepath) for t in bpy.data.texts
                  if t.filepath and os.path.basename(t.filepath).lower() == "akta_tanah.py")
    for file in sumber:
        if not file or not os.path.isabs(file) or not os.path.isfile(file):
            continue
        folder = os.path.dirname(os.path.realpath(file))
        while True:
            if os.path.isfile(os.path.join(folder, "project.godot")):
                return folder
            induk = os.path.dirname(folder)
            if induk == folder:
                break
            folder = induk
    lokasi = r"D:\Coding\GitHub\MenjelangFajar-Baru"
    if os.path.isfile(os.path.join(lokasi, "project.godot")):
        return os.path.realpath(lokasi)
    raise RuntimeError("Root proyek tidak ditemukan. Simpan script di tools/blender.")


def ekspor(nama_berkas):
    folder = os.path.join(folder_proyek(), "assets", "models")
    os.makedirs(folder, exist_ok=True)
    jalur = os.path.abspath(os.path.join(folder, nama_berkas))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in KOLEKSI.all_objects:
        obj.select_set(True)
    hasil = bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',
        filepath=jalur, export_format="GLB", export_apply=True,
        export_materials="EXPORT", export_image_format="AUTO",
        export_yup=True, use_selection=True)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur) == 0:
        raise RuntimeError("Ekspor gagal: " + jalur)
    print("Ekspor berhasil:", jalur, "|", os.path.getsize(jalur), "byte")
    return jalur


def material(nama, warna, kasar=0.85):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    return mat


def buat_material():
    kertas = material("MAT_Kertas_Krem_Tua", (0.65, 0.53, 0.34))
    # Tekstur halus dibuat lokal dan dikemas ke dalam GLB.
    h, w = 724, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x/(w-1), y/(h-1)
    tepi = np.minimum.reduce([x, 1-x, y, 1-y])
    gelap = np.exp(-tepi/0.025) * 0.11
    noda = np.zeros_like(x)
    rng = random.Random(73)
    for _ in range(13):
        cx, cy = rng.random(), rng.random()
        rx, ry = rng.uniform(0.025, 0.12), rng.uniform(0.02, 0.08)
        noda += rng.uniform(0.012, 0.035)*np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    noise = np.random.default_rng(73).normal(0, 0.008, (h, w)).astype(np.float32)
    nilai = np.clip(1 - gelap - noda + noise, 0.7, 1.02)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    for c, dasar in enumerate((0.88, 0.81, 0.65)):
        rgba[:, :, c] = np.clip(dasar*nilai, 0, 1)
    img = bpy.data.images.new("Akta_Kertas_Tua", width=w, height=h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    node = kertas.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    kertas.node_tree.links.new(node.outputs["Color"],
        kertas.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return {"kertas": kertas,
            "tepi": material("MAT_Tepi_Kertas", (0.39, 0.29, 0.16)),
            "tinta": material("MAT_Tinta_Arang", (0.034, 0.029, 0.023)),
            "cap": material("MAT_Cap_Merah_Tua", (0.22, 0.018, 0.014))}


def mesh_baru(nama, verts, faces, mat):
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    mesh.materials.append(mat)
    return obj


def buat_halaman(i, mat):
    # Hanya sudut terluar sedikit terangkat. Bidang tinta tetap rata.
    nx, ny = 21, 29
    verts, faces = [], []
    for sisi in (0, 1):
        for j in range(ny):
            v = 2*j/(ny-1)-1
            for k in range(nx):
                u = 2*k/(nx-1)-1
                sudut = max(0, (abs(u)-0.90)/0.10)**2 * max(0, (abs(v)-0.90)/0.10)**2
                lengkung = (0.0007 if u*v > 0 else 0.0011)*sudut
                verts.append((u*LEBAR/2, v*PANJANG/2, sisi*TEBAL+lengkung))
    n = nx*ny
    for j in range(ny-1):
        for k in range(nx-1):
            a = j*nx+k
            q = (a, a+1, a+nx+1, a+nx)
            faces.extend([tuple(reversed(q)), tuple(t+n for t in q)])
    tepi = (list(range(nx)) + [j*nx+nx-1 for j in range(1, ny)]
            + list(range(n-2, n-nx-1, -1)) + [j*nx for j in range(ny-2, 0, -1)])
    awal_sisi = len(faces)
    for j, a in enumerate(tepi):
        b = tepi[(j+1) % len(tepi)]
        faces.append((a, b, b+n, a+n))
    obj = mesh_baru("Akta_Cover" if i == JUMLAH-1 else "Akta_Pages_%02d" % (i+1),
                    verts, faces, mat["kertas"])
    obj.data.materials.append(mat["tepi"])
    for p in obj.data.polygons:
        if p.index >= awal_sisi:
            p.material_index = 1
    uv = obj.data.uv_layers.new(name="UVMap")
    for loop in obj.data.loops:
        v = obj.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (v.x/LEBAR+0.5, v.y/PANJANG+0.5)
    obj.location = ((0 if i == JUMLAH-1 else 0.0015*math.sin(i*2+1)),
                    (0 if i == JUMLAH-1 else 0.0012*math.cos(i*2)), i*JARAK)
    obj.rotation_euler.z = 0 if i == JUMLAH-1 else math.radians((i-2)*0.28)
    return obj


def teks_mesh(nama, isi, x, y, ukuran, mat, tengah=False, miring=0):
    # Konversi font bawaan Blender ke mesh agar terbaca di Godot.
    data = bpy.data.curves.new(nama + "_Font", "FONT")
    data.body = isi
    data.size = ukuran
    data.align_x = "CENTER" if tengah else "LEFT"
    data.shear = miring
    obj = bpy.data.objects.new(nama, data)
    KOLEKSI.objects.link(obj)
    obj.location = (x, y, Z_TINTA)
    data.materials.append(mat)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
    hasil = bpy.data.objects.new(nama + "_Mesh", mesh)
    KOLEKSI.objects.link(hasil)
    hasil.location = obj.location
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(data)
    return hasil


def garis(nama, segmen, lebar, mat, z=Z_TINTA):
    verts, faces = [], []
    for (x1,y1), (x2,y2) in segmen:
        dx, dy = x2-x1, y2-y1
        panjang = math.hypot(dx, dy)
        if panjang == 0:
            continue
        u, v = -dy/panjang*lebar/2, dx/panjang*lebar/2
        a = len(verts)
        verts.extend([(x1+u,y1+v,z), (x1-u,y1-v,z),
                      (x2-u,y2-v,z), (x2+u,y2+v,z)])
        faces.append((a,a+1,a+2,a+3))
    return mesh_baru(nama, verts, faces, mat)


def kotak(x1, y1, x2, y2):
    return [((x1,y1),(x2,y1)), ((x2,y1),(x2,y2)),
            ((x2,y2),(x1,y2)), ((x1,y2),(x1,y1))]


def buat_cap(mat):
    cx, cy = 0.063, -0.102
    seg = []
    for r in (0.017, 0.0145):
        for i in range(64):
            a, b = math.tau*i/64, math.tau*(i+1)/64
            seg.append(((cx+r*math.cos(a), cy+r*math.sin(a)),
                        (cx+r*math.cos(b), cy+r*math.sin(b))))
    garis("Akta_Stamp_Ring", seg, 0.00055, mat)
    teks_mesh("Akta_Stamp_Arsip", "ARSIP", cx, cy+0.001, 0.0042, mat, True)
    teks_mesh("Akta_Stamp_Contoh", "CONTOH", cx, cy-0.006, 0.0031, mat, True)


def buat_isi(mat):
    tinta = mat["tinta"]
    teks_mesh("Akta_Text_Header", "AKTA TANAH", 0, 0.119, 0.013, tinta, True)
    teks_mesh("Akta_Text_Number", "Nomor arsip fiktif: MF-CONTOH-017", 0, 0.105, 0.0043, tinta, True)
    isi = [
        ("Section_Owner", "I. IDENTITAS PEMILIK", 0.082, 0.0055),
        ("Owner", "Nama pemilik : Broto Sudirman", 0.070, 0.0050),
        ("Status", "Status arsip : Catatan kepemilikan lama", 0.060, 0.0043),
        ("Register", "Register : Buku Arsip Desa Contoh", 0.051, 0.0043),
        ("Section_Land", "II. DATA BIDANG TANAH", 0.037, 0.0055),
        ("Location", "Lokasi : Desa Contoh, Wilayah Fiktif", 0.026, 0.0043),
        ("Area", "Luas : 840 m2     Penggunaan : Pekarangan", 0.017, 0.0043),
        ("Section_Boundary", "III. BATAS BIDANG", 0.004, 0.0052),
        ("Sign_Label", "Tanda tangan pemilik", -0.080, 0.0043),
        ("Archive_Label", "Cap arsip", -0.080, 0.0043),
        ("Footer", "Dokumen fiktif untuk Menjelang Fajar", -0.134, 0.0036),
    ]
    for nama, isi_teks, y, ukuran in isi:
        teks_mesh("Akta_Text_" + nama, isi_teks, 0.063 if nama == "Archive_Label" else
                  (0 if nama == "Footer" else -0.090), y, ukuran, tinta, nama == "Footer")
    teks_mesh("Akta_Signature_Owner", "Broto Sudirman", -0.090, -0.118, 0.0063, tinta, miring=0.18)
    garis("Akta_Decoration", kotak(-0.096,-0.140,0.096,0.140)
          + [((-0.089,0.099),(0.089,0.099)), ((-0.090,-0.122),(-0.014,-0.122))],
          0.00035, tinta)
    # Tabel batas tanah dengan empat baris.
    x1, x2, atas, bawah = -0.09, 0.09, -0.003, -0.065
    seg = kotak(x1,bawah,x2,atas)
    for x in (-0.047, 0.012):
        seg.append(((x,bawah),(x,atas)))
    for j in range(1,5):
        y = atas - j*(atas-bawah)/5
        seg.append(((x1,y),(x2,y)))
    garis("Akta_Table_Lines", seg, 0.00028, tinta)
    baris = [("Arah","Jenis batas","Keterangan"),
             ("Utara","Jalan","Jalan desa"),
             ("Selatan","Lahan","Kebun contoh"),
             ("Timur","Saluran","Parit kecil"),
             ("Barat","Lahan","Tanah kosong")]
    for j, row in enumerate(baris):
        y = atas - (j+1)*((atas-bawah)/5) + 0.0027
        for k, teks in enumerate(row):
            teks_mesh("Akta_Text_Table_%d_%d" % (j,k), teks,
                      (-0.087,-0.044,0.015)[k], y, 0.0039, tinta)
    buat_cap(mat["cap"])


def main():
    global KOLEKSI
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1
    KOLEKSI = bpy.data.collections.new("Akta_Tanah")
    bpy.context.scene.collection.children.link(KOLEKSI)
    mat = buat_material()
    for i in range(JUMLAH):
        buat_halaman(i, mat)
    buat_isi(mat)
    root = bpy.data.objects.new("Akta_Tanah_Root", None)
    KOLEKSI.objects.link(root)
    for obj in list(KOLEKSI.objects):
        if obj != root:
            obj.parent = root
    ekspor("akta_tanah.glb")


if __name__ == "__main__":
    main()
