"""
Plank Kayu · Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | Panjang mengikuti X, origin di tengah bawah.
Jalankan melalui Scripting atau:
  blender --background --python tools/blender/plank_kayu.py
Output: assets/models/plank_kayu.glb
Tekstur sisi: ambientCG Wood093 (CC0), assets/textures/Wood093
"""

import math
import os
import random

import bpy
import bmesh
import numpy as np
from mathutils import Vector

PANJANG = 1.20
LEBAR = 0.22
TEBAL = 0.036
KOLEKSI = None


def folder_proyek():
    sumber = [globals().get("__file__")]
    sumber.extend(bpy.path.abspath(t.filepath) for t in bpy.data.texts
                  if t.filepath and os.path.basename(t.filepath).lower() == "plank_kayu.py")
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
    raise RuntimeError("Root MenjelangFajar tidak ditemukan.")


def bersihkan_adegan():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    lama = bpy.data.collections.get("Plank_Kayu")
    if lama:
        bpy.data.collections.remove(lama)


def material(nama, warna, kasar):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    return mat


def node_gambar(mat, img, lokasi):
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    node.location = lokasi
    return node


def buat_serat_ujung():
    # Cincin tumbuh pada penampang YZ, dengan pusat di luar potongan papan.
    h, w = 256, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x/(w-1)-0.5)*LEBAR
    v = (y/(h-1)-0.5)*TEBAL
    r = np.sqrt((u+0.065)**2 + (v+0.115)**2)
    fase = (r/0.0038 + 0.13*np.sin(u*95) + 0.08*np.sin(u*220+v*80))
    cincin = np.maximum(0, np.cos(math.tau*fase))**8
    noise = np.random.default_rng(41).normal(0, 0.012, (h,w))
    nilai = np.clip(1 - 0.24*cincin + 0.035*np.sin(u*160) + noise, 0.65, 1.1)
    piksel = np.ones((h,w,4), dtype=np.float32)
    for c, warna in enumerate((0.40, 0.265, 0.16)):
        piksel[:,:,c] = np.clip(warna*nilai, 0, 1)
    img = bpy.data.images.new("Plank_Serat_Ujung", width=w, height=h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(piksel.ravel())
    img.update()
    img.pack()
    return img


def buat_material():
    root = folder_proyek()
    pilihan = [os.path.join(root, "assets", "textures", "Wood093"),
               os.path.join(root, "assets", "textures", "ui", "Wood093")]
    folder = next((p for p in pilihan if os.path.isfile(
        os.path.join(p, "Wood093_1K-JPG_Color.jpg"))), pilihan[0])
    def muat(akhiran, ruang):
        jalur = os.path.join(folder, "Wood093_1K-JPG_" + akhiran + ".jpg")
        if not os.path.isfile(jalur):
            raise RuntimeError("Tekstur Wood093 tidak ditemukan: " + jalur)
        img = bpy.data.images.load(jalur, check_existing=True)
        img.colorspace_settings.name = ruang
        img.pack()
        return img

    warna_asli = muat("Color", "sRGB")
    kasar = muat("Roughness", "Non-Color")
    normal = muat("NormalGL", "Non-Color")
    # Salinan gelap dari albedo, agar warna tua ikut terbawa sebagai gambar glTF.
    w, h = warna_asli.size
    piksel = np.empty(w*h*4, dtype=np.float32)
    warna_asli.pixels.foreach_get(piksel)
    piksel = piksel.reshape((-1,4))
    piksel[:,:3] *= np.array((0.74, 0.70, 0.65), dtype=np.float32)
    img = bpy.data.images.new("Plank_Wood093_Tua", width=w, height=h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(piksel.ravel())
    img.update()
    img.pack()

    sisi = material("MAT_Plank_Wood093", (0.14, 0.065, 0.028), 0.78)
    p = sisi.node_tree.nodes.get("Principled BSDF")
    links = sisi.node_tree.links
    warna_node = node_gambar(sisi, img, (-600, 300))
    kasar_node = node_gambar(sisi, kasar, (-600, 0))
    normal_node = node_gambar(sisi, normal, (-600, -300))
    n = sisi.node_tree.nodes.new("ShaderNodeNormalMap")
    n.location = (-250, -250)
    n.inputs["Strength"].default_value = 0.55
    links.new(warna_node.outputs["Color"], p.inputs["Base Color"])
    links.new(kasar_node.outputs["Color"], p.inputs["Roughness"])
    links.new(normal_node.outputs["Color"], n.inputs["Color"])
    links.new(n.outputs["Normal"], p.inputs["Normal"])

    ujung = material("MAT_Plank_Serat_Ujung", (0.14, 0.065, 0.028), 0.83)
    tex = node_gambar(ujung, buat_serat_ujung(), (-400, 150))
    ujung.node_tree.links.new(tex.outputs["Color"],
        ujung.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return sisi, ujung


def mesh_baru(nama, verts, faces):
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    return obj


def prisma(nama, poligon, bawah, atas):
    # Profil XY berurutan berlawanan arah jarum jam.
    n = len(poligon)
    verts = [(x,y,z) for z in (bawah, atas) for x,y in poligon]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i,j,j+n,i+n))
    return mesh_baru(nama, verts, faces)


def buat_papan():
    rng = random.Random(18)
    # Sisi panjang sedikit melengkung dan ujung tidak terpotong sempurna.
    x1, x2 = -PANJANG/2, PANJANG/2
    y1, y2 = -LEBAR/2, LEBAR/2
    outline = []
    for i in range(9):
        x = x1 + (x2-x1)*i/8
        outline.append((x, y1 + rng.uniform(-0.002, 0.002)))
    outline.extend([(x2+rng.uniform(-0.001,0.001), -LEBAR*0.18),
                    (x2+rng.uniform(-0.001,0.001), LEBAR*0.20)])
    for i in range(9):
        x = x2 - (x2-x1)*i/8
        outline.append((x, y2 + rng.uniform(-0.002, 0.002)))
    outline.extend([(x1+rng.uniform(-0.001,0.001), LEBAR*0.18),
                    (x1+rng.uniform(-0.001,0.001), -LEBAR*0.20)])
    obj = prisma("Plank_Kayu", outline, 0, TEBAL)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    # Terapkan bevel luar dahulu agar retakan kecil tidak membatasi lebarnya.
    bevel = obj.modifiers.new("Bevel_Tepi", "BEVEL")
    bevel.width = 0.0018
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    return obj


def potong_detail(obj):
    pemotong = []
    # Lubang paku dangkal di kedua ujung.
    for x, y, r in [(-0.535,-0.065,0.0030),(-0.525,0.064,0.0025),
                    (0.530,-0.062,0.0027),(0.540,0.066,0.0031)]:
        profil = [(x+r*math.cos(math.tau*i/12), y+r*math.sin(math.tau*i/12))
                  for i in range(12)]
        pemotong.append(prisma("Cut_Nail", profil, 0.022, TEBAL+0.01))
    # Retakan dan goresan meruncing, sejajar arah serat.
    retak = [(-0.599,-0.025,0.15,0.0020), (0.380,0.030,0.22,0.0018),
             (-0.23,0.052,0.11,0.0011), (0.06,-0.073,0.075,0.0010),
             (-0.43,0.005,0.085,0.0013)]
    for x,y,l,w in retak:
        profil = [(x,y), (x+l*0.28,y-w*0.5), (x+l*0.69,y-w*0.27),
                  (x+l,y+w*0.15), (x+l*0.65,y+w*0.30), (x+l*0.25,y+w*0.5)]
        pemotong.append(prisma("Cut_Crack", profil, TEBAL-0.003, TEBAL+0.008))
    # Penyok kecil berbentuk cekung.
    for x,y in [(-0.37,-0.047),(0.26,0.077),(0.43,-0.038)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6,
                                             location=(x,y,TEBAL+0.0015))
        cut = bpy.context.object
        cut.name = "Cut_Dent"
        cut.scale = (0.012,0.004,0.004)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        pemotong.append(cut)
    for cut in pemotong:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new("Potong_Detail", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cut
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut, do_unlink=True)


def atur_uv(obj, sisi, ujung):
    obj.data.materials.clear()
    obj.data.materials.append(sisi)
    obj.data.materials.append(ujung)
    obj.data.update()
    # Ganti UV bawaan primitive/cutter dengan proyeksi ukuran fisik.
    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    uv = obj.data.uv_layers.new(name="UVMap")
    for p in obj.data.polygons:
        n = p.normal
        akhir = abs(n.x) > 0.72
        p.material_index = 1 if akhir else 0
        p.use_smooth = False
        for li in p.loop_indices:
            v = obj.data.vertices[obj.data.loops[li].vertex_index].co
            if akhir:
                u, w = v.y/LEBAR+0.5, v.z/TEBAL
            elif abs(n.z) >= abs(n.y):
                u, w = v.x/0.80+0.37, v.y/0.40+0.51
            else:
                u, w = v.x/0.80+0.37, v.z/0.40+0.24
            uv.data[li].uv = (u,w)


def validasi(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    try:
        if not bm.faces or any(not e.is_manifold for e in bm.edges):
            raise RuntimeError("Mesh papan tidak tertutup.")
        if bm.calc_volume(signed=True) <= 0:
            raise RuntimeError("Normal papan terbalik.")
    finally:
        bm.free()
    if not obj.data.uv_layers:
        raise RuntimeError("UV belum tersedia.")


def ekspor(nama_berkas):
    folder = os.path.join(folder_proyek(), "assets", "models")
    os.makedirs(folder, exist_ok=True)
    jalur = os.path.abspath(os.path.join(folder, nama_berkas))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in KOLEKSI.all_objects:
        obj.select_set(True)
    hasil = bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur, export_format="GLB",
        export_apply=True, export_yup=True, export_materials="EXPORT",
        export_image_format="AUTO", use_selection=True)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur) == 0:
        raise RuntimeError("Ekspor gagal: " + jalur)
    print("Ekspor berhasil:", jalur, "|", os.path.getsize(jalur), "byte")


def main():
    global KOLEKSI
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1
    KOLEKSI = bpy.data.collections.new("Plank_Kayu")
    bpy.context.scene.collection.children.link(KOLEKSI)
    sisi, ujung = buat_material()
    plank = buat_papan()
    potong_detail(plank)
    atur_uv(plank, sisi, ujung)
    validasi(plank)
    ekspor("plank_kayu.glb")


if __name__ == "__main__":
    main()
