"""Kipas angin kampung | Menjelang Fajar
Blender 3.6+ | Depan = -Y, Z ke atas, satuan meter.
Pembuat: Callista Rahma Putri (251511004)
Jalankan dengan blender -b -P tools/blender/kipas_angin_kampung.py
"""
import bpy
import math
import os
from pathlib import Path
from mathutils import Vector
import numpy as np

NAMA = "Kipas_Angin_Kampung"
KOLEKSI = ROOT = HEAD = None
TAU = math.tau

def folder_proyek():
    kandidat = []
    if "__file__" in globals():
        kandidat.extend(Path(__file__).resolve().parents)
    kandidat.append(Path(r"D:\Coding\GitHub\MenjelangFajar-Baru"))
    for p in kandidat:
        if (p / "project.godot").is_file():
            return p
    raise RuntimeError("Root proyek Godot tidak ditemukan.")

def siapkan():
    global KOLEKSI, ROOT, HEAD
    lama = bpy.data.collections.get(NAMA)
    if lama:
        for o in list(lama.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(lama)
    KOLEKSI = bpy.data.collections.new(NAMA)
    bpy.context.scene.collection.children.link(KOLEKSI)
    ROOT = bpy.data.objects.new("Kipas_Root", None)
    KOLEKSI.objects.link(ROOT)
    ROOT.empty_display_size = .08
    HEAD = bpy.data.objects.new("Kipas_Kepala_Poros", None)
    KOLEKSI.objects.link(HEAD)
    HEAD.parent = ROOT
    HEAD.location = (0, 0, .915)
    HEAD.rotation_euler.x = math.radians(-9)
    HEAD.empty_display_size = .035

def material(nama, warna, metal, rough, seed):
    # Albedo bertekstur halus dan terkemas, kompatibel dengan glTF.
    n = 256
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n
    noise = rng.normal(0, .012, (n, n))
    for freq, amp in [(1,.035),(2,.027),(4,.018),(8,.009),(19,.006)]:
        for _ in range(3):
            k, l = rng.integers(-freq, freq+1, 2)
            if k == 0 and l == 0:
                k = freq
            noise += amp/3 * np.sin(TAU*(k*x+l*y)+rng.uniform(0,TAU))
    for _ in range(15):
        cx, cy = rng.random(2)
        dx = np.minimum(abs(x-cx),1-abs(x-cx))
        dy = np.minimum(abs(y-cy),1-abs(y-cy))
        noise -= rng.uniform(.015,.065)*np.exp(-(dx*dx+dy*dy)/rng.uniform(.0002,.004))
    rgb = np.clip(np.power(np.array(warna),1/2.2)[None,None,:]*(1+noise[:,:,None]),0,1)
    pix = np.ones((n,n,4), dtype=np.float32)
    pix[:,:,:3] = rgb
    im = bpy.data.images.new(nama+"_Albedo",width=n,height=n,alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    m = bpy.data.materials.new(nama)
    m.diffuse_color = (*warna,1)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.location = (-350,160)
    nt.links.new(tex.outputs["Color"],p.inputs["Base Color"])
    return m

def mesh(nama, verts, faces, mat, parent=None, smooth=False):
    m = bpy.data.meshes.new(nama+"_Mesh")
    m.from_pydata(verts,[],faces)
    m.update()
    o = bpy.data.objects.new(nama,m)
    KOLEKSI.objects.link(o)
    o.parent = parent if parent is not None else ROOT
    m.materials.append(mat)
    uv = m.uv_layers.new(name="UVMap")
    # Proyeksi per muka menjaga skala tekstur seragam pada bagian kecil.
    for p in m.polygons:
        p.use_smooth = smooth
        axis = max(range(3), key=lambda a: abs(p.normal[a]))
        axes = [(1,2),(0,2),(0,1)][axis]
        for li in p.loop_indices:
            v = m.vertices[m.loops[li].vertex_index].co
            uv.data[li].uv = (v[axes[0]]*4, v[axes[1]]*4)
    return o

def bevel(o, width):
    b = o.modifiers.new("Tepi_Lunak","BEVEL")
    b.width = width
    b.segments = 2
    o.modifiers.new("Normal_Tertimbang","WEIGHTED_NORMAL")
    return o

def kotak(nama, pos, ukuran, mat, parent=None, tepi=.003):
    x,y,z = (q/2 for q in ukuran)
    v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
       (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
    o=mesh(nama,v,f,mat,parent)
    o.location=pos
    return bevel(o,tepi) if tepi else o

def tabung_data(points, r, sisi=8, tutup=True):
    pts=[Vector(p) for p in points]
    v=[]; f=[]; prev=None
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if prev is None:
            ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0))
            u=t.cross(ref).normalized()
        else:
            u=(prev-t*prev.dot(t)).normalized()
        w=t.cross(u).normalized()
        prev=u
        for j in range(sisi):
            a=TAU*j/sisi
            v.append(tuple(p+r*(math.cos(a)*u+math.sin(a)*w)))
        if i:
            for j in range(sisi):
                a=(i-1)*sisi+j
                b=(i-1)*sisi+(j+1)%sisi
                f.append((a,b,b+sisi,a+sisi))
    if tutup:
        f.append(tuple(reversed(range(sisi))))
        f.append(tuple((len(pts)-1)*sisi+j for j in range(sisi)))
    return v,f

def tabung(nama, pts, r, mat, parent=None, sisi=10):
    v,f=tabung_data(pts,r,sisi)
    return mesh(nama,v,f,mat,parent,True)

def gabung_kawat(nama, paths, r, mat):
    v=[]; f=[]
    for pts in paths:
        vv,ff=tabung_data(pts,r,6,False)
        off=len(v)
        v.extend(vv)
        f.extend(tuple(i+off for i in face) for face in ff)
    return mesh(nama,v,f,mat,HEAD,True)

def putar(nama, profil, mat, parent=None, skala_y=1, sumbu="Z", seg=48):
    # Profil (radius, tinggi) diputar menjadi alas atau casing.
    v=[];f=[]
    for r,h in profil:
        for j in range(seg):
            a=TAU*j/seg
            if sumbu=="Z":
                v.append((r*math.cos(a),skala_y*r*math.sin(a),h))
            else:
                v.append((r*math.cos(a),h,r*math.sin(a)))
    for i in range(len(profil)-1):
        for j in range(seg):
            a=i*seg+j; b=i*seg+(j+1)%seg
            q=(a,b,b+seg,a+seg)
            f.append(q if sumbu=="Z" else tuple(reversed(q)))
    f.append(tuple(reversed(range(seg))) if sumbu=="Z" else tuple(range(seg)))
    last=(len(profil)-1)*seg
    f.append(tuple(last+j for j in range(seg)) if sumbu=="Z" else tuple(last+j for j in reversed(range(seg))))
    return mesh(nama,v,f,mat,parent,True)

def ring(r,y,n=64):
    return [(r*math.cos(TAU*j/n),y,r*math.sin(TAU*j/n)) for j in range(n+1)]

def halus(points, steps=7):
    p=[Vector(x) for x in points]
    q=[p[0]]+p+[p[-1]]
    out=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for j in range(steps):
            t=j/steps
            out.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)))
    return out+[tuple(p[-1])]

def bilah(mat):
    for k in range(3):
        v=[];f=[]
        for i in range(9):
            t=i/8
            r=.034+.139*t
            angle=TAU*k/3+.78*t
            width=.22+.41*math.sin(math.pi*t*.83)
            for j in range(5):
                u=j/4
                a=angle+(u-.5)*width*2
                rr=r*(1-.055*(2*u-1)**2*t)
                y=-.032+.026*(u-.5)*t+.008*math.sin(math.pi*u)
                v.append((rr*math.cos(a),y,rr*math.sin(a)))
                if i and j:
                    b=i*5+j
                    f.append((b-6,b-5,b,b-1))
        o=mesh("Bilah_%02d"%(k+1),v,f,mat,HEAD,True)
        sol=o.modifiers.new("Tebal_Bilah","SOLIDIFY")
        sol.thickness=.003
        bevel(o,.001)

def buat():
    siapkan()
    besi=material("Kawat_Besi_Kusam",(.105,.105,.09),.72,.72,1)
    karat=material("Baut_Bronze_Tua",(.17,.105,.052),.65,.74,2)
    putih=material("Tiang_Gading_Tua",(.57,.48,.31),.38,.73,3)
    krem=material("Casing_Krem_Pudar",(.51,.43,.28),.05,.81,4)
    bilahmat=material("Bilah_Abu_Krem",(.39,.36,.25),.10,.76,5)
    hitam=material("Alas_Arang",(.042,.043,.038),.24,.79,6)
    kabel=material("Karet_Hitam",(.016,.017,.015),.0,.86,7)
    aksen=material("Tombol_Gelap",(.075,.064,.046),.08,.75,8)
    putar("Alas_Oval",[(.205,.004),(.222,.012),(.226,.025),(.22,.044),
        (.19,.059),(.125,.077),(.071,.084),(.048,.095)],hitam,skala_y=.83)
    putar("Cincin_Kaki",[(.05,.082),(.052,.092),(.05,.105),(.032,.112)],putih)
    putar("Tiang_Bawah",[(.026,.10),(.024,.13),(.023,.58),(.025,.62)],putih)
    putar("Kunci_Teleskopik",[(.027,.59),(.032,.598),(.032,.63),(.024,.638)],aksen)
    putar("Tiang_Atas",[(.016,.63),(.016,.86),(.019,.875)],besi)
    tabung("Leher_Kepala",halus([(0,0,.85),(0,.028,.87),(0,.057,.91)]),.022,putih)
    tabung("Engsel_Kepala",[(-.029,.049,.904),(.029,.049,.904)],.019,besi)
    kotak("Panel_Kecepatan",(0,-.084,.079),(.121,.086,.029),aksen)
    for i in range(3):
        kotak("Tombol_Kecepatan_%d"%(i+1),((i-1)*.034,-.095,.101),(.025,.038,.019),krem,tepi=.004)
    # Motor dan poros berada di ruang lokal kepala yang sedikit menengadah.
    putar("Casing_Motor",[(.043,.012),(.064,.025),(.069,.062),(.064,.123),
          (.047,.151),(.025,.158)],krem,HEAD,sumbu="Y",seg=32)
    putar("Tutup_Motor",[(.028,.15),(.027,.16),(.02,.166)],aksen,HEAD,sumbu="Y",seg=24)
    tabung("Kenop_Osilasi",[(0,.095,.051),(0,.095,.083)],.009,aksen,HEAD)
    tabung("Poros",[(0,.038,0),(0,-.063,0)],.012,besi,HEAD)
    putar("Hub_Baling",[(.027,-.068),(.035,-.061),(.038,-.042),(.027,-.025)],krem,HEAD,sumbu="Y",seg=32)
    bilah(bilahmat)
    paths=[]
    # Lingkaran depan dan belakang serta kawat radial membentuk sangkar cembung.
    for r in [.048,.081,.115,.149,.182,.194]:
        y=-.079+.050*(r/.194)**1.8
        paths.append(ring(r,y))
    for r in [.068,.102,.137,.17,.194]:
        y=.049-.059*(r/.194)**1.7
        paths.append(ring(r,y))
    for j in range(24):
        a=TAU*j/24
        for depan in (True,False):
            pts=[]
            for i in range(9):
                r=(.024 if depan else .047)+(.194-(.024 if depan else .047))*i/8
                y=(-.079+.050*(r/.194)**1.8) if depan else (.049-.059*(r/.194)**1.7)
                pts.append((r*math.cos(a),y,r*math.sin(a)))
            paths.append(pts)
    for j in range(12):
        a=TAU*j/12
        paths.append([(.194*math.cos(a),-.029,.194*math.sin(a)),
                      (.194*math.cos(a),-.010,.194*math.sin(a))])
    gabung_kawat("Pelindung_Kawat",paths,.0017,besi)
    putar("Lencana_Depan",[(.022,-.086),(.027,-.083),(.027,-.077)],aksen,HEAD,sumbu="Y",seg=24)
    for j in range(4):
        a=TAU*j/4
        x=.194*math.cos(a); z=.194*math.sin(a)
        tabung("Baut_Pelindung_%d"%j,[(x,-.032,z),(x,-.007,z)],.004,karat,HEAD,8)
    # Kabel mengikuti gerak kepala lalu turun dengan sedikit kelonggaran.
    tabung("Kabel_Listrik",halus([(0,.143,.932),(.018,.167,.88),(.038,.09,.81),
        (.035,.035,.64),(.032,.029,.39),(.048,.055,.18),(.09,.13,.058),
        (.16,.18,.016),(.23,.19,.012)]),.004,kabel)
    kotak("Steker",(.24,.19,.014),(.031,.023,.021),kabel)
    for y in [.184,.196]:
        tabung("Pin_Steker",[(.252,y,.014),(.273,y,.014)],.0025,besi)

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"kipas_angin_kampung.glb")
    hasil=bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur,export_format="GLB",
        export_apply=True,export_materials="EXPORT",export_yup=True,
        use_selection=False,collection=KOLEKSI.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("SUKSES:",jalur,"Ukuran:",os.path.getsize(jalur),"byte")

if __name__=="__main__":
    buat()
    ekspor()
