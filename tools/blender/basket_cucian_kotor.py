"""Basket cucian kotor | Menjelang Fajar
Blender 3.6+ | Satuan meter, depan -Y, dasar Z=0.
Pembuat: Callista Rahma Putri (251511004)
Jalankan: blender -b -P tools/blender/basket_cucian_kotor.py
"""
import bpy
import math
import os
from pathlib import Path
from mathutils import Vector
import numpy as np

TAU=math.tau
COL=None
ROOT=None

def folder_proyek():
    kandidat=list(Path(__file__).resolve().parents) if "__file__" in globals() else []
    kandidat.append(Path(r"D:\Coding\GitHub\MenjelangFajar-Baru"))
    for p in kandidat:
        if (p/"project.godot").is_file():
            return p
    raise RuntimeError("Root proyek dengan project.godot tidak ditemukan.")

def siapkan():
    global COL, ROOT
    lama=bpy.data.collections.get("Basket_Cucian_Kotor")
    if lama:
        for o in list(lama.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(lama)
    COL=bpy.data.collections.new("Basket_Cucian_Kotor")
    bpy.context.scene.collection.children.link(COL)
    ROOT=bpy.data.objects.new("Basket_Root",None)
    COL.objects.link(ROOT)
    ROOT.empty_display_size=.06

def bahan(nama,warna,rough,seed,kain=False):
    # Albedo PNG terkemas: noda lembut, serat kain, dan bintik pemakaian.
    n=256
    rng=np.random.default_rng(seed)
    y,x=np.mgrid[0:n,0:n]/n
    noise=rng.normal(0,.014,(n,n))
    for freq,amp in [(1,.034),(2,.028),(5,.016),(13,.008)]:
        for _ in range(4):
            a,b=rng.integers(-freq,freq+1,2)
            noise+=amp/4*np.sin(TAU*(a*x+b*y)+rng.uniform(0,TAU))
    for _ in range(22):
        cx,cy=rng.random(2)
        dx=np.minimum(abs(x-cx),1-abs(x-cx))
        dy=np.minimum(abs(y-cy),1-abs(y-cy))
        noise-=rng.uniform(.025,.13)*np.exp(-(dx*dx+dy*dy)/rng.uniform(.0003,.006))
    if kain:
        noise+=.024*np.sin(TAU*x*96)*np.cos(TAU*y*96)
    rgb=np.clip(np.power(np.array(warna),1/2.2)[None,None,:]*(1+noise[:,:,None]),0,1)
    pix=np.ones((n,n,4),dtype=np.float32)
    pix[:,:,:3]=rgb
    im=bpy.data.images.new(nama+"_Albedo",width=n,height=n,alpha=True)
    im.colorspace_settings.name="sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    m=bpy.data.materials.new(nama)
    m.diffuse_color=(*warna,1)
    m.use_nodes=True
    nt=m.node_tree
    p=nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value=rough
    tex=nt.nodes.new("ShaderNodeTexImage")
    tex.image=im
    tex.location=(-400,120)
    nt.links.new(tex.outputs["Color"],p.inputs["Base Color"])
    return m

def mesh(nama,v,f,mat,smooth=False,uv=None):
    m=bpy.data.meshes.new(nama+"_Mesh")
    m.from_pydata(v,[],f)
    m.update()
    o=bpy.data.objects.new(nama,m)
    COL.objects.link(o)
    o.parent=ROOT
    m.materials.append(mat)
    layer=m.uv_layers.new(name="UVMap")
    for p in m.polygons:
        p.use_smooth=smooth
        axis=max(range(3),key=lambda a:abs(p.normal[a]))
        axes=[(1,2),(0,2),(0,1)][axis]
        for li in p.loop_indices:
            idx=m.loops[li].vertex_index
            co=m.vertices[idx].co
            layer.data[li].uv=uv[idx] if uv else (co[axes[0]]*5,co[axes[1]]*5)
    return o

def tepi(o,ukuran):
    mod=o.modifiers.new("Tepi_Lunak","BEVEL")
    mod.width=ukuran
    mod.segments=2
    o.modifiers.new("Normal_Tertimbang","WEIGHTED_NORMAL")

def pipa(nama,pts,r,mat,sisi=8):
    pts=[Vector(p) for p in pts]
    v=[];f=[];prev=None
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
                a=(i-1)*sisi+j; b=(i-1)*sisi+(j+1)%sisi
                f.append((a,b,b+sisi,a+sisi))
    f.extend([tuple(reversed(range(sisi))),tuple((len(pts)-1)*sisi+j for j in range(sisi))])
    return mesh(nama,v,f,mat,True)

# Keliling persegi membulat disampel menurut panjang busur.
def keliling():
    t=np.linspace(0,TAU,4097)
    c=np.cos(t);s=np.sin(t)
    x=.29*np.sign(c)*np.abs(c)**.53
    y=.215*np.sign(s)*np.abs(s)**.53
    d=np.concatenate(([0],np.cumsum(np.sqrt(np.diff(x)**2+np.diff(y)**2))))
    return x,y,d/d[-1]

CX,CY,CD=keliling()
def titik(u,z):
    u=u%1
    x=float(np.interp(u,CD,CX)); y=float(np.interp(u,CD,CY))
    k=.82+.18*max(0,min(1,(z-.024)/.35))
    return (x*k,y*k,z)

def gelang(nama,profil,mat,n=128):
    v=[];f=[]
    for z,k in profil:
        for j in range(n):
            x,y,_=titik(j/n,.374)
            v.append((x*k,y*k,z))
    for i in range(len(profil)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            f.append((a,b,b+n,a+n))
    o=mesh(nama,v,f,mat,True)
    tepi(o,.0012)
    return o

def keranjang(plastik,bibir):
    # Setiap sel memiliki lubang nyata. Batas sel dilas melalui indeks bersama.
    v=[];f=[];lookup={}
    def vert(co):
        key=tuple(round(c,7) for c in co)
        if key not in lookup:
            lookup[key]=len(v)
            v.append(co)
        return lookup[key]
    cols=44;rows=7; z0=.032;z1=.349
    sides=16
    for row in range(rows):
        for col in range(cols):
            outer=[];inner=[]
            for j in range(sides):
                a=TAU*j/sides
                c=math.cos(a);s=math.sin(a)
                d=max(abs(c),abs(s))
                u=(col+.5+.5*c/d)/cols
                z=z0+(row+.5+.5*s/d)*(z1-z0)/rows
                outer.append(vert(titik(u,z)))
                # Sudut lubang membulat dengan bagian plastik cukup tebal.
                cx=math.copysign(abs(c)**.57,c)
                sy=math.copysign(abs(s)**.57,s)
                u=(col+.5+.32*cx)/cols
                z=z0+(row+.5+.33*sy)*(z1-z0)/rows
                inner.append(vert(titik(u,z)))
            for j in range(sides):
                k=(j+1)%sides
                f.append((outer[j],outer[k],inner[k],inner[j]))
    o=mesh("Basket_Dinding_Ventilasi",v,f,plastik,True)
    sol=o.modifiers.new("Tebal_Dinding","SOLIDIFY")
    sol.thickness=.0035
    sol.offset=-1
    tepi(o,.0008)
    gelang("Basket_Bibir_Tebal",[(.341,.994),(.348,1.018),(.369,1.026),
        (.377,1.012),(.377,.974),(.368,.962),(.35,.965),(.341,.994)],bibir)
    gelang("Basket_Pita_Dasar",[(.006,.81),(.012,.835),(.035,.838),
        (.039,.82),(.036,.79),(.012,.79),(.006,.81)],plastik)
    # Alas tertutup dengan ketebalan nyata.
    v=[];f=[];n=96
    for z,k in [(0,.80),(.007,.83),(.018,.82),(.022,.79)]:
        for j in range(n):
            x,y,_=titik(j/n,.374)
            v.append((x*k,y*k,z))
    for i in range(3):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            f.append((a,b,b+n,a+n))
    f.extend([tuple(reversed(range(n))),tuple(3*n+j for j in range(n))])
    tepi(mesh("Basket_Alas",v,f,plastik),.0015)
    for sign,label in [(-1,"Kiri"),(1,"Kanan")]:
        x=sign*.281
        pts=[]
        # Pegangan pada kedua ujung pendek, menonjol sedikit dari dinding.
        for j in range(33):
            a=TAU*j/32
            y=.080*math.copysign(abs(math.cos(a))**.6,math.cos(a))
            z=.358+.022*math.copysign(abs(math.sin(a))**.6,math.sin(a))
            pts.append((x+sign*.013,y,z))
        pipa("Basket_Pegangan_"+label,pts,.008,bibir,10)
        for y in [-.073,.073]:
            pipa("Basket_Sambungan_"+label,[(sign*.266,y,.353),(sign*.295,y,.353)],.008,bibir)

def kain_permukaan(nama,v,f,mat,uv):
    o=mesh(nama,v,f,mat,True,uv)
    sol=o.modifiers.new("Ketebalan_Kain","SOLIDIFY")
    sol.thickness=.002
    return o

def tempatkan(o,pos,sudut):
    # Putaran diterapkan ke mesh sehingga skala dan rotasi objek tetap bersih.
    from mathutils import Matrix
    o.data.transform(Matrix.Rotation(math.radians(sudut),4,"Z"))
    o.location=pos
    return o

def atasan(nama,pos,sudut,mat,skala=1,kerah=False,phase=0):
    # Siluet lengan dan badan dibentuk per baris, kain terlipat di sumbu Z.
    rows=[(-.128,.082),(-.116,.092),(-.085,.094),(-.05,.095),
          (-.018,.096),(.015,.097),(.035,.100),(.042,.147),
          (.071,.157),(.091,.143),(.108,.103),(.119,.065)]
    v=[];f=[];uv=[];cols=20
    for i,(y,w) in enumerate(rows):
        for j in range(cols+1):
            u=j/cols
            x=(2*u-1)*w
            yy=y+.004*math.sin(17*u+phase)*(1-i/(len(rows)*1.4))
            if i>=9:
                yy-=.024*math.exp(-(x/.037)**2)*(i-8)/3
            z=.014*math.sin(40*x+12*y+phase)+.009*math.sin(65*y+13*x+phase)
            z+=.005*math.cos(65*x-17*y)+.012*math.cos(10*x)*math.cos(9*y)
            v.append((x*skala,yy*skala,z*skala))
            uv.append((u,(y+.13)/.25))
            if i and j:
                k=i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    # Lapisan bawah dan kelim memberi volume pada pakaian yang terlipat.
    jumlah=len(v)
    sisi={}
    for face in f:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)))
            if key in sisi:
                del sisi[key]
            else:
                sisi[key]=(a,b)
    bawah=[(x,y,z-.011*skala) for x,y,z in v]
    atas=list(f)
    v+=bawah
    uv+=list(uv)
    f += [tuple(j+jumlah for j in reversed(face)) for face in atas]
    f += [(b,a,a+jumlah,b+jumlah) for a,b in sisi.values()]
    o=mesh(nama,v,f,mat,True,uv)
    return tempatkan(o,pos,sudut)

def celana(nama,pos,sudut,mat,pendek=False,phase=0):
    # Dua kaki dengan penampang pipih dan jalur lipatan balik.
    v=[];f=[];uv=[]
    for leg in [-1,1]:
        n=12;steps=20;off=len(v)
        for i in range(steps+1):
            t=i/steps
            length=.105 if pendek else .205
            yy=length*(.5-t)
            zz=.012*math.sin(t*math.pi*3+phase)+.014*math.sin(t*math.pi)
            xx=leg*(.044+.012*t)+.008*math.sin(t*7+phase)
            for j in range(n+1):
                a=TAU*j/n
                width=.043*(1-.15*t)
                x=xx+width*math.cos(a)
                y=yy+.006*math.cos(a*2+t*4)
                z=zz+.011*math.sin(a)+.004*math.sin(a*3+t*12)
                v.append((x,y,z))
                uv.append((j/n,t))
                if i and j:
                    k=off+i*(n+1)+j
                    f.append((k-n-2,k-n-1,k,k-1))
    # Pinggang menyambung kedua kaki.
    off=len(v)
    for i in range(3):
        for j in range(13):
            u=j/12
            v.append(((u-.5)*.18,(.5*(.105 if pendek else .205))-.022+i*.011,
                      .008*math.sin(u*9+phase)+.004))
            uv.append((u,i/2))
            if i and j:
                k=off+i*13+j
                f.append((k-14,k-13,k,k-1))
    o=kain_permukaan(nama,v,f,mat,uv)
    return tempatkan(o,pos,sudut)

def kain_lipat(nama,pos,sudut,mat,handuk=False):
    v=[];f=[];uv=[];cols=14
    # Jalur kain melipat kembali di ujung sehingga lapisannya terlihat dari samping.
    path=[]
    if handuk:
        for i in range(15):
            t=i/14
            path.append((.12-.25*t,.012*math.sin(t*math.pi)))
        for i in range(1,9):
            a=-math.pi/2-math.pi*i/8
            path.append((-.13+.012*math.cos(a),.012+.012*math.sin(a)))
        for i in range(1,14):
            t=i/13
            path.append((-.13+.17*t,.024+.008*math.sin(t*math.pi)))
    else:
        for i in range(19):
            t=i/18
            path.append((.075-.15*t,.009*math.sin(t*8)))
    for i,(y,z) in enumerate(path):
        for j in range(cols+1):
            u=j/cols
            x=(u-.5)*(.17 if handuk else .115)
            v.append((x,y+.006*math.sin(u*9+i*.14),
                      z+.009*math.sin(u*14+i*.18)+.004*math.cos(u*23-i*.21)))
            uv.append((u,i/(len(path)-1)))
            if i and j:
                k=i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    return tempatkan(kain_permukaan(nama,v,f,mat,uv),pos,sudut)

def buat():
    siapkan()
    plastik=bahan("Plastik_Hijau_Tua",(.047,.135,.087),.81,1)
    bibir=bahan("Plastik_Bibir_Pudar",(.068,.155,.099),.78,2)
    abu=bahan("Kain_Abu",(.17,.17,.15),.95,3,True)
    biru=bahan("Kain_Biru_Gelap",(.045,.075,.12),.94,4,True)
    coklat=bahan("Kain_Coklat",(.22,.12,.075),.95,5,True)
    krem=bahan("Kain_Krem_Kotor",(.40,.33,.22),.96,6,True)
    hijau=bahan("Kain_Hijau",(.075,.105,.065),.95,7,True)
    keranjang(plastik,bibir)
    # Susunan dari dasar ke bibir, sedikit bergeser dan berputar.
    celana("Cucian_Celana_Pendek",(-.015,.015,.056),-12,coklat,True,1)
    celana("Cucian_Celana_Panjang",(.015,.012,.111),68,biru,False,2)
    kain_lipat("Cucian_Kain_Kecil",(.105,.018,.15),-22,abu)
    atasan("Cucian_Kaos",(-.035,.015,.233),-18,hijau,1.02,False,1)
    atasan("Cucian_Kemeja",(.018,.018,.306),19,krem,1.08,True,3)
    # Handuk melintasi bibir belakang, dengan ujung menggantung di luar.
    v=[];f=[];uv=[];cols=16;path=[]
    for i in range(15):
        t=i/14
        path.append((.035+.165*t,.345+.056*math.sin(t*math.pi/2)))
    for i in range(1,11):
        t=i/10
        path.append((.200+.038*math.sin(t*math.pi/2),.401-.062*t*t))
    for i,(y,z) in enumerate(path):
        for j in range(cols+1):
            u=j/cols
            v.append((.10+(u-.5)*.16,y+.003*math.sin(12*u+i*.13),
                      z+.005*math.sin(15*u+i*.18)))
            uv.append((u,i/(len(path)-1)))
            if i and j:
                k=i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    kain_permukaan("Cucian_Handuk",v,f,abu,uv)
    # Kain terakhir melintas di atas bibir dan menjuntai di luar.
    v=[];f=[];uv=[];cols=16
    path=[]
    for i in range(12):
        t=i/11
        path.append((-.065-.135*t,.336+.059*math.sin(t*math.pi/2)))
    for i in range(1,15):
        t=i/14
        path.append((-.200-.033*math.sin(t*math.pi/2),.395-.145*t))
    for i,(y,z) in enumerate(path):
        for j in range(cols+1):
            u=j/cols
            v.append((-.09+(u-.5)*.14,y+.004*math.sin(u*15+i*.16),
                      z+.006*math.sin(u*13+i*.19)))
            uv.append((u,i/(len(path)-1)))
            if i and j:
                k=i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    kain_permukaan("Cucian_Kain_Menjuntai",v,f,coklat,uv)

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"basket_cucian_kotor.glb")
    hasil=bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur,export_format="GLB",
        export_apply=True,export_materials="EXPORT",export_yup=True,
        use_selection=False,collection=COL.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("SUKSES:",jalur,"Ukuran:",os.path.getsize(jalur),"byte")

if __name__=="__main__":
    buat()
    ekspor()



