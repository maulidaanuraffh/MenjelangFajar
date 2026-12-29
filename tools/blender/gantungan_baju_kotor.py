"""Gantungan baju kotor | Menjelang Fajar
Jalankan: blender -b -P tools/blender/gantungan_baju_kotor.py
Pembuat: Callista Rahma Putri (251511004)
Sumbu X sepanjang palang, Z ke atas. Satuan meter.
"""
import bpy
import math
import os
from pathlib import Path
from mathutils import Vector
import numpy as np

NAMA = "Gantungan_Baju_Kotor"
KOLEKSI = None
ROOT = None

def folder_proyek():
    kandidat = []
    if "__file__" in globals():
        kandidat.extend(Path(__file__).resolve().parents)
    kandidat.append(Path(r"D:\Coding\GitHub\MenjelangFajar-Baru"))
    for p in kandidat:
        if (p / "project.godot").is_file():
            return p
    raise RuntimeError("Root proyek dengan project.godot tidak ditemukan.")

def siapkan():
    global KOLEKSI, ROOT
    lama = bpy.data.collections.get(NAMA)
    if lama:
        for o in list(lama.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(lama)
    KOLEKSI = bpy.data.collections.new(NAMA)
    bpy.context.scene.collection.children.link(KOLEKSI)
    ROOT = bpy.data.objects.new("Gantungan_Root", None)
    KOLEKSI.objects.link(ROOT)
    ROOT.empty_display_size = 0.08

def masukkan(o, nama, mat=None):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    KOLEKSI.objects.link(o)
    o.name = nama
    o.parent = ROOT
    if mat:
        o.data.materials.append(mat)
    return o

def mesh_baru(nama, v, f, mat, uv=None, smooth=False):
    m = bpy.data.meshes.new(nama + "_Mesh")
    m.from_pydata(v, [], f)
    m.update()
    o = bpy.data.objects.new(nama, m)
    KOLEKSI.objects.link(o)
    o.parent = ROOT
    m.materials.append(mat)
    if uv:
        layer = m.uv_layers.new(name="UVMap")
        for poly in m.polygons:
            for li in poly.loop_indices:
                layer.data[li].uv = uv[m.loops[li].vertex_index]
    for p in m.polygons:
        p.use_smooth = smooth
    return o

def bahan(nama, warna, metallic=0, rough=0.8):
    m = bpy.data.materials.new(nama)
    m.diffuse_color = (*warna, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    return m

def kain(nama, warna, seed):
    # Tekstur noda dan anyaman disimpan sebagai PNG terkemas untuk glTF.
    n = 256
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n
    stain = np.zeros((n, n))
    for _ in range(18):
        cx, cy = rng.random(2)
        r = rng.uniform(0.025, 0.16)
        dx = np.minimum(abs(x-cx), 1-abs(x-cx))
        dy = np.minimum(abs(y-cy), 1-abs(y-cy))
        stain += rng.uniform(0.08, 0.24)*np.exp(-(dx*dx+dy*dy)/(r*r))
    weave = 0.035*np.sin(x*math.tau*96)*np.cos(y*math.tau*96)
    val = np.clip(0.98-stain+weave+rng.normal(0, .016, (n,n)), .48, 1.08)
    # Piksel gambar Blender memakai nilai sRGB untuk tekstur warna.
    rgb = np.power(np.array(warna), 1/2.2)[None,None,:] * val[:,:,None]
    pix = np.ones((n,n,4), dtype=np.float32)
    pix[:,:,:3] = np.clip(rgb, 0, 1)
    im = bpy.data.images.new(nama + "_Albedo", width=n, height=n, alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    m = bahan(nama, warna, rough=.94)
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.location = (-400, 160)
    nt.links.new(tex.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    return m

def tabung(nama, points, radius, mat, sisi=10):
    # Tabung sepanjang polyline, dengan penampang bundar.
    pts = [Vector(p) for p in points]
    v, f = [], []
    prev = None
    for i, p in enumerate(pts):
        t = (pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if prev is None:
            ref = Vector((0,1,0)) if abs(t.y)<.9 else Vector((1,0,0))
            u = t.cross(ref).normalized()
        else:
            u = (prev-t*prev.dot(t)).normalized()
        w = t.cross(u).normalized()
        prev = u
        for j in range(sisi):
            a = math.tau*j/sisi
            v.append(p+radius*(math.cos(a)*u+math.sin(a)*w))
        if i:
            for j in range(sisi):
                a=(i-1)*sisi+j
                b=(i-1)*sisi+(j+1)%sisi
                f.append((a,b,b+sisi,a+sisi))
    f.extend([tuple(reversed(range(sisi))),tuple((len(pts)-1)*sisi+j for j in range(sisi))])
    return mesh_baru(nama,v,f,mat,smooth=True)

def balok(nama, pos, dim, mat, bevel=.008):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o=bpy.context.object
    o.scale=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    masukkan(o,nama,mat)
    b=o.modifiers.new("Tepi_Lunak","BEVEL")
    b.width=bevel
    b.segments=2
    o.modifiers.new("Normal_Tertimbang","WEIGHTED_NORMAL")
    return o

def gantungan(x, y, mat, idx):
    z=1.48
    tabung("Hanger_%02d_Rangka"%idx, [(x-.19,y,z-.09),(x,y,z),(x+.19,y,z-.09),(x-.19,y,z-.09)], .004,mat)
    # Kait berada pada bidang YZ dan memeluk palang.
    p=[(x,y,z),(x,y,1.545)]
    for i in range(15):
        a=-math.pi/2+math.pi*1.65*i/14
        p.append((x,.026*math.cos(a),1.57+.026*math.sin(a)))
    tabung("Hanger_%02d_Kait"%idx,p,.004,mat)

def kain_atas(nama, x0, y0, mat, kaos=False, phase=0):
    # Dua lapis kain dengan lipatan kedalaman dan bukaan leher.
    rows=[(.87,.145),(.91,.15),(1.02,.143),(1.14,.148),
          (1.23,.151),(1.245,.225),(1.34,.235),(1.405,.20),(1.43,.15)]
    if kaos:
        rows=[(.90,.15),(.96,.152),(1.06,.146),(1.17,.15),
              (1.245,.151),(1.26,.215),(1.345,.225),(1.405,.195),(1.43,.15)]
    v=[]; uv=[]; f=[]; cols=16; nr=len(rows)
    for side in (-1,1):
        for i,(z,w) in enumerate(rows):
            for j in range(cols+1):
                u=j/cols
                xx=(2*u-1)*w
                fold=.013*math.sin(6*math.pi*u+phase+z*5)+.005*math.sin(13*math.pi*u-z*11)
                yy=y0+side*(.014+ .012*math.sin(math.pi*u))+fold
                zz=z+.009*math.sin(u*12+phase)*(1-i/(nr-1))
                if i>=nr-2:
                    zz-= (.045 if kaos else .03)*math.exp(-((u-.5)/.19)**2)*(i-nr+3)/2
                v.append((x0+xx,yy,zz)); uv.append((u,(z-.85)/.6))
    stride=cols+1; off=nr*stride
    for s in range(2):
        for i in range(nr-1):
            for j in range(cols):
                a=s*off+i*stride+j
                q=(a,a+1,a+1+stride,a+stride)
                f.append(q if s==0 else tuple(reversed(q)))
    # Sambungan samping dan bahu, sisakan kelim dan leher terbuka.
    for i in range(nr-1):
        for j in (0,cols):
            a=i*stride+j
            f.append((a,a+stride,a+stride+off,a+off))
    for j in list(range(0,5))+list(range(11,16)):
        a=(nr-1)*stride+j
        f.append((a,a+1,a+1+off,a+off))
    o=mesh_baru(nama,v,f,mat,uv,True)
    sol=o.modifiers.new("Ketebalan_Kain","SOLIDIFY"); sol.thickness=.0015
    return o

def celana(x,y,mat):
    # Pinggang dan dua kaki dibentuk dengan penampang kain berkerut.
    for label,cx,z0,z1,w0,w1 in [
        ("Pinggang",x,1.23,1.43,.15,.15),
        ("Kiri",x-.077,.53,1.25,.056,.075),
        ("Kanan",x+.077,.57,1.25,.054,.075)]:
        v=[];f=[];uv=[]; rings=9; seg=12
        for i in range(rings):
            t=i/(rings-1); z=z0+(z1-z0)*t
            w=w0+(w1-w0)*t
            shift=.012*math.sin(t*5+(1 if label=="Kiri" else 2))
            for j in range(seg+1):
                a=math.tau*j/seg
                r=1+.09*math.sin(a*3+t*8)
                v.append((cx+shift+w*math.cos(a)*r,y+.028*math.sin(a)*r,z+.005*math.cos(a*2)))
                uv.append((j/seg,t))
                if i and j:
                    k=i*(seg+1)+j
                    f.append((k-seg-2,k-seg-1,k,k-1))
        o=mesh_baru("Celana_"+label,v,f,mat,uv,True)
        sol=o.modifiers.new("Kain","SOLIDIFY");sol.thickness=.0015

def handuk(x,mat):
    v=[];f=[];uv=[]; cols=12
    path=[]
    # Dari ujung depan menuju puncak palang lalu turun di belakang.
    for i in range(10):
        t=i/9
        path.append((-.046-.025*(1-t),1.02+.55*t))
    for i in range(1,9):
        a=math.pi-math.pi*i/8
        path.append((.046*math.cos(a),1.57+.046*math.sin(a)))
    for i in range(1,8):
        t=i/7
        path.append((.046+.018*t,1.57-.38*t))
    for i,(y,z) in enumerate(path):
        for j in range(cols+1):
            u=j/cols
            v.append((x+(u-.5)*.31,y+.011*math.sin(u*math.tau*3+i*.18),
                      z+.008*math.sin(u*10)*(1 if i<4 else .3)))
            uv.append((u,i/(len(path)-1)))
            if i and j:
                k=i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    o=mesh_baru("Handuk_Kotor",v,f,mat,uv,True)
    sol=o.modifiers.new("Tebal_Handuk","SOLIDIFY");sol.thickness=.006

def buat():
    siapkan()
    besi=bahan("Besi_Hitam_Usang",(.038,.044,.038),.65,.68)
    kawat=bahan("Kawat_Kusam",(.16,.12,.075),.7,.62)
    coklat=kain("Kain_Coklat_Pudar",(.24,.13,.085),4)
    krem=kain("Kain_Krem_Kotor",(.42,.34,.23),8)
    hijau=kain("Kain_Hijau_Tua",(.07,.105,.075),12)
    abu=kain("Kain_Abu_Pudar",(.19,.19,.17),17)
    for x in (-.79,.79):
        balok("Kaki_Penyangga",(x,0,.025),(.09,.52,.05),besi)
        tabung("Tiang",[(x,0,.05),(x,0,1.57)],.022,besi)
        tabung("Penguat_Kaki",[(x,-.20,.05),(x,0,.32),(x,.20,.05)],.012,besi)
    tabung("Palang_Atas",[(-.82,0,1.57),(.82,0,1.57)],.022,besi,16)
    tabung("Palang_Bawah",[(-.79,0,.27),(.79,0,.27)],.014,besi)
    gantungan(-.57,-.055,kawat,1)
    gantungan(-.19,.055,kawat,2)
    gantungan(.20,0,kawat,3)
    kain_atas("Kemeja_Lengan_Pendek",-.57,-.055,coklat,False,1)
    kain_atas("Kaos_Lusuh",-.19,.055,krem,True,3)
    celana(.20,0,hijau)
    handuk(.58,abu)

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"gantungan_baju_kotor.glb")
    hasil=bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur,export_format="GLB",
        export_apply=True,export_materials="EXPORT",export_yup=True,
        use_selection=False,collection=KOLEKSI.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor GLB gagal: "+jalur)
    print("SUKSES:",jalur,"Ukuran:",os.path.getsize(jalur),"byte")

if __name__=="__main__":
    buat()
    ekspor()

