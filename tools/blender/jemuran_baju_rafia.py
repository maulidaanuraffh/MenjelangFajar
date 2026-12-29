"""Jemuran rafia | Menjelang Fajar
Blender 3.6+ | meter, depan -Y, dasar Z=0.
Pembuat: Callista Rahma Putri (251511004)
Jalankan: blender -b -P tools/blender/jemuran_baju_rafia.py
"""
import bpy
import os
import math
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
    old=bpy.data.collections.get("Jemuran_Baju_Rafia")
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(old)
    COL=bpy.data.collections.new("Jemuran_Baju_Rafia")
    bpy.context.scene.collection.children.link(COL)
    ROOT=bpy.data.objects.new("Jemuran_Root",None)
    COL.objects.link(ROOT)
    ROOT.empty_display_size=.1

def bahan(nama,warna,rough,seed,jenis="polos"):
    # Tekstur warna terkemas memakai pola periodik agar tidak terlihat sambungannya.
    n=256
    rng=np.random.default_rng(seed)
    y,x=np.mgrid[0:n,0:n]/n
    noise=rng.normal(0,.012,(n,n))
    for freq,amp in [(1,.035),(3,.023),(7,.013),(16,.007)]:
        for _ in range(4):
            a,b=rng.integers(-freq,freq+1,2)
            noise+=amp/4*np.sin(TAU*(a*x+b*y)+rng.uniform(0,TAU))
    if jenis=="bambu":
        for _ in range(36):
            freq=rng.integers(12,100)
            noise+=rng.uniform(.005,.018)*np.sin(TAU*(freq*x+ rng.integers(0,3)*y)+rng.uniform(0,TAU))
    if jenis in ("kain","sarung","handuk"):
        noise+=.018*np.sin(TAU*x*96)*np.cos(TAU*y*96)
        for _ in range(12):
            cx,cy=rng.random(2)
            dx=np.minimum(abs(x-cx),1-abs(x-cx))
            dy=np.minimum(abs(y-cy),1-abs(y-cy))
            noise-=rng.uniform(.02,.12)*np.exp(-(dx*dx+dy*dy)/rng.uniform(.0004,.008))
    rgb=np.power(np.array(warna),1/2.2)[None,None,:]*(1+noise[:,:,None])
    if jenis=="sarung":
        # Garis tenun silang sederhana pada sarung.
        stripe=((x*7)%1<.10)|((y*8)%1<.09)
        rgb[stripe]*=1.22
        fine=((x*7+.23)%1<.027)|((y*8+.23)%1<.027)
        rgb[fine]*=.78
    if jenis=="handuk":
        band=((y>.065)&(y<.082))|((y>.105)&(y<.115))|((y>.885)&(y<.895))|((y>.918)&(y<.935))
        rgb[band]*=1.25
    pix=np.ones((n,n,4),dtype=np.float32)
    pix[:,:,:3]=np.clip(rgb,0,1)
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
    tex.location=(-360,140)
    nt.links.new(tex.outputs["Color"],p.inputs["Base Color"])
    return m

def mesh(nama,v,f,mat,uv=None,smooth=False):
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
            layer.data[li].uv=uv[idx] if uv else (co[axes[0]]*4,co[axes[1]]*4)
    return o

def tabung_data(points,r,n=8):
    pts=[Vector(p) for p in points]
    v=[];f=[];uv=[];prev=None;dist=0
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if prev is None:
            ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0))
            u=t.cross(ref).normalized()
        else:
            u=(prev-t*prev.dot(t)).normalized()
        w=t.cross(u).normalized()
        prev=u
        if i:
            dist+=(p-pts[i-1]).length
        for j in range(n):
            a=TAU*j/n
            v.append(tuple(p+r*(math.cos(a)*u+math.sin(a)*w)))
            uv.append((j/n,dist*.65))
        if i:
            for j in range(n):
                a=(i-1)*n+j;b=(i-1)*n+(j+1)%n
                f.append((a,b,b+n,a+n))
    f.append(tuple(reversed(range(n))))
    f.append(tuple((len(pts)-1)*n+j for j in range(n)))
    return v,f,uv

def tabung(nama,pts,r,mat,n=8):
    v,f,uv=tabung_data(pts,r,n)
    return mesh(nama,v,f,mat,uv,True)

def bambu(nama,a,b,r,mat,node):
    # Batang tidak sepenuhnya lurus, dengan ruas bambu menonjol.
    a=Vector(a);b=Vector(b);d=b-a
    pts=[]
    for i in range(13):
        t=i/12
        pts.append(a+d*t+Vector((.004*math.sin(t*math.pi*2),.003*math.sin(t*math.pi),0)))
    tabung(nama,pts,r,mat,12)
    axis=d.normalized()
    for i,t in enumerate([.16,.39,.63,.86] if d.length>1.4 else [.38,.78]):
        p=pts[round(t*12)]
        tabung(nama+"_Ruas_%d"%i,[p-axis*.006,p-axis*.002,p+axis*.003,p+axis*.006],r*1.12,node,12)
    if d.length>1.4:
        # Retakan rambut pendek mengikuti arah serat pada sisi depan bambu.
        depan=Vector((0,-1,0))
        depan=(depan-axis*depan.dot(axis)).normalized()
        samping=axis.cross(depan).normalized()
        v=[];f=[]
        for start,length,offset in [(.24,.09,-.22),(.47,.12,.31),(.71,.075,-.4)]:
            off=len(v)
            for j in range(7):
                u=j/6
                t=start+length*u
                tengah=a+d*t+Vector((.004*math.sin(t*math.pi*2),.003*math.sin(t*math.pi),0))
                ang=offset+.025*math.sin(u*8)
                width=.035*math.sin(math.pi*u)
                for side in [-1,1]:
                    theta=ang+side*width
                    v.append(tuple(tengah+r*1.004*(math.cos(theta)*depan+math.sin(theta)*samping)))
                if j:
                    k=off+j*2
                    f.append((k-2,k-1,k+1,k))
        mesh(nama+"_Retak_Halus",v,f,node)

def z_tali(x):
    return 1.80-.155*(1-(x/2.18)**2)

def y_tali(x):
    return .009*math.sin(math.pi*(x+2.18)/4.36)

def struktur(bam,ruas,rafia):
    for sign,label in [(-1,"Kiri"),(1,"Kanan")]:
        x=sign*2.18
        bambu("Tiang_"+label,(x,0,0),(x,0,1.88),.031,bam,ruas)
        # Kaki bercabang ditambatkan pada tiang.
        for side in [-1,1]:
            bambu("Penyangga_"+label+"_"+str(side),
                (x-sign*.28,side*.40,.014),(x,0,.63),.020,bam,ruas)
        for j in range(4):
            pts=[]
            for i in range(33):
                a=TAU*i/32
                pts.append((x+.034*math.cos(a),.034*math.sin(a),1.784+j*.006+i/32*.006))
            tabung("Lilitan_"+label+"_%d"%j,pts,.0026,rafia,7)
        pts=[(x-sign*.029,0,1.80),(x-sign*.047,-.015,1.793),
             (x-sign*.038,-.030,1.778),(x-sign*.026,-.018,1.786),
             (x-sign*.040,-.021,1.751),(x-sign*.055,-.016,1.712)]
        tabung("Simpul_"+label,pts,.003,rafia,8)
    pts=[]
    for i in range(101):
        x=-2.18+4.36*i/100
        pts.append((x,y_tali(x),z_tali(x)))
    tabung("Rafia_Utama",pts,.0022,rafia,8)

def tambah_box(v,f,uv,center,dim,rot=0):
    x,y,z=(q/2 for q in dim)
    c=math.cos(rot);s=math.sin(rot)
    off=len(v)
    for a,b,h in [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                  (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]:
        v.append((center[0]+a,center[1]+b*c-h*s,center[2]+b*s+h*c))
        uv.append((a*20+.5,h*15+.5))
    f.extend(tuple(off+i for i in face) for face in
        [(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)])

def jepit(x,idx,warna):
    y=y_tali(x);z=z_tali(x)
    v=[];f=[];uv=[]
    # Dua rahang miring menggigit kain tepat di bawah tali.
    for s in [-1,1]:
        tambah_box(v,f,uv,(x,y+s*.006,z+.012),(.013,.006,.067),s*-.12)
    o=mesh("Jepitan_%02d"%idx,v,f,warna,uv)
    mod=o.modifiers.new("Tepi_Jepitan","BEVEL")
    mod.width=.0016;mod.segments=2
    o.modifiers.new("Normal","WEIGHTED_NORMAL")
    return o

def permukaan(nama,v,f,uv,mat,tebal=.002):
    o=mesh(nama,v,f,mat,uv,True)
    mod=o.modifiers.new("Ketebalan_Kain","SOLIDIFY")
    mod.thickness=tebal
    return o

def atas(nama,cx,width,length,mat,phase,kemeja=False):
    # Kulit depan dan belakang, sisi dan bahu dijahit. Ujung bawah terbuka.
    rows=[(1,.77),(.96,.79),(.82,.78),(.66,.77),(.48,.77),
          (.36,.78),(.34,1),(.18,1),(.08,.86),(0,.69)]
    cols=20;nr=len(rows);v=[];f=[];uv=[]
    for side in [-1,1]:
        for i,(down,w) in enumerate(rows):
            for j in range(cols+1):
                u=j/cols
                x=cx+(2*u-1)*width*.5*w
                top=z_tali(x)
                neck=.07*math.exp(-((u-.5)/.21)**2) if i==nr-1 else 0
                z=top-length*down-neck
                if down>.5:
                    z+=.014*math.sin(u*9+phase)*((down-.5)*2)
                y=y_tali(x)+side*(.009+.012*math.sin(math.pi*down))
                y+=down*(.043*math.sin(u*9+phase)+.016*math.sin(u*23-down*4))
                y+=.035*down*down*math.sin(phase)
                v.append((x,y,z))
                uv.append((u,down))
    stride=cols+1;off=nr*stride
    for side in range(2):
        for i in range(nr-1):
            for j in range(cols):
                a=side*off+i*stride+j
                face=(a,a+1,a+1+stride,a+stride)
                f.append(tuple(reversed(face)) if side==0 else face)
    for i in range(nr-1):
        for j in (0,cols):
            a=i*stride+j
            q=(a,a+stride,a+stride+off,a+off)
            f.append(tuple(reversed(q)) if j==0 else q)
    for j in range(cols):
        if j<6 or j>=14:
            a=(nr-1)*stride+j
            f.append((a,a+1,a+1+off,a+off))
    o=permukaan(nama,v,f,uv,mat,.0016)
    if kemeja:
        # Kerah terlipat dan deret kancing mengikuti permukaan depan.
        def depan(x,down):
            u=.5+(x-cx)/(width*.77)
            y=y_tali(x)-(.009+.012*math.sin(math.pi*down))
            y+=down*(.043*math.sin(u*9+phase)+.016*math.sin(u*23-down*4))
            y+=.035*down*down*math.sin(phase)
            return (x,y-.003,z_tali(x)-length*down)
        vv=[];ff=[];uu=[]
        for side in [-1,1]:
            a=len(vv)
            for dx,d in [(side*.009,.11),(side*.065,.025),(side*.083,.17),(side*.037,.23)]:
                x,y,z=depan(cx+dx,d)
                vv.append((x,y-.004,z))
                uu.append((dx/width+.5,d))
            ff.append((a,a+1,a+2,a+3))
        collar=permukaan("Kemeja_Kerah",vv,ff,uu,mat,.002)
        collar.parent=o
        # Semua koordinat pakaian berada dalam ruang root yang sama.
        for i in range(5):
            d=.25+i*.14
            x,y,z=depan(cx,d)
            button=tabung("Kemeja_Kancing_%02d"%i,[(x,y,z),(x,y-.003,z)],.0035,mat,10)
            button.parent=o
    return o

def celana(nama,cx,width,length,mat,phase):
    v=[];f=[];uv=[]
    # Kaki berupa tabung pipih dan berlipat, bertemu pada panel pinggang.
    for side in [-1,1]:
        off=len(v);n=16;rows=14
        for i in range(rows+1):
            t=i/rows
            mid=cx+side*width*(.23+.025*t)+.022*t*math.sin(phase)
            z=z_tali(cx)-length*(.21+.79*t)
            for j in range(n+1):
                a=TAU*j/n
                x=mid+width*(.235-.035*t)*math.cos(a)
                y=y_tali(cx)+.022*math.sin(a)+.034*t*math.sin(t*5+phase+side)
                z1=z+.006*t*math.cos(a*2+t*6)
                v.append((x,y,z1));uv.append((j/n,t))
                if i and j:
                    k=off+i*(n+1)+j
                    f.append(tuple(reversed((k-n-2,k-n-1,k,k-1))))
    off=len(v);cols=16
    for i in range(5):
        t=i/4
        for j in range(cols+1):
            u=j/cols
            x=cx+(u-.5)*width*(1-.07*t)
            y=y_tali(x)-.015+.011*math.sin(u*12+phase)
            z=z_tali(x)-length*.25*t
            v.append((x,y,z));uv.append((u,t*.25))
            if i and j:
                k=off+i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    return permukaan(nama,v,f,uv,mat,.002)

def kain_gantung(nama,cx,width,length,mat,phase):
    v=[];f=[];uv=[];cols=18;rows=16
    for i in range(rows+1):
        t=i/rows
        for j in range(cols+1):
            u=j/cols
            x=cx+(u-.5)*width+.017*t*t*math.sin(phase)
            y=y_tali(x)+.039*t*math.sin(u*12+phase)+.020*t*math.sin(t*5+phase)
            z=z_tali(x)-length*t+.014*t*t*math.sin(u*8+phase)
            v.append((x,y,z));uv.append((u,t))
            if i and j:
                k=i*(cols+1)+j
                f.append((k-cols-2,k-cols-1,k,k-1))
    return permukaan(nama,v,f,uv,mat,.003)

def buat():
    siapkan()
    bam=bahan("Bambu_Tua",(.30,.205,.085),.84,1,"bambu")
    ruas=bahan("Ruas_Bambu",(.23,.15,.063),.88,2,"bambu")
    rafia=bahan("Rafia_Biru_Pudar",(.035,.20,.24),.79,3)
    putih=bahan("Kaos_Putih_Kusam",(.48,.43,.33),.95,4,"kain")
    biru=bahan("Kemeja_Biru_Pudar",(.095,.18,.23),.94,5,"kain")
    hijau=bahan("Celana_Hijau_Tua",(.075,.105,.064),.95,6,"kain")
    abu=bahan("Celana_Abu",(.16,.155,.14),.95,7,"kain")
    merah=bahan("Handuk_Marun",(.25,.068,.056),.96,8,"handuk")
    sarung=bahan("Sarung_Tenun",(.13,.12,.075),.95,9,"sarung")
    peg=[bahan("Jepit_"+n,c,.78,10+i) for i,(n,c) in enumerate([
        ("Merah",(.32,.072,.05)),("Biru",(.055,.16,.23)),
        ("Hijau",(.07,.18,.10)),("Kuning",(.37,.27,.09))])]
    struktur(bam,ruas,rafia)
    atas("Kaos_Oblong",-1.68,.59,.63,putih,1)
    atas("Kemeja_Lengan_Pendek",-.97,.60,.68,biru,2,True)
    celana("Celana_Panjang",-.32,.39,.94,hijau,3)
    celana("Celana_Pendek",.26,.42,.44,abu,4)
    kain_gantung("Handuk",.88,.45,.65,merah,5)
    kain_gantung("Sarung",1.58,.60,.78,sarung,6)
    positions=[-1.68-.17,-1.68+.17,-.97-.17,-.97+.17,
               -.32-.15,-.32+.15,.26-.16,.26+.16,
               .88-.17,.88+.17,1.58-.23,1.58+.23]
    for i,x in enumerate(positions):
        jepit(x,i+1,peg[i%len(peg)])

def pusatkan_origin():
    # Pusatkan origin tiap mesh sambil mempertahankan posisi anak di ruang dunia.
    from mathutils import Matrix
    def proses(o):
        if o.type=="MESH" and len(o.data.vertices):
            pusat=sum((Vector(c) for c in o.bound_box),Vector())/8
            anak=list(o.children)
            o.data.transform(Matrix.Translation(-pusat))
            o.location+=pusat
            for child in anak:
                child.location-=pusat
        for child in list(o.children):
            proses(child)
    bpy.context.view_layer.update()
    for o in list(ROOT.children):
        proses(o)
    bpy.context.view_layer.update()

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"jemuran_baju_rafia.glb")
    hasil=bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur,export_format="GLB",
        export_apply=True,export_materials="EXPORT",export_yup=True,
        use_selection=False,collection=COL.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("SUKSES:",jalur,"Ukuran:",os.path.getsize(jalur),"byte")

if __name__=="__main__":
    buat()
    pusatkan_origin()
    ekspor()
