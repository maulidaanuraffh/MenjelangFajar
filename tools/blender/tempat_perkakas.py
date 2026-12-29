"""
Tempat Perkakas · Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | Tutup terbuka pada pose awal, pivot di engsel belakang.
Jalankan: blender --background --python tools/blender/tempat_perkakas.py
Output: assets/models/tempat_perkakas.glb
"""

import math
import os
import random

import bpy
from mathutils import Vector

TAU = math.tau
KOLEKSI = None
MAT = {}
PIVOT = Vector((0, 0.126, 0.17))


def folder_proyek():
    sumber = [globals().get("__file__")]
    sumber.extend(bpy.path.abspath(t.filepath) for t in bpy.data.texts
                  if t.filepath and os.path.basename(t.filepath).lower() == "tempat_perkakas.py")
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
    raise RuntimeError("Root proyek tidak ditemukan.")


def bersihkan_adegan():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    lama = bpy.data.collections.get("Tempat_Perkakas")
    if lama:
        bpy.data.collections.remove(lama)


def material(nama, warna, kasar, metal=0):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.diffuse_color = (*warna, 1)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Metallic"].default_value = metal
    return m


def buat_material():
    return {
        "cat": material("MAT_Besi_Hijau_Tua", (0.045,0.085,0.057), 0.72, 0.48),
        "dalam": material("MAT_Interior_Besi", (0.035,0.055,0.042), 0.79, 0.45),
        "baja": material("MAT_Baja_Kusam", (0.25,0.27,0.25), 0.48, 0.82),
        "gelap": material("MAT_Besi_Gelap", (0.064,0.068,0.062), 0.57, 0.76),
        "kayu": material("MAT_Gagang_Kayu_Tua", (0.19,0.083,0.032), 0.78),
        "karat": material("MAT_Karat_Tipis", (0.19,0.072,0.025), 0.94, 0.18),
        "aus": material("MAT_Cat_Aus", (0.14,0.15,0.12), 0.74, 0.60),
    }


# Satu penampung geometri untuk menyusun bagian setiap perkakas.
class Bentuk:
    def __init__(self):
        self.v = []
        self.f = []
        self.m = []

    def tambah(self, verts, faces, mat):
        awal = len(self.v)
        self.v.extend(tuple(v) for v in verts)
        self.f.extend(tuple(awal+i for i in f) for f in faces)
        self.m.extend([mat]*len(faces))

    def balok(self, pusat, ukuran, mat):
        x,y,z = pusat
        a,b,c = (n/2 for n in ukuran)
        v = [(x+u*a,y+w*b,z+t*c) for t in (-1,1)
             for u,w in ((-1,-1),(1,-1),(1,1),(-1,1))]
        f = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.tambah(v,f,mat)

    def pelat(self, xy, z1, z2, mat):
        n = len(xy)
        # Pastikan arah profil berlawanan arah jarum jam.
        luas = sum(xy[i][0]*xy[(i+1)%n][1]-xy[(i+1)%n][0]*xy[i][1] for i in range(n))
        if luas < 0:
            xy = list(reversed(xy))
        v = [(x,y,z) for z in (z1,z2) for x,y in xy]
        f = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        f.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.tambah(v,f,mat)

    def batang(self, a, b, r1, r2, mat, sisi=12):
        a,b = Vector(a),Vector(b)
        t = (b-a).normalized()
        acuan = Vector((0,0,1)) if abs(t.z)<0.9 else Vector((0,1,0))
        u = t.cross(acuan).normalized()
        v = t.cross(u).normalized()
        verts = [p+r*(u*math.cos(TAU*i/sisi)+v*math.sin(TAU*i/sisi))
                 for p,r in ((a,r1),(b,r2)) for i in range(sisi)]
        faces = [tuple(reversed(range(sisi))),tuple(range(sisi,2*sisi))]
        faces.extend((i,(i+1)%sisi,(i+1)%sisi+sisi,i+sisi) for i in range(sisi))
        self.tambah(verts,faces,mat)

    def objek(self, nama, induk=None, lokasi=(0,0,0), putar=0, bevel=0.0007, offset=None):
        mesh = bpy.data.meshes.new(nama+"_Mesh")
        verts = self.v if offset is None else [Vector(v)-Vector(offset) for v in self.v]
        mesh.from_pydata(verts, [], self.f)
        mesh.update()
        obj = bpy.data.objects.new(nama, mesh)
        KOLEKSI.objects.link(obj)
        obj.parent = induk
        obj.location = lokasi
        daftar = list(dict.fromkeys(self.m))
        for k in daftar:
            mesh.materials.append(MAT[k])
        indeks = {k:i for i,k in enumerate(daftar)}
        for p,k in zip(mesh.polygons,self.m):
            p.material_index = indeks[k]
        obj.rotation_euler.z = putar
        if bevel:
            mod = obj.modifiers.new("Bevel_Tepi", "BEVEL")
            mod.width = bevel
            mod.segments = 2
            mod.limit_method = "ANGLE"
        return obj


def buat_badan(root):
    b = Bentuk()
    b.balok((0,0,0.004),(0.56,0.26,0.008),"cat")
    for y in (-0.126,0.126):
        b.balok((0,y,0.089),(0.56,0.008,0.162),"cat")
    for x in (-0.276,0.276):
        b.balok((x,0,0.089),(0.008,0.244,0.162),"cat")
    body = b.objek("Toolbox_Main_Body", root, bevel=0.003)
    # Sekat tipis menyisakan ruang untuk perkakas.
    b = Bentuk()
    for x in (-0.091,0.091):
        b.balok((x,0,0.026),(0.003,0.242,0.036),"dalam")
    b.balok((0,0,0.024),(0.544,0.003,0.032),"dalam")
    b.objek("Toolbox_Compartments",body,bevel=0.0006)
    # Pelat sisi dan dudukan pengunci.
    b = Bentuk()
    for x in (-0.281,0.281):
        b.balok((x,0,0.086),(0.003,0.085,0.050),"gelap")
        for y in (-0.032,0.032):
            b.batang((x-0.002,y,0.086),(x+0.002,y,0.086),0.003,0.003,"baja",10)
    for x in (-0.18,0.18):
        b.balok((x,-0.131,0.151),(0.038,0.005,0.037),"gelap")
        b.balok((x,-0.136,0.145),(0.023,0.006,0.020),"baja")
    b.objek("Toolbox_Side_Plates_Front_Locks",body,bevel=0.0015)
    b = Bentuk()
    for x in (-0.18,0.18):
        b.batang((x-0.025,0.126,0.17),(x+0.025,0.126,0.17),0.009,0.009,"gelap")
    b.objek("Toolbox_Hinges",body,bevel=0.0008)
    return body


def buat_tutup(body):
    b = Bentuk()
    b.balok((0,0,0.218),(0.570,0.270,0.008),"cat")
    for y in (-0.132,0.132):
        b.balok((0,y,0.192),(0.570,0.006,0.044),"cat")
    for x in (-0.282,0.282):
        b.balok((x,0,0.192),(0.006,0.258,0.044),"cat")
    # Mesh tutup berporos pada garis engsel.
    lid = b.objek("Toolbox_Lid",body,tuple(PIVOT),bevel=0.0025,offset=PIVOT)
    b = Bentuk()
    for x in (-0.075,0.075):
        b.balok((x,0,0.224),(0.031,0.036,0.007),"gelap")
        b.batang((x,0,0.225),(x,0,0.265),0.008,0.008,"gelap")
    b.batang((-0.075,0,0.265),(0.075,0,0.265),0.009,0.009,"gelap")
    b.objek("Toolbox_Handle",lid,bevel=0.001,offset=PIVOT)
    b = Bentuk()
    for x in (-0.18,0.18):
        b.balok((x,-0.136,0.183),(0.027,0.006,0.026),"gelap")
    b.objek("Toolbox_Lid_Lock_Tabs",lid,bevel=0.001,offset=PIVOT)
    # Cat terkelupas kecil pada tutup, ikut bergerak bersama tutup.
    b = Bentuk()
    rng = random.Random(7)
    for i in range(16):
        x,y = rng.uniform(-0.265,0.265),rng.uniform(-0.12,0.12)
        r = rng.uniform(0.0015,0.005)
        xy = [(x+r*math.cos(TAU*j/5),y+r*0.34*math.sin(TAU*j/5)) for j in range(5)]
        b.pelat(xy,0.22203,0.22212,"karat" if i%3 else "aus")
    b.objek("Toolbox_Lid_Wear",lid,bevel=0,offset=PIVOT)
    lid.rotation_euler.x = math.radians(-105)
    lid["sudut_terbuka_derajat"] = -105
    return lid


def gagang_kayu(b, a, akhir, radius=0.009):
    a, akhir = Vector(a),Vector(akhir)
    d = akhir-a
    profil = [(0,0.60),(0.12,0.92),(0.50,1.0),(0.87,0.90),(1,0.57)]
    for (t,r),(u,s) in zip(profil,profil[1:]):
        b.batang(a+d*t,a+d*u,radius*r,radius*s,"kayu")


def letak(b,nama,xy,angle=0):
    return b.objek(nama, lokasi=(xy[0],xy[1],0), putar=angle)


def buat_palu():
    b = Bentuk()
    gagang_kayu(b,(-0.070,0,0.020),(0.044,0,0.020),0.009)
    b.balok((0.045,0,0.020),(0.029,0.062,0.023),"baja")
    b.balok((0.045,-0.034,0.020),(0.034,0.012,0.027),"gelap")
    b.batang((0.045,0.026,0.020),(0.045,0.040,0.020),0.012,0.010,"baja")
    return letak(b,"Perkakas_Palu",(-0.18,-0.057),0.02)


def buat_tang():
    b = Bentuk()
    for s in (-1,1):
        b.batang((-0.072,s*0.022,0.020),(-0.020,s*0.008,0.020),0.007,0.005,"kayu")
        b.batang((-0.022,s*0.008,0.020),(0.006,0,0.020),0.005,0.006,"baja")
        b.pelat([(0.002,-s*0.003),(0.022,s*0.018),(0.057,s*0.016),
                 (0.057,s*0.006),(0.025,s*0.005),(0.010,s*0.007)],0.013,0.027,"baja")
    b.batang((0,0,0.012),(0,0,0.029),0.006,0.006,"gelap")
    return letak(b,"Perkakas_Tang_Kombinasi",(0,-0.057),-0.04)


def buat_obeng(jenis, y):
    b = Bentuk()
    gagang_kayu(b,(-0.075,0,0.018),(-0.018,0,0.018),0.009)
    b.batang((-0.018,0,0.018),(-0.010,0,0.018),0.006,0.006,"gelap")
    b.batang((-0.010,0,0.018),(0.061,0,0.018),0.0032,0.0027,"baja")
    if jenis == "Plus":
        b.balok((0.067,0,0.018),(0.013,0.004,0.0024),"baja")
        b.balok((0.067,0,0.018),(0.013,0.0024,0.004),"baja")
    else:
        b.balok((0.067,0,0.018),(0.013,0.007,0.0022),"baja")
    return letak(b,"Perkakas_Obeng_"+jenis,(-0.18,y))


def buat_kunci_pas():
    b = Bentuk()
    b.balok((-0.006,0,0.017),(0.090,0.014,0.009),"baja")
    # Rahang terbuka di kedua ujung.
    for x,s in ((-0.052,-1),(0.042,1)):
        xy = [(x+s*u,v) for u,v in
              [(-0.009,-0.009),(0.002,-0.019),(0.023,-0.018),
               (0.025,-0.010),(0.009,-0.008),(0.009,0.008),
               (0.025,0.010),(0.020,0.019),(0.002,0.019),(-0.009,0.009)]]
        b.pelat(xy,0.011,0.024,"baja")
    return letak(b,"Perkakas_Kunci_Pas",(0,0.057),0.025)


def buat_kunci_inggris():
    b = Bentuk()
    b.balok((-0.027,0,0.018),(0.093,0.016,0.012),"baja")
    b.pelat([(0.007,-0.009),(0.022,-0.021),(0.059,-0.019),
             (0.065,-0.010),(0.038,-0.006),(0.033,0.006),
             (0.016,0.012)],0.011,0.025,"baja")
    b.pelat([(0.020,0.007),(0.035,0.025),(0.061,0.023),
             (0.061,0.014),(0.040,0.012),(0.033,0.002)],0.012,0.024,"baja")
    b.batang((0.014,0.002,0.024),(0.032,0.002,0.024),0.004,0.004,"gelap",10)
    return letak(b,"Perkakas_Kunci_Inggris",(0.18,0.057),-0.04)


def buat_gergaji():
    b = Bentuk()
    # Bilah dengan gigi kecil di sisi bawah.
    xy = [(-0.029,0.018),(0.074,0.010),(0.075,-0.009)]
    for i in range(12,-1,-1):
        x = -0.025 + i*0.0075
        xy.extend([(x+0.004,-0.014),(x,-0.018)])
    xy.append((-0.029,-0.010))
    b.pelat(xy,0.015,0.017,"baja")
    # Gagang berlubang melalui tiga bagian kayu.
    b.balok((-0.067,0,0.017),(0.011,0.052,0.014),"kayu")
    for y in (-0.022,0.022):
        b.balok((-0.047,y,0.017),(0.040,0.010,0.014),"kayu")
    return letak(b,"Perkakas_Gergaji",(0.18,-0.057),0.015)


def buat_paku_baut():
    b = Bentuk()
    for i in range(5):
        x = 0.115+i*0.026
        y = -0.108 + 0.001*(i%2)
        b.batang((x,y,0.012),(x+0.017,y+0.002,0.012),0.0007,0.0014,"baja",8)
        b.batang((x+0.016,y+0.002,0.012),(x+0.018,y+0.002,0.012),
                 0.003,0.003,"gelap",10)
    for i in range(3):
        x = -0.25+i*0.020
        y = -0.108
        b.batang((x,y,0.014),(x+0.012,y,0.014),0.002,0.002,"baja",8)
        b.batang((x+0.010,y,0.014),(x+0.015,y,0.014),0.0045,0.0045,"gelap",6)
    b.objek("Perkakas_Paku_Baut",bevel=0.0002)


def ekspor():
    folder = os.path.join(folder_proyek(),"assets","models")
    os.makedirs(folder,exist_ok=True)
    jalur = os.path.abspath(os.path.join(folder,"tempat_perkakas.glb"))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in KOLEKSI.all_objects:
        obj.select_set(True)
    hasil = bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur,export_format="GLB",export_apply=True,
        export_yup=True,export_materials="EXPORT",use_selection=True)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("Ekspor berhasil:",jalur,"|",os.path.getsize(jalur),"byte")


def main():
    global KOLEKSI, MAT
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.scene.unit_settings.scale_length=1
    KOLEKSI=bpy.data.collections.new("Tempat_Perkakas")
    bpy.context.scene.collection.children.link(KOLEKSI)
    root=bpy.data.objects.new("Tempat_Perkakas_Root",None)
    KOLEKSI.objects.link(root)
    MAT=buat_material()
    body=buat_badan(root)
    buat_tutup(body)
    # Perkakas berada di ruang masing-masing, pada dasar kotak.
    tools = [buat_palu(),buat_tang(),buat_kunci_pas(),buat_kunci_inggris(),buat_gergaji()]
    tools.extend([buat_obeng("Plus",0.033),buat_obeng("Minus",0.077)])
    for obj in tools:
        obj.parent = body
    buat_paku_baut()
    bpy.data.objects["Perkakas_Paku_Baut"].parent=body
    bpy.context.view_layer.update()
    ekspor()


if __name__ == "__main__":
    main()
