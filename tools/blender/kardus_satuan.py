"""Kardus satuan | Menjelang Fajar
Blender 3.6+ | meter, dasar Z=0, tanpa lingkungan.
Pembuat: Callista Rahma Putri (251511004)
Jalankan: blender -b -P tools/blender/kardus_satuan.py
"""
import bpy
import math
import os
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np

TAU=math.tau
A=.225
B=.175
H=.300
T=.0038
COL=None
ROOT=None

def folder_proyek():
    paths=list(Path(__file__).resolve().parents) if "__file__" in globals() else []
    paths.append(Path(r"D:\Coding\GitHub\MenjelangFajar-Baru"))
    for p in paths:
        if (p/"project.godot").is_file():
            return p
    raise RuntimeError("Root proyek dengan project.godot tidak ditemukan.")

def siapkan():
    global COL,ROOT
    lama=bpy.data.collections.get("Kardus_Satuan")
    if lama:
        for o in list(lama.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(lama)
    COL=bpy.data.collections.new("Kardus_Satuan")
    bpy.context.scene.collection.children.link(COL)
    ROOT=bpy.data.objects.new("Kardus_Root",None)
    COL.objects.link(ROOT)
    ROOT.empty_display_size=.04

def gambar(nama,rgb,noncolor=False):
    n=rgb.shape[0]
    pix=np.ones((n,n,4),dtype=np.float32)
    pix[:,:,:3]=np.clip(rgb,0,1)
    im=bpy.data.images.new(nama,width=n,height=n,alpha=True)
    im.colorspace_settings.name="Non-Color" if noncolor else "sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    return im

def bahan(nama,warna,rough,seed,jenis):
    # Tekstur tileable dengan serat halus dan noda debu, dikemas ke GLB.
    n=512
    rng=np.random.default_rng(seed)
    y,x=np.mgrid[0:n,0:n]/n
    macro=np.zeros((n,n))
    for freq,amp in [(1,.045),(2,.034),(5,.020),(12,.009)]:
        for _ in range(4):
            a,b=rng.integers(-freq,freq+1,2)
            macro+=amp/4*np.sin(TAU*(a*x+b*y)+rng.uniform(0,TAU))
    for _ in range(28):
        cx,cy=rng.random(2)
        dx=np.minimum(abs(x-cx),1-abs(x-cx))
        dy=np.minimum(abs(y-cy),1-abs(y-cy))
        macro-=rng.uniform(.015,.09)*np.exp(-(dx*dx+dy*dy)/rng.uniform(.0003,.006))
    grain=rng.normal(0,.014,(n,n))
    if jenis=="karton":
        for _ in range(30):
            a=int(rng.integers(25,180))
            grain+=rng.uniform(.001,.0035)*np.sin(TAU*(a*x+int(rng.integers(0,6))*y)+rng.uniform(0,TAU))
    else:
        grain+=.008*np.sin(TAU*x*110)
    rgb=np.power(np.array(warna),1/2.2)[None,None,:]*(1+macro[:,:,None]+grain[:,:,None])
    albedo=gambar(nama+"_Albedo",rgb)
    # Normal tangent ringan dari serat, dapat diekspor oleh glTF.
    dx=(np.roll(grain,1,axis=1)-np.roll(grain,-1,axis=1))*1.2
    dy=(np.roll(grain,1,axis=0)-np.roll(grain,-1,axis=0))*1.2
    normal=np.stack((dx,dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[:,:,None]
    nm=gambar(nama+"_Normal",normal*.5+.5,True)
    m=bpy.data.materials.new(nama)
    m.diffuse_color=(*warna,1)
    m.use_nodes=True
    nt=m.node_tree
    p=nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value=rough
    tex=nt.nodes.new("ShaderNodeTexImage")
    tex.image=albedo;tex.location=(-520,170)
    nt.links.new(tex.outputs["Color"],p.inputs["Base Color"])
    texn=nt.nodes.new("ShaderNodeTexImage")
    texn.image=nm;texn.location=(-520,-140)
    normalnode=nt.nodes.new("ShaderNodeNormalMap")
    normalnode.inputs["Strength"].default_value=.35 if jenis=="karton" else .18
    normalnode.location=(-230,-100)
    nt.links.new(texn.outputs["Color"],normalnode.inputs["Color"])
    nt.links.new(normalnode.outputs["Normal"],p.inputs["Normal"])
    return m

def warna_polos(nama,col):
    m=bpy.data.materials.new(nama)
    m.diffuse_color=(*col,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*col,1)
    p.inputs["Roughness"].default_value=.92
    return m

def bentuk(p):
    # Penyok pada sudut depan kanan dan bekas lipatan pada sisi depan.
    x,y,z=p
    dent=math.exp(-((x-A)/.055)**2-((y+B)/.065)**2)
    dent*=.18+.82*max(0,min(1,z/H))**3
    front=math.exp(-((y+B)/.026)**2)
    crease=math.exp(-((x-.065+.027*z/H)/.014)**2)
    crease*=math.sin(math.pi*max(0,min(1,z/H)))**2
    sag=math.exp(-((x+.075)/.11)**2-((z-.16)/.10)**2)
    return (x-.016*dent, y+.012*dent+front*(.004*crease+.002*sag),
            z-.014*dent+.0012*(z/H)*math.sin(19*x+8*y))

def objek(nama,v,f,mat,smooth=False,scale_uv=3.1,bevel=0):
    coords=np.array(v,dtype=float)
    pusat=(coords.min(axis=0)+coords.max(axis=0))*.5
    m=bpy.data.meshes.new(nama+"_Mesh")
    m.from_pydata((coords-pusat).tolist(),[],f)
    m.update()
    o=bpy.data.objects.new(nama,m)
    COL.objects.link(o)
    o.parent=ROOT
    o.location=pusat
    m.materials.append(mat)
    uv=m.uv_layers.new(name="UVMap")
    for poly in m.polygons:
        poly.use_smooth=smooth
        axis=max(range(3),key=lambda i:abs(poly.normal[i]))
        axes=[(1,2),(0,2),(0,1)][axis]
        for li in poly.loop_indices:
            co=coords[m.loops[li].vertex_index]
            uv.data[li].uv=(co[axes[0]]*scale_uv+.17,co[axes[1]]*scale_uv+.31)
    if bevel:
        mod=o.modifiers.new("Tepi_Karton","BEVEL")
        mod.width=bevel;mod.segments=2
        mod.limit_method="ANGLE";mod.angle_limit=.52
    return o

class Panel:
    def __init__(self):
        self.v=[];self.f=[]
    def tambah(self,corners,nu,nv,tebal=T):
        # Panel berlapis dengan sisi dalam dan tepi tertutup.
        c=[Vector(p) for p in corners]
        normal=(c[1]-c[0]).cross(c[3]-c[0]).normalized()
        off=len(self.v)
        count=(nu+1)*(nv+1)
        for layer in range(2):
            for i in range(nv+1):
                v=i/nv
                for j in range(nu+1):
                    u=j/nu
                    p=(1-v)*((1-u)*c[0]+u*c[1])+v*((1-u)*c[3]+u*c[2])
                    p-=normal*(tebal*layer)
                    self.v.append(bentuk(p))
        for i in range(nv):
            for j in range(nu):
                q=off+i*(nu+1)+j
                face=(q,q+1,q+nu+2,q+nu+1)
                self.f.append(face)
                self.f.append(tuple(x+count for x in reversed(face)))
        tepi=list(range(nu+1))
        tepi += [i*(nu+1)+nu for i in range(1,nv+1)]
        tepi += [nv*(nu+1)+j for j in range(nu-1,-1,-1)]
        tepi += [i*(nu+1) for i in range(nv-1,0,-1)]
        for i,a in enumerate(tepi):
            b=tepi[(i+1)%len(tepi)]
            self.f.append((off+b,off+a,off+a+count,off+b+count))
    def buat(self,nama,mat):
        return objek(nama,self.v,self.f,mat,False,bevel=.0008)

def badan(mat,flapmat):
    a,b,h=A,B,H-T
    p=Panel()
    p.tambah([(-a,-b,0),(a,-b,0),(a,-b,h),(-a,-b,h)],36,24)
    p.tambah([(a,b,0),(-a,b,0),(-a,b,h),(a,b,h)],36,24)
    p.tambah([(-a,b-T,0),(-a,-b+T,0),(-a,-b+T,h),(-a,b-T,h)],26,24)
    p.tambah([(a,-b+T,0),(a,b-T,0),(a,b-T,h),(a,-b+T,h)],26,24)
    p.tambah([(-a+T,b-T,.001),(a-T,b-T,.001),(a-T,-b+T,.001),(-a+T,-b+T,.001)],20,16)
    p.buat("Kardus_Body",mat)
    p=Panel()
    # Dua flap pendek berada di bawah flap utama.
    z=H-T-.0003
    p.tambah([(-a+T,-b+T,z),(-a+.142,-b+T,z),(-a+.142,b-T,z),(-a+T,b-T,z)],10,20)
    p.tambah([(a-.142,-b+T,z),(a-T,-b+T,z),(a-T,b-T,z),(a-.142,b-T,z)],10,20)
    p.buat("Kardus_Flap_Dalam",flapmat)
    p=Panel()
    p.tambah([(-a,-b,H),(a,-b,H),(a,-.0008,H),(-a,-.0008,H)],36,12)
    p.tambah([(-a,.0008,H),(a,.0008,H),(a,b,H),(-a,b,H)],36,12)
    p.buat("Kardus_Flap_Utama",mat)

def pita(mat):
    # Jalur lakban membulat di kedua ujung dan turun ke dinding.
    path=[]
    for i in range(10):
        t=i/9
        path.append((-A-.0015,.233+(.297-.233)*t))
    for i in range(1,7):
        a=math.pi-math.pi*.5*i/6
        path.append((-A+.003+.0045*math.cos(a),.297+.0045*math.sin(a)))
    for i in range(1,61):
        t=i/60
        path.append((-A+.003+(2*A-.006)*t,.3015))
    for i in range(1,7):
        a=math.pi*.5-math.pi*.5*i/6
        path.append((A-.003+.0045*math.cos(a),.297+.0045*math.sin(a)))
    for i in range(1,10):
        t=i/9
        path.append((A+.0015,.297-(.297-.236)*t))
    v=[];f=[];n=8
    for i,(x,z) in enumerate(path):
        for j in range(n+1):
            u=j/n
            y=(u-.5)*.049
            zz=z+.00022*math.sin(i*.61+u*12)*math.sin(math.pi*u)
            v.append(bentuk((x,y,zz)))
            if i and j:
                q=i*(n+1)+j
                f.append(tuple(reversed((q-n-2,q-n-1,q,q-1))))
    o=objek("Lakban_Utama",v,f,mat,True,scale_uv=5)
    mod=o.modifiers.new("Tebal_Lakban","SOLIDIFY")
    mod.thickness=.00045

def bekas_lakban(mat):
    # Sisa lakban lama, satu sudut terangkat.
    v=[];f=[]
    for i in range(15):
        u=i/14
        for j in range(6):
            w=j/5
            x=-.154+.085*u
            y=.036+.031*w
            z=H+.0006+.007*(u**8)*(w**4)
            v.append(bentuk((x,y,z)))
            if i and j:
                q=i*6+j
                f.append(tuple(reversed((q-7,q-6,q,q-1))))
    o=objek("Lakban_Lama_Terkelupas",v,f,mat,True,scale_uv=5)
    sol=o.modifiers.new("Tebal_Lakban","SOLIDIFY");sol.thickness=.0004

def goresan(mat):
    # Goresan dan garis lipatan tipis mengikuti permukaan depan.
    v=[];f=[]
    def strip(x,z,dx,dz,width):
        off=len(v)
        for i in range(9):
            t=i/8
            cx=x+dx*t+.0007*math.sin(t*7)
            cz=z+dz*t
            w=width*max(.06,math.sin(math.pi*t))
            for s in [-1,1]:
                p=bentuk((cx+s*w,-B-.00035,cz))
                v.append(p)
            if i:
                q=off+i*2
                f.append((q-2,q-1,q+1,q))
    strip(.066,.030,-.020,.221,.00065)
    strip(-.185,.091,.065,.013,.00045)
    strip(-.138,.180,.048,-.007,.00035)
    strip(.112,.052,.036,.009,.00040)
    strip(-.198,.252,.039,-.014,.00045)
    objek("Bekas_Lipatan_Gores",v,f,mat)

def aus_tepi(mat):
    # Serat karton yang terbuka pada beberapa bagian tepi terpakai.
    v=[];f=[]
    def garis(x0,z0,x1,z1,lebar,seed):
        off=len(v)
        for i in range(17):
            t=i/16
            x=x0+(x1-x0)*t
            z=z0+(z1-z0)*t
            w=lebar*max(.03,math.sin(math.pi*t))*(.8+.2*math.sin(31*t+seed))
            for d in [-1,1]:
                if abs(x1-x0)>abs(z1-z0):
                    xx=x;zz=z+d*w
                else:
                    xx=x+d*w;zz=z
                v.append(bentuk((xx,-B-.00065,zz)))
            if i:
                q=off+i*2
                f.append((q-2,q-1,q+1,q))
    garis(-.215,.293,-.127,.293,.0011,1)
    garis(-.080,.294,.008,.294,.0008,2)
    garis(.118,.294,.212,.294,.0013,3)
    garis(.221,.226,.221,.282,.0013,4)
    garis(.222,.037,.222,.091,.0009,5)
    garis(-.222,.045,-.222,.114,.0008,6)
    objek("Karton_Tepi_Aus",v,f,mat)

def buat():
    siapkan()
    karton=bahan("Karton_Kraft_Usang",(.30,.172,.078),.94,1,"karton")
    dalam=bahan("Karton_Dalam",(.25,.14,.064),.96,2,"karton")
    lakban=bahan("Lakban_Cokelat",(.25,.126,.046),.56,3,"lakban")
    lama=bahan("Lakban_Lama",(.22,.119,.052),.69,4,"lakban")
    bekas=warna_polos("Serat_Lipatan",(.225,.127,.058))
    badan(karton,dalam)
    pita(lakban)
    bekas_lakban(lama)
    goresan(bekas)
    aus_tepi(warna_polos("Serat_Tepi_Aus",(.36,.235,.12)))

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"kardus_satuan.glb")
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
