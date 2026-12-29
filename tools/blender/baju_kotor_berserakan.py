"""Baju kotor berserakan | Menjelang Fajar
Blender 3.6+ | Satuan meter, dasar Z=0, tanpa lantai.
Pembuat: Callista Rahma Putri (251511004)
Jalankan: blender -b -P tools/blender/baju_kotor_berserakan.py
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
H=None
STEP=.006
N=281
ORIGIN=-(N-1)*STEP/2

def folder_proyek():
    paths=list(Path(__file__).resolve().parents) if "__file__" in globals() else []
    paths.append(Path(r"D:\Coding\GitHub\MenjelangFajar-Baru"))
    for p in paths:
        if (p/"project.godot").is_file():
            return p
    raise RuntimeError("Root proyek dengan project.godot tidak ditemukan.")

def siapkan():
    global COL,ROOT,H
    lama=bpy.data.collections.get("Baju_Kotor_Berserakan")
    if lama:
        for o in list(lama.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(lama)
    COL=bpy.data.collections.new("Baju_Kotor_Berserakan")
    bpy.context.scene.collection.children.link(COL)
    ROOT=bpy.data.objects.new("Baju_Kotor_Root",None)
    COL.objects.link(ROOT)
    ROOT.empty_display_size=.06
    H=np.zeros((N,N),dtype=float)

def bahan(nama,warna,seed):
    # Albedo tenun dengan noda lembut, dikemas ke GLB.
    n=256
    rng=np.random.default_rng(seed)
    y,x=np.mgrid[0:n,0:n]/n
    val=1+rng.normal(0,.013,(n,n))
    for freq,amp in [(1,.045),(3,.03),(7,.014),(17,.007)]:
        for _ in range(4):
            a,b=rng.integers(-freq,freq+1,2)
            val+=amp/4*np.sin(TAU*(a*x+b*y)+rng.uniform(0,TAU))
    for _ in range(16):
        cx,cy=rng.random(2)
        dx=np.minimum(abs(x-cx),1-abs(x-cx))
        dy=np.minimum(abs(y-cy),1-abs(y-cy))
        val-=rng.uniform(.025,.13)*np.exp(-(dx*dx+dy*dy)/rng.uniform(.0004,.006))
    val+=.019*np.sin(TAU*x*96)*np.cos(TAU*y*96)
    pix=np.ones((n,n,4),dtype=np.float32)
    pix[:,:,:3]=np.clip(np.power(np.array(warna),1/2.2)[None,None,:]*val[:,:,None],0,1)
    im=bpy.data.images.new(nama+"_Albedo",width=n,height=n,alpha=True)
    im.colorspace_settings.name="sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    m=bpy.data.materials.new(nama)
    m.diffuse_color=(*warna,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value=.95
    tex=m.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image=im
    tex.location=(-350,120)
    m.node_tree.links.new(tex.outputs["Color"],p.inputs["Base Color"])
    return m

class Kain:
    def __init__(self):
        self.v=[];self.f=[];self.uv=[]
    def tambah(self,co,uv):
        self.v.append(co);self.uv.append(uv)
    def lembar(self,v,f,uv,tebal=.003):
        # Gandakan permukaan dan tutup kelim agar kain memiliki ketebalan.
        off=len(self.v); n=len(v)
        edges={}
        for face in f:
            for a,b in zip(face,face[1:]+face[:1]):
                key=tuple(sorted((a,b)))
                if key in edges:
                    del edges[key]
                else:
                    edges[key]=(a,b)
        self.v.extend(v)
        self.v.extend((x,y,z-tebal) for x,y,z in v)
        self.uv.extend(uv);self.uv.extend(uv)
        self.f.extend(tuple(off+j for j in face) for face in f)
        self.f.extend(tuple(off+n+j for j in reversed(face)) for face in f)
        self.f.extend((off+b,off+a,off+a+n,off+b+n) for a,b in edges.values())

def lipat(x,y,phase):
    # Lipatan lebar, kerut diagonal, dan satu lipatan melintang.
    a=(.5+.5*math.sin(33*x+15*y+phase+1.2*math.sin(11*y)))**4
    b=(.5+.5*math.sin(19*x-40*y+phase*.8))**6
    c=math.exp(-((y+.035*math.sin(14*x+phase))/.035)**2)
    return .0015+.028*a+.021*b+.018*c

def atasan(width,length,phase,jenis="kaos"):
    k=Kain();v=[];f=[];uv=[]
    # Dari kelim ke bahu, dengan lengan yang terentang tidak simetris.
    rows=[(0,.75),(.06,.78),(.17,.79),(.30,.77),(.45,.78),
          (.60,.79),(.63,.82),(.65,1),(.76,.99),(.87,.90),
          (.95,.74),(1,.56)]
    cols=20
    for i,(t,w) in enumerate(rows):
        for j in range(cols+1):
            u=j/cols
            x=(2*u-1)*width*.5*w
            x+=.012*math.sin(t*5+phase)*(1-t)
            y=(t-.5)*length
            y+=.010*math.sin(12*u+phase)*(1-t)**2
            if i>=10:
                y-=.050*math.exp(-((u-.5)/.20)**2)*(i-9)/2
            if jenis=="rompi":
                x*=.80
                if .60<t<.95:
                    x*=.85
            z=lipat(x,y,phase)
            z+=.017*(abs(2*u-1)**4)*(.5+.5*math.sin(t*13+phase))
            # Satu lengan tertekuk kembali ke arah badan kaos.
            side=1 if phase in (1,5) else -1
            batas=width*.34
            if side*x>batas and t>.60:
                d=side*x-batas
                radius=.014
                theta=min(d/radius,2.55)
                sisa=max(0,d-radius*2.55)
                bx=radius*math.sin(theta)+sisa*math.cos(2.55)
                bz=radius*(1-math.cos(theta))+sisa*math.sin(2.55)
                x=side*(batas+bx)
                z+=bz
            # Kelim bawah sedikit menggulung dan bergeser.
            if t<.12:
                q=1-t/.12
                y+=.009*q*q
                z+=.012*q*q*(.6+.4*math.sin(u*7+phase))
            v.append((x,y,z+.004))
            uv.append((u,t))
            if i and j:
                q=i*(cols+1)+j
                f.append((q-cols-2,q-cols-1,q,q-1))
    k.lembar(v,f,uv,.0035)
    # Pita kerah mengikuti lekuk bukaan leher.
    v=[];f=[];uv=[]
    for i in range(3):
        for j in range(17):
            u=j/16
            x=(u-.5)*width*.30
            y=length*.5-.050*math.exp(-((u-.5)/.60)**2)-i*.004
            z=lipat(x,y,phase)+.006+i*.0007
            v.append((x,y,z));uv.append((u,i/2))
            if i and j:
                q=i*17+j
                f.append((q-18,q-17,q,q-1))
    k.lembar(v,f,uv,.0018)
    if jenis=="kemeja":
        # Dua daun kerah dan jalur kancing pada bagian depan.
        for side in (-1,1):
            v=[]
            for x,y in [(side*.006,length*.5-.048),(side*.065,length*.5-.015),
                        (side*.073,length*.5-.07),(side*.027,length*.5-.10)]:
                v.append((x,y,lipat(x,y,phase)+.009))
            k.lembar(v,[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],.002)
        v=[];f=[];uv=[]
        for i in range(15):
            y=-length*.43+i/14*length*.73
            for j in range(3):
                x=(j-1)*.009
                v.append((x,y,lipat(x,y,phase)+.008))
                uv.append((j/2,i/14))
                if i and j:
                    q=i*3+j
                    f.append((q-4,q-3,q,q-1))
        k.lembar(v,f,uv,.0015)
    return k

def celana(width,length,phase,pendek=False):
    k=Kain()
    for side in (-1,1):
        v=[];f=[];uv=[];rows=32;n=12
        for i in range(rows+1):
            t=i/rows
            if pendek:
                y=length*.48-length*.96*t
                z=.009+.006*math.sin(t*math.pi)**2
            else:
                # Kaki celana terlipat kembali pada ujungnya.
                if t<.52:
                    u=t/.52
                    y=length*.48-length*.90*u
                    z=.008+.006*math.sin(u*math.pi)**2
                elif t<.68:
                    u=(t-.52)/.16
                    y=-length*.42-.019*math.sin(math.pi*u)
                    z=.008+.019*(1-math.cos(math.pi*u))
                else:
                    u=(t-.68)/.32
                    y=-length*.42+length*.57*u
                    z=.046+.005*math.sin(u*math.pi)
            cx=side*width*(.23+.035*t)+.024*math.sin(t*5+phase)*t+side*.012*t*t
            for j in range(n):
                a=TAU*j/n
                x=cx+width*(.228-.025*t)*math.cos(a)
                yy=y+.004*math.cos(2*a+t*5)
                zz=z+.006*math.sin(a)+.005*math.sin(a*3+t*12+phase)
                v.append((x,yy,zz));uv.append((j/n,t))
                if i:
                    p=(i-1)*n+j;q=(i-1)*n+(j+1)%n
                    f.append((p,q,q+n,p+n))
        off=len(k.v)
        k.v.extend(v);k.uv.extend(uv)
        k.f.extend(tuple(off+j for j in face) for face in f)
    v=[];f=[];uv=[]
    for i in range(5):
        for j in range(17):
            u=j/16;t=i/4
            x=(u-.5)*width
            y=length*.48-t*length*.22
            z=.014+.004*math.sin(u*12+phase)
            v.append((x,y,z));uv.append((u,t*.25))
            if i and j:
                q=i*17+j
                f.append((q-18,q-17,q,q-1))
    k.lembar(v,f,uv,.003)
    return k

def kain_lipat(width,length,phase):
    k=Kain();v=[];f=[];uv=[];cols=16
    path=[]
    for i in range(13):
        t=i/12
        path.append((length*(.5-.92*t),.008+.004*math.sin(t*math.pi)))
    for i in range(1,9):
        a=math.pi*i/8
        path.append((-length*.42-.014*math.sin(a),.008+.014*(1-math.cos(a))))
    for i in range(1,13):
        t=i/12
        path.append((-length*.42+length*.72*t,.036+.005*math.sin(t*math.pi)))
    for i,(y,z) in enumerate(path):
        for j in range(cols+1):
            u=j/cols
            x=(u-.5)*width+.008*math.sin(i*.18+phase)
            zz=z+.005*math.sin(u*15+i*.17+phase)
            v.append((x,y+.004*math.sin(u*8+phase),zz))
            uv.append((u,i/(len(path)-1)))
            if i and j:
                q=i*(cols+1)+j
                f.append((q-cols-2,q-cols-1,q,q-1))
    k.lembar(v,f,uv,.004)
    return k

def dukung(x,y):
    ix=np.clip((x-ORIGIN)/STEP,0,N-1.00001)
    iy=np.clip((y-ORIGIN)/STEP,0,N-1.00001)
    a=ix.astype(int);b=iy.astype(int)
    u=ix-a;v=iy-b
    return (H[b,a]*(1-u)*(1-v)+H[b,a+1]*u*(1-v)
            +H[b+1,a]*(1-u)*v+H[b+1,a+1]*u*v)

def perbarui_dukungan(v,faces):
    # Raster segitiga permukaan untuk menopang pakaian berikutnya.
    global H
    for face in faces:
        for j in range(1,len(face)-1):
            tri=v[[face[0],face[j],face[j+1]]]
            xy=(tri[:,:2]-ORIGIN)/STEP
            x0=max(0,int(math.floor(xy[:,0].min())))
            x1=min(N-1,int(math.ceil(xy[:,0].max())))
            y0=max(0,int(math.floor(xy[:,1].min())))
            y1=min(N-1,int(math.ceil(xy[:,1].max())))
            if x1<x0 or y1<y0:
                continue
            a,b,c=xy
            det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(det)<1e-9:
                continue
            yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
            u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/det
            w=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/det
            q=1-u-w
            mask=(u>=-1e-6)&(w>=-1e-6)&(q>=-1e-6)
            z=u*tri[0,2]+w*tri[1,2]+q*tri[2,2]
            sub=H[y0:y1+1,x0:x1+1]
            np.maximum(sub,np.where(mask,z,0),out=sub)
    # Perluas sedikit penopang dengan lereng lembut di tepi kain.
    for _ in range(5):
        pad=np.pad(H,1,mode="edge")
        neigh=[pad[1+dy:1+dy+N,1+dx:1+dx+N]-STEP*.85*math.hypot(dx,dy)
               for dy in (-1,0,1) for dx in (-1,0,1)]
        H=np.maximum.reduce(neigh)

def letakkan(nama,k,pos,sudut,mat):
    v=np.array(k.v,dtype=float)
    a=math.radians(sudut)
    rot=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    v[:,:2]=v[:,:2]@rot.T+np.array(pos)
    v[:,2]+=dukung(v[:,0],v[:,1])
    # Asal setiap pakaian berada dekat pusatnya pada dasar lokal.
    pusat=np.array([pos[0],pos[1],float(v[:,2].min())])
    m=bpy.data.meshes.new(nama+"_Mesh")
    m.from_pydata((v-pusat).tolist(),[],k.f)
    m.update()
    o=bpy.data.objects.new(nama,m)
    COL.objects.link(o)
    o.parent=ROOT
    o.location=pusat
    m.materials.append(mat)
    uv=m.uv_layers.new(name="UVMap")
    for p in m.polygons:
        p.use_smooth=True
        for li in p.loop_indices:
            uv.data[li].uv=k.uv[m.loops[li].vertex_index]
    perbarui_dukungan(v,k.f)

def buat():
    siapkan()
    abu=bahan("Katun_Abu_Pudar",(.18,.18,.16),1)
    putih=bahan("Katun_Putih_Kusam",(.48,.43,.34),2)
    marun=bahan("Kemeja_Marun_Tua",(.24,.065,.052),3)
    biru=bahan("Denim_Biru_Gelap",(.047,.075,.12),4)
    hijau=bahan("Katun_Hijau_Tua",(.068,.095,.06),5)
    coklat=bahan("Handuk_Coklat_Pudar",(.25,.145,.08),6)
    krem=bahan("Katun_Krem_Tua",(.34,.28,.18),7)
    # Urutan dari dasar ke atas, dengan posisi dan orientasi asimetris.
    letakkan("Kaos_Abu",atasan(.46,.37,1),(-.32,-.17),-24,abu)
    letakkan("Kaos_Putih",atasan(.40,.34,3),(.31,.18),29,putih)
    letakkan("Kemeja_Lengan_Pendek",atasan(.46,.39,5,"kemeja"),(-.17,.21),-15,marun)
    letakkan("Celana_Pendek",celana(.27,.25,2,True),(-.39,.14),36,hijau)
    letakkan("Celana_Panjang_Terlipat",celana(.28,.40,4),(.20,-.12),58,biru)
    letakkan("Handuk_Terlipat",kain_lipat(.19,.33,2),(-.06,-.29),14,coklat)
    letakkan("Kaos_Tanpa_Lengan",atasan(.29,.27,7,"rompi"),(.005,.045),-35,krem)

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"baju_kotor_berserakan.glb")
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
