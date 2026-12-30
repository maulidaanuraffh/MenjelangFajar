"""Sprite pendopo kayu | Menjelang Fajar
Tampak kanan 45 derajat, elevasi sekitar 6 derajat, PNG transparan.
Jalankan: blender -b -P tools/blender/saung_pendopo_2d.py
"""
import bpy
import math
import random
import os
from pathlib import Path
from mathutils import Vector

R=random.Random(241230)
TAU=math.tau

def bahan(nama,col,rough=.85,grain=None):
    m=bpy.data.materials.new(nama)
    m.diffuse_color=(*col,1)
    m.use_nodes=True
    nt=m.node_tree
    p=nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value=rough
    p.inputs["Base Color"].default_value=(*col,1)
    if grain:
        tex=nt.nodes.new("ShaderNodeTexCoord")
        mul=nt.nodes.new("ShaderNodeVectorMath");mul.operation="MULTIPLY"
        mul.inputs[1].default_value=grain
        nt.links.new(tex.outputs["Object"],mul.inputs[0])
        noise=nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=3.2
        noise.inputs["Detail"].default_value=3
        noise.inputs["Roughness"].default_value=.7
        nt.links.new(mul.outputs[0],noise.inputs["Vector"])
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=.18
        ramp.color_ramp.elements[0].color=(*(c*.70 for c in col),1)
        ramp.color_ramp.elements[1].position=.82
        ramp.color_ramp.elements[1].color=(*(min(1,c*1.28) for c in col),1)
        nt.links.new(noise.outputs["Fac"],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],p.inputs["Base Color"])
        bump=nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=.17
        bump.inputs["Distance"].default_value=.008
        nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def kotak(nama,pos,dim,mat,bevel=.012):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    o=bpy.context.object;o.name=nama
    o.scale=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if bevel:
        b=o.modifiers.new("Tepi","BEVEL");b.width=bevel;b.segments=2
        o.modifiers.new("Normal","WEIGHTED_NORMAL")
    return o

def balok(nama,a,b,lebar,mat):
    a=Vector(a);b=Vector(b)
    o=kotak(nama,(a+b)/2,(lebar,lebar,(b-a).length),mat,min(.012,lebar*.12))
    o.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
    return o

def mesh(nama,v,f,mats,idx=None,smooth=False):
    me=bpy.data.meshes.new(nama+"_Mesh")
    me.from_pydata(v,[],f);me.update()
    o=bpy.data.objects.new(nama,me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    for p in me.polygons:
        p.use_smooth=smooth
        if idx: p.material_index=idx[p.index]
    return o

def pipa(nama,pts,r,mat):
    c=bpy.data.curves.new(nama,"CURVE");c.dimensions="3D"
    c.resolution_u=2;c.bevel_depth=r;c.bevel_resolution=2
    c.resolution_u=2
    s=c.splines.new("POLY");s.points.add(len(pts)-1)
    for p,co in zip(s.points,pts): p.co=(*co,1)
    c.use_fill_caps=True
    o=bpy.data.objects.new(nama,c)
    bpy.context.scene.collection.objects.link(o)
    c.materials.append(mat)
    return o

def rangka():
    kayu=bahan("Kayu_Tua",(.18,.072,.026),.85,(18,18,1.5))
    gelap=bahan("Kayu_Gelap",(.105,.038,.013),.88,(18,18,1.8))
    papan=bahan("Papan_Lantai",(.23,.105,.041),.86,(1.5,20,20))
    papan2=bahan("Papan_Lapuk",(.19,.081,.028),.90,(1.8,22,20))
    batu=bahan("Umpak_Batu",(.14,.13,.11),.97,(7,7,7))
    for x in [-2.12,0,2.12]:
        for y in [-1.58,1.58]:
            kotak("Umpak", (x,y,.12),(.38,.38,.24),batu,.035)
    for x in [-2.12,2.12]:
        kotak("Umpak",(x,0,.12),(.38,.38,.24),batu,.035)
    for y in [-1.68,0,1.68]:
        balok("Balok_Dasar",(-2.32,y,.38),(2.32,y,.38),.18,gelap)
    for x in [-2.2,-1.1,0,1.1,2.2]:
        balok("Gelagar",(x,-1.85,.46),(x,1.85,.46),.12,kayu)
    for j in range(22):
        y=-1.82+(j+.5)*3.64/22
        kotak("Papan_Lantai_%02d"%j,(0,y,.555),(4.72,3.64/22-.006,.075),
              papan if R.random()<.70 else papan2,.007)
    pos=[(x,y) for x in [-2.12,0,2.12] for y in [-1.58,1.58]]
    pos += [(-2.12,0),(2.12,0)]
    for i,(x,y) in enumerate(pos):
        balok("Tiang_Luar_%02d"%i,(x,y,.57),(x,y,2.69),.155,kayu)
        kotak("Kepala_Tiang",(x,y,2.53),(.22,.22,.14),gelap)
        # Siku kayu menyangga balok atas.
        if abs(x)>2:
            balok("Siku_Tiang",(x,y,2.12),(x-math.copysign(.43,x),y,2.60),.075,kayu)
    for y in [-1.58,1.58]:
        balok("Balok_Panjang",(-2.38,y,2.66),(2.38,y,2.66),.20,gelap)
    for x in [-2.12,2.12]:
        balok("Balok_Melintang",(x,-1.86,2.65),(x,1.86,2.65),.18,kayu)
    # Saka guru dan balok inti yang menyangga tingkat atas.
    for x in [-.96,.96]:
        for y in [-.70,.70]:
            balok("Saka_Guru",(x,y,.59),(x,y,3.51),.18,kayu)
    for y in [-.70,.70]:
        balok("Tumpang_Sari",(-1.40,y,3.39),(1.40,y,3.39),.18,gelap)
    for x in [-1.0,1.0]:
        balok("Tumpang_Sari",(x,-1.03,3.48),(x,1.03,3.48),.15,kayu)
    # Pagar rendah di belakang, bagian depan tetap terbuka.
    for z in [.78,1.12]:
        balok("Pagar_Belakang",(-2.12,1.58,z),(2.12,1.58,z),.065,kayu)
    for x in [-2.12,2.12]:
        for z in [.78,1.12]:
            balok("Pagar_Sisi",(x,.05,z),(x,1.58,z),.065,kayu)
    for i in range(3):
        y=-1.91-(i+.5)*.28
        z=.49-i*.155
        kotak("Anak_Tangga_%d"%i,(0,y,z),(1.28,.30,.075),papan,.008)
    for x in [-.49,.49]:
        balok("Penyangga_Tangga",(x,-2.72,.07),(x,-1.90,.49),.10,gelap)
    return kayu,gelap

def titik_atap(a,b,A,B,z,h,t,s,u):
    # Cincin persegi panjang menyusut menuju puncak, dengan ujung eave naik.
    x=a*(1-t)+A*t;y=b*(1-t)+B*t
    corners=[(-x,-y),(x,-y),(x,y),(-x,y)]
    p=corners[s];q=corners[(s+1)%4]
    xx=p[0]*(1-u)+q[0]*u;yy=p[1]*(1-u)+q[1]*u
    zz=z+h*t**1.32+.09*(1-t)**3*abs(2*u-1)**6
    return (xx,yy,zz)

def atap(nama,a,b,A,B,z,h,tiles,gelap):
    v=[];f=[]
    for s in range(4):
        off=len(v);nt=14;nu=24
        for i in range(nt+1):
            for j in range(nu+1):
                v.append(titik_atap(a,b,A,B,z,h,i/nt,s,j/nu))
                if i and j:
                    q=off+i*(nu+1)+j
                    f.append((q-nu-2,q-nu-1,q,q-1))
    o=mesh(nama+"_Dasar",v,f,[gelap])
    sol=o.modifiers.new("Tebal_Atap","SOLIDIFY");sol.thickness=.045
    v=[];f=[];idx=[]
    courses=12 if h>.8 else 8
    for s in range(4):
        for row in range(courses):
            t0=row/courses;t1=min(1,(row+1.05)/courses)
            span=2*((a if s%2==0 else b)*(1-t0)+(A if s%2==0 else B)*t0)
            count=max(2,round(span/.23))
            shift=.5 if row%2 else 0
            cuts=[0]+[(j+shift)/count for j in range(1,count) if (j+shift)/count<1]+[1]
            for u0,u1 in zip(cuts,cuts[1:]):
                u0+=.0018;u1-=.0018
                off=len(v)
                for it in range(3):
                    t=t0+(t1-t0)*it/2
                    for j in range(5):
                        u=u0+(u1-u0)*j/4
                        x,y,zz=titik_atap(a,b,A,B,z,h,t,s,u)
                        zz+=.013+.010*math.sin(math.pi*j/4)+.005*(1-it/2)
                        v.append((x,y,zz))
                        if it and j:
                            q=off+it*5+j
                            f.append((q-6,q-5,q,q-1))
                            idx.append(0)
                mi=R.choices(range(len(tiles)),weights=[5,3,2,1])[0]
                idx[-8:]=[mi]*8
    mesh(nama+"_Genteng",v,f,tiles,idx,True)
    # Lis dan nok di keempat sudut mengikuti bentuk atap.
    for s in range(4):
        pts=[titik_atap(a,b,A,B,z,h,0,s,j/24) for j in range(25)]
        pipa(nama+"_Lis",[(x,y,zz-.025) for x,y,zz in pts],.038,gelap)
        pts=[titik_atap(a,b,A,B,z,h,j/20,s,0) for j in range(21)]
        pipa(nama+"_Nok_Sudut",[(x,y,zz+.031) for x,y,zz in pts],.047,tiles[1])

def buat():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    kayu,gelap=rangka()
    tiles=[bahan("Genteng_"+str(i),c,.91,(8,8,8)) for i,c in enumerate([
        (.23,.090,.042),(.27,.111,.050),(.19,.067,.032),(.30,.127,.062)])]
    atap("Atap_Bawah",2.92,2.33,1.58,1.18,2.69,.64,tiles,gelap)
    kotak("Dinding_Tingkat",(0,0,3.37),(3.08,2.26,.22),gelap,.015)
    for y in [-1.15,1.15]:
        for j in range(19):
            x=-1.44+j*.16
            balok("Kisi_Tingkat",(x,y,3.29),(x,y,3.48),.035,kayu)
    atap("Atap_Atas",1.77,1.36,.46,.055,3.49,1.04,tiles,gelap)
    pipa("Nok_Puncak",[(-.64,0,4.56),(-.46,0,4.57),(.46,0,4.57),(.64,0,4.56)],.065,tiles[1])
    return gelap

def render():
    scene=bpy.context.scene
    camdata=bpy.data.cameras.new("Kamera_45_Kanan")
    cam=bpy.data.objects.new("Kamera_45_Kanan",camdata)
    scene.collection.objects.link(cam)
    target=Vector((0,-.12,2.15))
    cam.location=target+Vector((8,-8,1.25))
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    camdata.type="ORTHO"
    right=cam.rotation_euler.to_matrix() @ Vector((1,0,0))
    up=cam.rotation_euler.to_matrix() @ Vector((0,1,0))
    # Proyeksikan geometri hasil evaluasi agar framing mengikuti bentuk aktual.
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    xs=[];ys=[]
    for o in list(scene.objects):
        if o.type not in {"MESH","CURVE"}:
            continue
        oe=o.evaluated_get(deps)
        me=oe.to_mesh()
        if me:
            for vert in me.vertices:
                p=oe.matrix_world @ vert.co
                xs.append((p-target).dot(right))
                ys.append((p-target).dot(up))
        oe.to_mesh_clear()
    cam.location+=right*((min(xs)+max(xs))/2)+up*((min(ys)+max(ys))/2)
    camdata.ortho_scale=max(max(xs)-min(xs),(max(ys)-min(ys))*1.5)*1.12
    scene.camera=cam
    for nama,loc,power,size in [("Utama",(-4,-6,9),1300,7),("Isi",(5,2,7),650,6)]:
        ld=bpy.data.lights.new(nama,"AREA");ld.energy=power;ld.size=size
        o=bpy.data.objects.new(nama,ld);scene.collection.objects.link(o)
        o.location=loc
        o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
    if not scene.world: scene.world=bpy.data.worlds.new("World")
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.55,.55,.55,1)
    bg.inputs["Strength"].default_value=.65
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU";scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED";scene.render.threads=8
    scene.render.resolution_x=1536;scene.render.resolution_y=1024
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.use_stamp=False
    root=Path(__file__).resolve().parents[2]
    if not (root/"project.godot").exists():
        raise RuntimeError("Root proyek tidak ditemukan.")
    out=root/"assets"/"images"/"saung_pendopo.png"
    os.makedirs(out.parent,exist_ok=True)
    scene.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
    if not out.is_file() or out.stat().st_size==0:
        raise RuntimeError("Render gagal.")
    print("SUKSES:",out)

if __name__=="__main__":
    buat()
    render()
