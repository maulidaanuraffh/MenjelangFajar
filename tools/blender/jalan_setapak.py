"""Jalan setapak tanah | Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | meter, panjang mengikuti X, origin di tengah jalur.
Jalankan: blender -b -P tools/blender/jalan_setapak.py
Output: assets/models/jalan_setapak.glb
"""
import bpy
import bmesh
import math
import os
import random
from pathlib import Path
from mathutils import Vector, noise
import numpy as np

TAU=math.tau
PANJANG=8.0
COL=None
ROOT=None
RNG=random.Random(251511004)
JEJAK=[]

def bersihkan_adegan():
    # Hanya koleksi aset ini yang diganti saat skrip dijalankan ulang.
    old=bpy.data.collections.get("Jalan_Setapak")
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(old)

def folder_skrip():
    if "__file__" in globals() and os.path.isfile(__file__):
        return os.path.dirname(os.path.abspath(__file__))
    sd=getattr(bpy.context,"space_data",None)
    teks=getattr(sd,"text",None)
    if teks and teks.filepath:
        return os.path.dirname(bpy.path.abspath(teks.filepath))
    return ""

def folder_proyek():
    folder=folder_skrip()
    if folder:
        p=Path(folder).resolve()
        for k in [p,*p.parents]:
            if (k/"project.godot").is_file():
                return k
    p=Path(r"D:\Coding\GitHub\MenjelangFajar")
    if (p/"project.godot").is_file():
        return p
    raise RuntimeError("Root proyek tidak ditemukan.")

def siapkan():
    global COL,ROOT,JEJAK
    bersihkan_adegan()
    RNG.seed(251511004)
    COL=bpy.data.collections.new("Jalan_Setapak")
    bpy.context.scene.collection.children.link(COL)
    ROOT=bpy.data.objects.new("Jalan_Setapak_Root",None)
    COL.objects.link(ROOT)
    ROOT.empty_display_size=.15
    JEJAK=[]
    for i in range(13):
        x=-3.45+i*.55
        lateral=(.105 if i%2 else -.105)+RNG.uniform(-.035,.035)
        sudut=(.10 if i%2 else -.10)+RNG.uniform(-.055,.055)
        JEJAK.append((x,lateral,sudut))

def mesh_baru(nama,v,f,mats,indeks=None,uv=None,smooth=False):
    me=bpy.data.meshes.new(nama+"_Mesh")
    me.from_pydata(v,[],f)
    me.update()
    for m in mats:
        me.materials.append(m)
    obj=bpy.data.objects.new(nama,me)
    COL.objects.link(obj)
    obj.parent=ROOT
    if uv is not None:
        layer=me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        p.use_smooth=smooth
        if indeks is not None:
            p.material_index=indeks[p.index]
        if uv is not None:
            for li in p.loop_indices:
                layer.data[li].uv=uv[me.loops[li].vertex_index]
    return obj

def gambar(nama,rgb,data=False):
    h,w,_=rgb.shape
    pix=np.ones((h,w,4),dtype=np.float32)
    pix[:,:,:3]=np.clip(rgb,0,1)
    im=bpy.data.images.new(nama,width=w,height=h,alpha=True)
    im.colorspace_settings.name="Non-Color" if data else "sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    return im

def bahan_polos(nama,warna):
    m=bpy.data.materials.new(nama)
    m.diffuse_color=(*warna,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*warna,1)
    p.inputs["Roughness"].default_value=.93
    return m

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def noise_peta(rng,w,h,nx,ny):
    # Value noise bilinear dengan interpolasi halus, tanpa berkas eksternal.
    grid=rng.random((ny+1,nx+1),dtype=np.float32)
    x=np.linspace(0,nx,w,endpoint=False,dtype=np.float32)
    y=np.linspace(0,ny,h,endpoint=False,dtype=np.float32)
    ix=x.astype(int);iy=y.astype(int)
    u=x-ix;v=y-iy
    u=(u*u*(3-2*u))[None,:]
    v=(v*v*(3-2*v))[:,None]
    a=grid[iy[:,None],ix[None,:]]
    b=grid[iy[:,None],ix[None,:]+1]
    c=grid[iy[:,None]+1,ix[None,:]]
    d=grid[iy[:,None]+1,ix[None,:]+1]
    return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v

def retak_peta(rng,w,h,warp):
    # Batas sel yang terdistorsi dipakai hanya di petak tanah kering.
    x=np.linspace(0,88,w,endpoint=False)[None,:]+(warp-.5)*.65
    y=np.linspace(0,24,h,endpoint=False)[:,None]+(np.roll(warp,27,axis=1)-.5)*.65
    ix=np.floor(x).astype(int);iy=np.floor(y).astype(int)
    fx=x-ix;fy=y-iy
    points=rng.random((28,92,2),dtype=np.float32)
    first=np.full((h,w),100.0,dtype=np.float32)
    second=first.copy()
    for dy in [-1,0,1]:
        for dx in [-1,0,1]:
            pt=points[(iy+dy)%28,(ix+dx)%92]
            dist=(dx+pt[:,:,0]-fx)**2+(dy+pt[:,:,1]-fy)**2
            second=np.minimum(second,np.maximum(first,dist))
            first=np.minimum(first,dist)
    return 1-smooth(.012,.055,np.sqrt(second)-np.sqrt(first))

def material_tanah():
    rng=np.random.default_rng(17)
    w=2048;h=512
    n0=noise_peta(rng,w,h,9,3)
    n1=noise_peta(rng,w,h,28,8)
    n2=noise_peta(rng,w,h,85,24)
    n3=noise_peta(rng,w,h,250,72)
    n4=noise_peta(rng,w,h,690,200)
    n5=rng.random((h,w),dtype=np.float32)
    v=np.linspace(-1,1,h,dtype=np.float32)[:,None]
    x=np.linspace(-4,4,w,dtype=np.float32)[None,:]
    lateral=v*1.05
    jalur=np.exp(-((v-.055*np.sin(x*2))/.52)**4)
    retak=retak_peta(rng,w,h,n2)*smooth(.56,.78,n0*.55+n1*.45)
    jejak=np.zeros((h,w),dtype=np.float32)
    for cx,cy,a in JEJAK:
        xx=(x-cx)*math.cos(a)+(lateral-cy)*math.sin(a)
        yy=-(x-cx)*math.sin(a)+(lateral-cy)*math.cos(a)
        depan=np.exp(-((xx-.036)/.083)**4-(yy/.047)**4)
        tumit=np.exp(-((xx+.083)/.042)**4-(yy/.034)**4)
        jejak=np.maximum(jejak,np.maximum(depan,tumit))
    jejak*=.55+.45*n2
    variasi=(n0-.5)*.16+(n1-.5)*.12+(n2-.5)*.085+(n3-.5)*.060
    variasi+=(n4-.5)*.065+(n5-.5)*.032
    dasar=np.array((.365,.255,.174),dtype=np.float32)[None,None,:]
    rgb=dasar+variasi[:,:,None]*np.array((1,.78,.57))[None,None,:]
    rgb=rgb+jalur[:,:,None]*np.array((.025,.018,.011))[None,None,:]
    rgb+=((n1-.5)*.04)[:,:,None]*np.array((.5,-.2,-.35))[None,None,:]
    rgb*=1-(retak*.19+jejak*.16)[:,:,None]
    # Bintik mineral kecil dan tanah kelabu.
    mineral=smooth(.80,.96,n4)*.045
    rgb+=mineral[:,:,None]*np.array((.65,.75,.8))[None,None,:]
    albedo=gambar("Tanah_Jalur_Albedo",rgb)
    height=(n2-.5)*.0035+(n3-.5)*.002+(n4-.5)*.0013+(n5-.5)*.0005
    height-=retak*.0018+jejak*.002
    dy,dx=np.gradient(height,2.1/(h-1),8/(w-1))
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[:,:,None]
    nm=gambar("Tanah_Jalur_Normal",normal*.5+.5,True)
    m=bahan_polos("Tanah_Padat_Usang",(.14,.085,.045))
    nt=m.node_tree
    p=nt.nodes.get("Principled BSDF")
    tex=nt.nodes.new("ShaderNodeTexImage");tex.image=albedo;tex.location=(-550,200)
    nt.links.new(tex.outputs["Color"],p.inputs["Base Color"])
    texn=nt.nodes.new("ShaderNodeTexImage");texn.image=nm;texn.location=(-550,-100)
    n=nt.nodes.new("ShaderNodeNormalMap");n.inputs["Strength"].default_value=.65
    nt.links.new(texn.outputs["Color"],n.inputs["Color"])
    nt.links.new(n.outputs["Normal"],p.inputs["Normal"])
    return m

def pusat(x):
    t=(x+4)/8
    return .24*math.sin(TAU*t)+.075*math.sin(2*TAU*t)

def lebar(x,side=1):
    # Kedua tepi memiliki lekuk yang berbeda dan tidak sejajar sempurna.
    sisi=4.7 if side>=0 else 11.3
    return (1.04+.12*noise.noise(Vector((x*1.25,sisi,2.7)))
            +.045*noise.noise(Vector((x*5.3,sisi,8.1))))

def tinggi(x,v):
    # v=-1..1 melintang. Tepi turun agar mudah menyatu dengan medan.
    a=abs(v)
    fade=max(0,min(1,(1-a)/.17))
    fade=fade*fade*(3-2*fade)
    n=noise.noise(Vector((x*1.8,v*2.5,2.1)))
    n2=noise.noise(Vector((x*6.2,v*7.5,5.7)))
    z=.025+.016*n+.006*n2
    z-=.017*math.exp(-(v/.48)**4)
    z+=.020*math.exp(-((a-.73)/.19)**2)
    lateral=v*1.05
    for cx,cy,ang in JEJAK:
        if abs(x-cx)>.22:
            continue
        xx=(x-cx)*math.cos(ang)+(lateral-cy)*math.sin(ang)
        yy=-(x-cx)*math.sin(ang)+(lateral-cy)*math.cos(ang)
        depan=math.exp(-min(80,(xx-.036)**4/.083**4+(yy/.047)**4))
        tumit=math.exp(-min(80,(xx+.083)**4/.042**4+(yy/.034)**4))
        z-=.008*max(depan,tumit)
    return -.012*(1-fade)+z*fade

def buat_jalan(mat,alas):
    nx=240;ny=64
    v=[];f=[];uv=[]
    for i in range(nx+1):
        x=-4+8*i/nx
        for j in range(ny+1):
            t=j/ny
            s=2*t-1
            y=pusat(x)+s*lebar(x,s)
            v.append((x,y,tinggi(x,s)))
            uv.append((i/nx,t))
            if i and j:
                q=i*(ny+1)+j
                f.append((q-ny-2,q-1,q,q-ny-1))
    mesh_baru("Jalan_Tanah_Surface",v,f,[mat],uv=uv,smooth=True)
    # Dinding tipis dan dasar tertutup mengikuti batas permukaan.
    edge=[i*(ny+1) for i in range(nx+1)]
    edge += [nx*(ny+1)+j for j in range(1,ny+1)]
    edge += [i*(ny+1)+ny for i in range(nx-1,-1,-1)]
    edge += [j for j in range(ny-1,0,-1)]
    vv=[v[k] for k in edge]
    n=len(vv)
    vv += [(x,y,-.035) for x,y,z in vv]
    ff=[]
    for i in range(n):
        j=(i+1)%n
        ff.append((j,i,i+n,j+n))
    ff.append(tuple(reversed(range(n,2*n))))
    mesh_baru("Jalan_Tanah_Base",vv,ff,[alas])

def data_mesh(nama,v,f,mats,idx=None):
    me=bpy.data.meshes.new(nama)
    me.from_pydata(v,[],f)
    me.update()
    for m in mats:
        me.materials.append(m)
    if idx:
        for p in me.polygons:
            p.material_index=idx[p.index]
    return me

def instance(nama,me,x,v,skala,rot):
    o=bpy.data.objects.new(nama,me)
    COL.objects.link(o)
    o.parent=ROOT
    o.location=(x,pusat(x)+v*lebar(x,v),tinggi(x,v))
    o.scale=skala
    o.rotation_euler.z=rot
    return o

def batu_jenis(mats):
    hasil=[]
    for i in range(8):
        bm=bmesh.new()
        bmesh.ops.create_icosphere(bm,subdivisions=2 if i<4 else 1,radius=1)
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        v=[]
        for p in bm.verts:
            co=p.co.copy()
            co*=RNG.uniform(.77,1.20)
            co.x+=.10*co.z
            v.append(tuple(co))
        f=[tuple(vv.index for vv in face.verts) for face in bm.faces]
        bm.free()
        hasil.append(data_mesh("Batu_Varian_%02d"%i,v,f,[mats[i%len(mats)]]))
    return hasil

def buat_batu(mats):
    variants=batu_jenis(mats)
    # Gugus kerikil kecil di pinggir dan beberapa batu tertanam di jalur.
    for i in range(120):
        x=RNG.uniform(-3.9,3.9)
        v=RNG.choice([-1,1])*RNG.uniform(.52,.94) if RNG.random()<.76 else RNG.uniform(-.55,.55)
        r=RNG.uniform(.011,.033)
        o=instance("Jalan_Kerikil_%02d"%(i+1),RNG.choice(variants[4:]),x,v,
            (r*RNG.uniform(.8,1.5),r,r*RNG.uniform(.35,.67)),RNG.random()*TAU)
        o.location.z-=r*.16
    for i in range(26):
        x=RNG.uniform(-3.8,3.8)
        v=RNG.choice([-1,1])*RNG.uniform(.65,.91)
        r=RNG.uniform(.038,.083)
        o=instance("Jalan_Batu_%02d"%(i+1),RNG.choice(variants[:4]),x,v,
            (r*RNG.uniform(.8,1.45),r*RNG.uniform(.7,1.15),r*RNG.uniform(.4,.75)),RNG.random()*TAU)
        o.location.z-=r*.19

def rumput_varian(mats):
    hasil=[]
    for k in range(7):
        v=[];f=[];idx=[]
        for j in range(RNG.randint(12,19)):
            a=RNG.random()*TAU
            ux,uy=math.cos(a),math.sin(a)
            tx,ty=-uy,ux
            base=RNG.uniform(0,.035)
            high=RNG.uniform(.075,.18)
            bend=RNG.uniform(.025,.075)
            width=RNG.uniform(.004,.009)
            off=len(v)
            for t in [0,.42,.76,1]:
                cx=ux*(base+bend*t*t)
                cy=uy*(base+bend*t*t)
                z=high*t
                w=width*(1-t)**.7
                v.extend([(cx+tx*w,cy+ty*w,z),(cx-tx*w,cy-ty*w,z)])
            mi=RNG.choices(range(len(mats)),weights=[5,3,2])[0]
            for q in range(3):
                p=off+q*2
                f.append((p,p+1,p+3,p+2));idx.append(mi)
        hasil.append(data_mesh("Rumpun_Rumput_%02d"%k,v,f,mats,idx))
    return hasil

def tanaman_varian(mats):
    v=[];f=[];idx=[]
    for j in range(9):
        a=j*TAU/9+RNG.uniform(-.2,.2)
        ux,uy=math.cos(a),math.sin(a)
        tx,ty=-uy,ux
        length=RNG.uniform(.07,.15)
        high=RNG.uniform(.055,.13)
        off=len(v)
        v.append((0,0,0))
        for t,w in [(.35,.014),(.70,.023),(1,0)]:
            x=ux*length*t;y=uy*length*t
            z=high*math.sin(t*math.pi*.62)
            v.extend([(x+tx*w,y+ty*w,z),(x,y,z+.007*math.sin(t*math.pi)),
                      (x-tx*w,y-ty*w,z)])
        f.extend([(off,off+1,off+2),(off,off+2,off+3)])
        idx.extend([j%len(mats)]*2)
        for k in range(2):
            p=off+1+k*3
            f.extend([(p,p+3,p+4,p+1),(p+1,p+4,p+5,p+2)])
            idx.extend([j%len(mats)]*2)
    return data_mesh("Tanaman_Liar",v,f,mats,idx)

def daun_varian(mats):
    hasil=[]
    for k in range(4):
        v=[];f=[]
        for t,w in [(0,0),(.25,.31),(.58,.40),(.84,.23),(1,0)]:
            y=t-.5
            z=.13*math.sin(t*math.pi)+.045*math.sin(t*7+k)
            v.extend([(-w,y,z),(0,y,z+.06*math.sin(t*math.pi)),(w,y,z)])
        for i in range(4):
            p=i*3
            f.extend([(p,p+3,p+4,p+1),(p+1,p+4,p+5,p+2)])
        hasil.append(data_mesh("Daun_Kering_Varian_%d"%k,v,f,[mats[k%len(mats)]]))
    return hasil

def buat_vegetasi(hijau,daun):
    rumput=rumput_varian(hijau)
    for i in range(145):
        # Rumpun tumbuh berkelompok di kedua sisi, tidak menutupi lintasan.
        anchor=RNG.choice([-3.7,-2.5,-1.15,.15,1.45,2.7,3.7])
        x=max(-3.95,min(3.95,anchor+RNG.gauss(0,.23)))
        v=RNG.choice([-1,1])*RNG.uniform(.68,.99)
        s=RNG.uniform(.65,1.18)
        o=instance("Jalan_Rumput_%02d"%(i+1),RNG.choice(rumput),x,v,(s,s,s),RNG.random()*TAU)
        o.location.z-=.013
    kecil=tanaman_varian(hijau)
    for i in range(13):
        x=RNG.uniform(-3.8,3.8)
        v=RNG.choice([-1,1])*RNG.uniform(.75,.94)
        s=RNG.uniform(.62,1.1)
        o=instance("Jalan_Tanaman_Liar_%02d"%(i+1),kecil,x,v,(s,s,s),RNG.random()*TAU)
        o.location.z-=.009
    leaves=daun_varian(daun)
    for i in range(34):
        x=RNG.uniform(-3.9,3.9)
        v=RNG.uniform(-.85,.85)
        size=RNG.uniform(.045,.095)
        o=instance("Jalan_Daun_Kering_%02d"%(i+1),RNG.choice(leaves),x,v,
                   (size*.70,size,size),RNG.random()*TAU)
        o.location.z+=.0015

def buat():
    siapkan()
    tanah=material_tanah()
    alas=bahan_polos("Tanah_Tepi",(.13,.077,.041))
    buat_jalan(tanah,alas)
    batu=[bahan_polos("Batu_Abu",(.17,.16,.14)),
          bahan_polos("Batu_Coklat_Abu",(.21,.17,.12)),
          bahan_polos("Batu_Gelap",(.105,.105,.094))]
    hijau=[bahan_polos("Rumput_Hijau_Kusam",(.105,.15,.057)),
           bahan_polos("Rumput_Kuning_Hijau",(.19,.20,.073)),
           bahan_polos("Rumput_Coklat",(.21,.15,.065))]
    daun=[bahan_polos("Daun_Coklat_Tua",(.16,.078,.029)),
          bahan_polos("Daun_Kuning_Kering",(.27,.16,.056))]
    buat_batu(batu)
    buat_vegetasi(hijau,daun)

def ekspor(nama_berkas):
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/nama_berkas)
    hasil=bpy.ops.export_scene.gltf(filepath=jalur,export_format="GLB",
        export_apply=True,export_materials="EXPORT",export_yup=True,
        export_copyright="Pembuat: Callista Rahma Putri (251511004)",
        use_selection=False,collection=COL.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("SUKSES:",jalur,"Ukuran:",os.path.getsize(jalur),"byte")

if __name__=="__main__":
    buat()
    ekspor("jalan_setapak.glb")
