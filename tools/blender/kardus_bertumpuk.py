"""
Kardus Bertumpuk · Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | Satuan meter, sumbu Z ke atas.
Jalankan: blender --background --python tools/blender/kardus_bertumpuk.py
Output: assets/models/kardus_bertumpuk.glb
"""

import math
import os
import random

import bpy
import numpy as np

KOLEKSI = None


def folder_proyek():
    sumber = [globals().get("__file__")]
    sumber.extend(bpy.path.abspath(t.filepath) for t in bpy.data.texts
                  if t.filepath and os.path.basename(t.filepath).lower() == "kardus_bertumpuk.py")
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
    lama = bpy.data.collections.get("Kardus_Bertumpuk")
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


def buat_material():
    # Tekstur kraft tileable dengan serat dan noda halus.
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    tau = math.tau
    rng = np.random.default_rng(31)
    serat = (0.024*np.sin(tau*(91*x+13*y))*np.sin(tau*(7*x+71*y))
             + 0.035*np.sin(tau*(3*x+2*y))*np.cos(tau*(2*x-4*y)))
    # Noda dan goresan tipis dibuat periodik agar sambungan tekstur halus.
    aus = np.zeros_like(x)
    for _ in range(14):
        cx, cy = rng.random(2)
        dx, dy = (x-cx+0.5)%1-0.5, (y-cy+0.5)%1-0.5
        aus += rng.uniform(0.025, 0.07)*np.exp(-(dx/0.045)**2-(dy/0.065)**2)
    for _ in range(10):
        cx, cy = rng.random(2)
        dx, dy = (x-cx+0.5)%1-0.5, (y-cy+0.5)%1-0.5
        aus += 0.055*np.exp(-(dx/0.035)**2-((dy-0.12*dx)/0.0015)**2)
    nilai = np.clip(1+serat-aus+rng.normal(0, 0.018, (n,n)), 0.78, 1.15)
    piksel = np.ones((n,n,4), dtype=np.float32)
    for c, warna in enumerate((0.62, 0.43, 0.25)):
        piksel[:,:,c] = np.clip(warna*nilai, 0, 1)
    img = bpy.data.images.new("Kraft_Serat", width=n, height=n, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(piksel.ravel())
    img.update()
    img.pack()
    kraft = material("MAT_Karton_Kraft", (0.31,0.17,0.075), 0.92)
    node = kraft.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    kraft.node_tree.links.new(node.outputs["Color"],
        kraft.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return {"kraft": kraft,
            "lipat": material("MAT_Lipatan_Karton", (0.16,0.077,0.031), 0.94),
            "lakban": material("MAT_Lakban_Krem_Tua", (0.42,0.29,0.14), 0.67)}


def mesh_baru(nama, verts, faces, mat, induk=None):
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    obj.parent = induk
    mesh.materials.append(mat)
    return obj


def uv_kotak(obj):
    uv = obj.data.uv_layers.new(name="UVMap")
    for p in obj.data.polygons:
        axis = max(range(3), key=lambda k: abs(p.normal[k]))
        for li in p.loop_indices:
            v = obj.data.vertices[obj.data.loops[li].vertex_index].co
            a,b = ((v.y,v.z) if axis == 0 else
                   (v.x,v.z) if axis == 1 else (v.x,v.y))
            uv.data[li].uv = (a/0.32+0.5, b/0.32+0.5)


def bevel(obj, lebar):
    mod = obj.modifiers.new("Bevel_Karton", "BEVEL")
    mod.width = lebar
    mod.segments = 2
    mod.limit_method = "ANGLE"


def profil_kotak(l, w, potong):
    # Delapan titik memberi sudut terpotong dengan ukuran berbeda.
    x,y = l/2,w/2
    a,b,c,d = potong
    return [(-x+a,-y),(x-b,-y),(x,-y+b),(x,y-c),
            (x-c,y),(-x+d,y),(-x,y-d),(-x,-y+a)]


def buat_badan(label, l, w, h, kondisi, mat, root, pos, sudut):
    # Ring bertingkat membentuk penyok lokal tanpa mengubah bidang tumpu.
    variasi = [0.010, 0.010, 0.009, 0.010]
    variasi[kondisi] = 0.026 if kondisi != 2 else 0.022
    ring = []
    ukuran_ring = []
    for z, inset, tekan in [(0,0,0), (h*0.40,-0.001,1),
                            (h*0.73,0.0015,0.7), (h-0.003,0.002,0.4)]:
        potong = [0.008+(v-0.008)*tekan for v in variasi]
        ll, ww = l-2*inset, w-2*inset
        ukuran_ring.append((z,ll,ww))
        ring.append([(x,y,z) for x,y in profil_kotak(ll,ww,potong)])
    verts = [v for r in ring for v in r]
    faces = [tuple(reversed(range(8))), tuple(range(24,32))]
    for k in range(3):
        for i in range(8):
            j = (i+1)%8
            faces.append((k*8+i,k*8+j,(k+1)*8+j,(k+1)*8+i))
    obj = mesh_baru("Kardus_"+label, verts, faces, mat["kraft"], root)
    obj.location = pos
    obj.rotation_euler.z = sudut
    uv_kotak(obj)
    bevel(obj, 0.0025)
    return obj, ukuran_ring


def prisma_flap(nama, l, w, cy, z, mat, induk):
    profil = [(x,y+cy) for x,y in profil_kotak(l,w,[0.007]*4)]
    n = len(profil)
    verts = [(x,y,zz) for zz in (z-0.003,z) for x,y in profil]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,j+n,i+n))
    obj = mesh_baru(nama, verts, faces, mat, induk)
    uv_kotak(obj)
    bevel(obj, 0.0008)
    return obj


def pita(nama, jalur, arah_lebar, lebar, mat, induk):
    # Pita melintasi permukaan dan membelok turun ke sisi.
    verts, faces = [], []
    for x,y,z in jalur:
        dx,dy = arah_lebar
        verts.extend([(x-dx*lebar/2,y-dy*lebar/2,z),
                      (x+dx*lebar/2,y+dy*lebar/2,z)])
    for i in range(len(jalur)-1):
        a=2*i
        faces.append((a,a+2,a+3,a+1))
    obj = mesh_baru(nama, verts, faces, mat, induk)
    uv_kotak(obj)
    mod = obj.modifiers.new("Tebal_Lakban", "SOLIDIFY")
    mod.thickness = 0.0005
    mod.offset = 0
    return obj


def ukuran_di_z(ring, z):
    for (z1,l1,w1),(z2,l2,w2) in zip(ring,ring[1:]):
        if z <= z2:
            t = max(0,(z-z1)/(z2-z1))
            return l1+(l2-l1)*t, w1+(w2-w1)*t
    return ring[-1][1:]


def detail_sisi(label, l, w, h, ring, induk, mat, ekstra):
    # Sambungan vertikal pada sisi depan mengikuti profil dinding.
    x = -0.31*l
    verts, faces = [], []
    for z in (0.003,h*0.40,h*0.73,h-0.004):
        _, ww = ukuran_di_z(ring,z)
        y = -ww/2-0.00035
        verts.extend([(x-0.0007,y,z),(x+0.0007,y,z)])
    for i in range(3):
        a=2*i
        faces.append((a,a+1,a+3,a+2))
    obj = mesh_baru("Sambungan_"+label, verts, faces, mat["lipat"], induk)
    uv_kotak(obj)
    if ekstra:
        # Bekas tekukan tipis pada panel tengah.
        verts, faces = [], []
        for i in range(9):
            t=i/8
            z=h*(0.53+0.11*t)
            _, ww = ukuran_di_z(ring,z)
            xx=l*(-0.19+0.57*t)
            y=-ww/2-0.0004
            lebar=0.0006*math.sin(math.pi*t)+0.00008
            verts.extend([(xx,y,z-lebar),(xx,y,z+lebar)])
        for i in range(8):
            a=2*i
            faces.append((a,a+2,a+3,a+1))
        obj = mesh_baru("Bekas_Lipatan_"+label, verts, faces, mat["lipat"], induk)
        uv_kotak(obj)


def buat_kardus(label, l, w, h, kondisi, pos, sudut, root, mat):
    induk, ring = buat_badan(label,l,w,h,kondisi,mat,root,pos,sudut)
    # Flap kiri dan kanan menutup bagian atas dengan celah tengah kecil.
    panjang = l-0.004
    lebar_flap = (w-0.004-0.0015)/2
    for i, s in enumerate((-1,1),1):
        prisma_flap("Flap_"+label+"_%02d"%i, panjang, lebar_flap,
                    s*(lebar_flap/2+0.00075), h, mat["kraft"], induk)
    # Lakban utama menutup sambungan flap dan turun di kedua ujung.
    jalur = []
    for z in (h*0.62,h*0.73,h-0.004):
        ll,_ = ukuran_di_z(ring,z)
        jalur.append((-ll/2-0.0005,0,z))
    jalur.extend([(-panjang/2,0,h+0.0003),(panjang/2,0,h+0.0003)])
    for z in (h-0.004,h*0.73,h*0.62):
        ll,_ = ukuran_di_z(ring,z)
        jalur.append((ll/2+0.0005,0,z))
    pita("Lakban_"+label, jalur, (0,1), 0.042, mat["lakban"], induk)
    if label == "Tengah":
        jalur = []
        for z in (h*0.53,h*0.73,h-0.004):
            _,ww=ukuran_di_z(ring,z)
            jalur.append((l*0.15,-ww/2-0.0005,z))
        jalur.extend([(l*0.15,-(w-0.004)/2,h+0.001),
                      (l*0.15,(w-0.004)/2,h+0.001)])
        _,ww=ukuran_di_z(ring,h*0.73)
        jalur.append((l*0.15,ww/2+0.0005,h*0.73))
        pita("Lakban_Tambahan_Tengah", jalur, (-1,0), 0.035, mat["lakban"], induk)
    detail_sisi(label,l,w,h,ring,induk,mat,label=="Tengah")
    return induk


def ekspor():
    folder = os.path.join(folder_proyek(), "assets", "models")
    os.makedirs(folder, exist_ok=True)
    jalur = os.path.abspath(os.path.join(folder, "kardus_bertumpuk.glb"))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in KOLEKSI.all_objects:
        obj.select_set(True)
    hasil = bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur, export_format="GLB",
        export_apply=True, export_yup=True, export_materials="EXPORT",
        export_image_format="AUTO", use_selection=True)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: " + jalur)
    print("Ekspor berhasil:", jalur, "|", os.path.getsize(jalur), "byte")


def main():
    global KOLEKSI
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1
    KOLEKSI = bpy.data.collections.new("Kardus_Bertumpuk")
    bpy.context.scene.collection.children.link(KOLEKSI)
    root = bpy.data.objects.new("Kardus_Bertumpuk_Root", None)
    KOLEKSI.objects.link(root)
    mat = buat_material()
    h1,h2,h3 = 0.34,0.29,0.25
    buat_kardus("Bawah",0.64,0.43,h1,1,(0,0,0),0,root,mat)
    buat_kardus("Tengah",0.56,0.38,h2,3,(0.018,-0.012,h1+0.00055),
                math.radians(2),root,mat)
    buat_kardus("Atas",0.46,0.33,h3,0,(-0.010,0.008,h1+h2+0.0018),
                math.radians(-7),root,mat)
    bpy.context.view_layer.update()
    ekspor()


if __name__ == "__main__":
    main()
