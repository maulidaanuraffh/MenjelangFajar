"""Kursi plastik kondangan | Menjelang Fajar
Blender 3.6+ | meter, depan -Y, dasar Z=0.
Pembuat: Callista Rahma Putri (251511004)
Jalankan: blender -b -P tools/blender/kursi_plastik_hijau.py
"""
import bpy
import math
import os
from pathlib import Path
from mathutils import Vector
import numpy as np

TAU=math.tau
COL=None
BAGIAN=[]

def folder_proyek():
    paths=list(Path(__file__).resolve().parents) if "__file__" in globals() else []
    paths.append(Path(r"D:\Coding\GitHub\MenjelangFajar-Baru"))
    for p in paths:
        if (p/"project.godot").is_file():
            return p
    raise RuntimeError("Root proyek dengan project.godot tidak ditemukan.")

def siapkan():
    global COL,BAGIAN
    lama=bpy.data.collections.get("Kursi_Plastik_Hijau")
    if lama:
        for o in list(lama.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(lama)
    COL=bpy.data.collections.new("Kursi_Plastik_Hijau")
    bpy.context.scene.collection.children.link(COL)
    BAGIAN=[]

def gambar(nama,rgb,noncolor=False):
    n=rgb.shape[0]
    pix=np.ones((n,n,4),dtype=np.float32)
    pix[:,:,:3]=np.clip(rgb,0,1)
    im=bpy.data.images.new(nama,width=n,height=n,alpha=True)
    im.colorspace_settings.name="Non-Color" if noncolor else "sRGB"
    im.pixels.foreach_set(pix.ravel())
    im.pack()
    return im

def plastik():
    # Variasi pigmen, debu dan gores halus dalam tekstur PBR terkemas.
    n=512
    rng=np.random.default_rng(32)
    y,x=np.mgrid[0:n,0:n]/n
    noise=rng.normal(0,.008,(n,n))
    for freq,amp in [(1,.027),(3,.019),(8,.009),(19,.004)]:
        for _ in range(4):
            a,b=rng.integers(-freq,freq+1,2)
            noise+=amp/4*np.sin(TAU*(a*x+b*y)+rng.uniform(0,TAU))
    scuff=np.zeros((n,n))
    for _ in range(65):
        cx,cy=rng.random(2)
        a=rng.uniform(-.7,.7)
        dx=(x-cx+.5)%1-.5
        dy=(y-cy+.5)%1-.5
        along=dx*math.cos(a)+dy*math.sin(a)
        cross=-dx*math.sin(a)+dy*math.cos(a)
        length=rng.uniform(.004,.043)
        width=rng.uniform(.0008,.0021)
        scuff+=rng.uniform(.03,.16)*np.exp(-(along/length)**4-(cross/width)**2)
    dust=np.zeros((n,n))
    for _ in range(24):
        cx,cy=rng.random(2)
        dx=(x-cx+.5)%1-.5;dy=(y-cy+.5)%1-.5
        dust+=rng.uniform(.01,.055)*np.exp(-(dx*dx+dy*dy)/rng.uniform(.0002,.004))
    col=np.power(np.array((.018,.092,.041)),1/2.2)
    rgb=col[None,None,:]*(1+noise[:,:,None]+scuff[:,:,None])
    rgb+=dust[:,:,None]*np.array((.40,.28,.13))[None,None,:]
    albedo=gambar("Hijau_Botol_Albedo",rgb)
    rough=np.clip(.46+noise*.8+scuff*1.1+dust*1.8,.36,.78)
    roughmap=gambar("Hijau_Botol_Roughness",np.repeat(rough[:,:,None],3,axis=2),True)
    height=noise*.07-scuff*.1
    dx=(np.roll(height,1,axis=1)-np.roll(height,-1,axis=1))*2
    dy=(np.roll(height,1,axis=0)-np.roll(height,-1,axis=0))*2
    normal=np.stack((dx,dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[:,:,None]
    normalmap=gambar("Hijau_Botol_Normal",normal*.5+.5,True)
    m=bpy.data.materials.new("Plastik_Hijau_Botol_Lama")
    m.diffuse_color=(.018,.092,.041,1)
    m.use_nodes=True
    nt=m.node_tree
    p=nt.nodes.get("Principled BSDF")
    for im,socket,loc in [(albedo,"Base Color",(-550,300)),(roughmap,"Roughness",(-550,30))]:
        t=nt.nodes.new("ShaderNodeTexImage")
        t.image=im;t.location=loc
        nt.links.new(t.outputs["Color"],p.inputs[socket])
    t=nt.nodes.new("ShaderNodeTexImage")
    t.image=normalmap;t.location=(-550,-240)
    normal=nt.nodes.new("ShaderNodeNormalMap")
    normal.inputs["Strength"].default_value=.3
    normal.location=(-240,-200)
    nt.links.new(t.outputs["Color"],normal.inputs["Color"])
    nt.links.new(normal.outputs["Normal"],p.inputs["Normal"])
    return m

def buat_mesh(nama,v,f):
    m=bpy.data.meshes.new(nama+"_Mesh")
    m.from_pydata(v,[],f)
    m.update()
    o=bpy.data.objects.new(nama,m)
    COL.objects.link(o)
    return o

def dudukan():
    # Cangkang dudukan melengkung, dengan bibir cetakan yang menurun.
    n=40;v=[];f=[]
    for layer in range(2):
        for i in range(n+1):
            b=2*i/n-1
            for j in range(n+1):
                a=2*j/n-1
                x=.205*a*math.sqrt(1-.23*b**8)
                y=.205*b*math.sqrt(1-.23*a**8)
                z=.449-.012*(1-a*a)*(1-b*b)
                z-=.015*max(0,(-b-.65)/.35)**2
                z+=.002*b
                if layer:
                    z-=.012+.024*max(abs(a),abs(b))**14
                v.append((x,y,z))
    count=(n+1)**2
    for i in range(n):
        for j in range(n):
            q=i*(n+1)+j
            face=(q,q+1,q+n+2,q+n+1)
            f.append(face)
            f.append(tuple(k+count for k in reversed(face)))
    edge=list(range(n+1))
    edge += [i*(n+1)+n for i in range(1,n+1)]
    edge += [n*(n+1)+j for j in range(n-1,-1,-1)]
    edge += [i*(n+1) for i in range(n-1,0,-1)]
    for i,a in enumerate(edge):
        b=edge[(i+1)%len(edge)]
        f.append((b,a,a+count,b+count))
    return buat_mesh("Cetakan_Dudukan",v,f)

def sandaran():
    # Permukaan punggung melengkung dengan ujung atas membulat.
    n=36;m=32;v=[];f=[]
    for layer in range(2):
        for i in range(m+1):
            t=i/m
            for j in range(n+1):
                u=2*j/n-1
                width=.165+.024*math.sin(t*math.pi/2)
                x=u*width
                y=.151+.073*t-.028*u*u-.082*max(0,1-t/.19)**3+layer*.014
                z=.414+.419*t-.030*abs(u)**7*t**5
                v.append((x,y,z))
    count=(m+1)*(n+1)
    for i in range(m):
        for j in range(n):
            q=i*(n+1)+j
            face=(q,q+1,q+n+2,q+n+1)
            f.append(face)
            f.append(tuple(k+count for k in reversed(face)))
    edge=list(range(n+1))
    edge += [i*(n+1)+n for i in range(1,m+1)]
    edge += [m*(n+1)+j for j in range(n-1,-1,-1)]
    edge += [i*(n+1) for i in range(m-1,0,-1)]
    for i,a in enumerate(edge):
        b=edge[(i+1)%len(edge)]
        f.append((b,a,a+count,b+count))
    o=buat_mesh("Cetakan_Sandaran",v,f)
    bpy.context.view_layer.objects.active=o
    o.select_set(True)
    # Celah horizontal tembus dengan ujung kapsul.
    for z,lebar in [(.525,.265),(.596,.279),(.667,.284),(.738,.273)]:
        r=.012
        outline=[]
        for j in range(17):
            a=-math.pi/2+math.pi*j/16
            outline.append((lebar/2-r+r*math.cos(a),z+r*math.sin(a)))
        for j in range(17):
            a=math.pi/2+math.pi*j/16
            outline.append((-lebar/2+r+r*math.cos(a),z+r*math.sin(a)))
        vv=[(x,y,zz) for y in [-.05,.40] for x,zz in outline]
        k=len(outline)
        ff=[tuple(range(k)),tuple(reversed(range(k,2*k)))]
        for j in range(k):
            q=(j+1)%k
            ff.append((j,j+k,q+k,q))
        cutter=buat_mesh("Potong_Sementara",vv,ff)
        mod=o.modifiers.new("Celah","BOOLEAN")
        mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
    return o

def kaki(sx,sy):
    # Kaki berongga, melebar ke luar dan menebal dekat dudukan.
    v=[];f=[];n=20
    for inner in [False,True]:
        for i in range(9):
            t=i/8
            z=.003+.427*t
            cx=sx*(.207-.057*t-.006*math.sin(math.pi*t))
            cy=sy*(.203-.057*t-.004*math.sin(math.pi*t))
            rx=.021+.017*t*t-(.007 if inner else 0)
            ry=.023+.016*t*t-(.007 if inner else 0)
            for j in range(n):
                a=TAU*j/n
                u=math.copysign(abs(math.cos(a))**.48,math.cos(a))
                w=math.copysign(abs(math.sin(a))**.48,math.sin(a))
                v.append((cx+rx*u,cy+ry*w,z))
    off=9*n
    for layer in range(2):
        for i in range(8):
            for j in range(n):
                a=layer*off+i*n+j;b=layer*off+i*n+(j+1)%n
                q=(a,b,b+n,a+n)
                f.append(q if layer==0 else tuple(reversed(q)))
    for j in range(n):
        k=(j+1)%n
        f.append((k,j,j+off,k+off))
        a=8*n+j;b=8*n+k
        f.append((a,b,b+off,a+off))
    return buat_mesh("Cetakan_Kaki_%d_%d"%(sx,sy),v,f)

def penguat(x):
    # Rusuk bawah menyatu dengan cangkang dudukan.
    yz=[(-.171,.426),(.173,.429),(.154,.396),(-.145,.402)]
    v=[(xx,y,z) for xx in (x-.004,x+.004) for y,z in yz]
    f=[(3,2,1,0),(4,5,6,7)]
    for i in range(4):
        j=(i+1)%4
        f.append((i,j,j+4,i+4))
    return buat_mesh("Rusuk_Bawah",v,f)

def satukan(parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    o=bpy.context.object
    o.name="Kursi_Plastik_Hijau"
    # Voxel union membaurkan semua sambungan seperti hasil cetakan.
    o.data.remesh_voxel_size=.0028
    bpy.ops.object.voxel_remesh()
    smooth=o.modifiers.new("Halus_Cetakan","SMOOTH")
    smooth.factor=1.15
    smooth.iterations=4
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    tris=sum(len(p.vertices)-2 for p in o.data.polygons)
    dec=o.modifiers.new("Optimasi_Game","DECIMATE")
    dec.ratio=min(1,38000/max(1,tris))
    bpy.ops.object.modifier_apply(modifier=dec.name)
    # Pindahkan dasar ke Z=0 dengan origin di tengah bawah.
    low=min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices:
        v.co.z-=low
    o.data.update()
    return o

def pasang_material(o,mat):
    o.data.materials.clear()
    o.data.materials.append(mat)
    # UV proyeksi kotak berskala nyata untuk tekstur plastik.
    while o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])
    uv=o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        p.use_smooth=True
        axis=max(range(3),key=lambda a:abs(p.normal[a]))
        axes=[(1,2),(0,2),(0,1)][axis]
        for li in p.loop_indices:
            v=o.data.vertices[o.data.loops[li].vertex_index].co
            uv.data[li].uv=(v[axes[0]]*2.8+.13,v[axes[1]]*2.8+.27)

def buat():
    siapkan()
    mat=plastik()
    parts=[dudukan(),sandaran()]
    parts.extend(kaki(sx,sy) for sx in [-1,1] for sy in [-1,1])
    parts.extend(penguat(x) for x in [-.09,.09])
    o=satukan(parts)
    pasang_material(o,mat)
    return o

def ekspor():
    folder=folder_proyek()/"assets"/"models"
    os.makedirs(folder,exist_ok=True)
    jalur=str(folder/"kursi_plastik_hijau.glb")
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
