"""
Dupa Tradisional · Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | Meter, Z ke atas, origin di tengah dasar wadah.
Jalankan: blender --background --python tools/blender/dupa.py
Output: assets/models/dupa.glb
"""

import math
import os

import bpy
import numpy as np
from mathutils import Vector

TAU = math.tau
KOLEKSI = None


def folder_proyek():
    sumber = [globals().get("__file__")]
    sumber.extend(bpy.path.abspath(t.filepath) for t in bpy.data.texts
                  if t.filepath and os.path.basename(t.filepath).lower() == "dupa.py")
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


def material(nama, warna, kasar, emisi=None, kuat=0, alpha=1):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, alpha)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Alpha"].default_value = alpha
    if emisi:
        e = p.inputs.get("Emission Color") or p.inputs.get("Emission")
        e.default_value = (*emisi, 1)
        p.inputs["Emission Strength"].default_value = kuat
    if alpha < 1:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        mat.use_backface_culling = False
    return mat


def tekstur_butir(mat, nama, warna, seed):
    # Variasi bubuk/gerabah dibuat sebagai gambar agar ikut tertanam di GLB.
    n = 256
    y,x = np.mgrid[0:n,0:n].astype(np.float32)/n
    rng = np.random.default_rng(seed)
    noise = (0.035*np.sin(TAU*(5*x+3*y))*np.cos(TAU*(2*x-7*y))
             + rng.normal(0,0.025,(n,n)))
    piksel = np.ones((n,n,4), dtype=np.float32)
    for c,v in enumerate(warna):
        piksel[:,:,c] = np.clip(v*(1+noise),0,1)
    img = bpy.data.images.new(nama,width=n,height=n,alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(piksel.ravel())
    img.update()
    img.pack()
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    p = mat.node_tree.nodes.get("Principled BSDF")
    mat.node_tree.links.new(node.outputs["Color"],p.inputs["Base Color"])


def buat_material():
    tanah = material("MAT_Dupa_Tanah_Liat", (0.22,0.085,0.035),0.83)
    tekstur_butir(tanah,"Dupa_Gerabah_Butir",(0.48,0.255,0.14),17)
    bubuk = material("MAT_Dupa_Bubuk_Kayu", (0.15,0.045,0.022),0.94)
    tekstur_butir(bubuk,"Dupa_Bubuk_Butir",(0.37,0.15,0.082),23)
    return {"tanah":tanah, "bubuk":bubuk,
            "bambu":material("MAT_Dupa_Bambu", (0.29,0.15,0.055),0.88),
            "abu":material("MAT_Dupa_Abu", (0.34,0.32,0.28),0.97),
            "bara":material("MAT_Dupa_Bara", (0.42,0.036,0.006),0.77,
                            (1,0.09,0.008),4),
            "asap":material("MAT_Dupa_Asap", (0.68,0.70,0.68),1.0,alpha=0.16),
            "gelap":material("MAT_Dupa_Cincin_Tua", (0.12,0.047,0.022),0.80)}


def mesh_baru(nama, verts, faces, mat, uv_faces=None, halus=True):
    mesh=bpy.data.meshes.new(nama+"_Mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(nama,mesh)
    KOLEKSI.objects.link(obj)
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth=halus
    if uv_faces:
        uv=mesh.uv_layers.new(name="UVMap")
        for p,coords in zip(mesh.polygons,uv_faces):
            for li,co in zip(p.loop_indices,coords):
                uv.data[li].uv=co
    return obj


def putar(nama, profil, mat, n=48):
    # Profil penampang tertutup dengan radius nol sebagai satu titik.
    verts,rings,faces,uvs=[],[],[],[]
    zmin=min(z for r,z in profil)
    dz=max(z for r,z in profil)-zmin or 1
    for r,z in profil:
        if r==0:
            rings.append([len(verts)])
            verts.append((0,0,z))
        else:
            ring=[]
            for i in range(n):
                a=TAU*i/n
                ring.append(len(verts))
                verts.append((r*math.cos(a),r*math.sin(a),z))
            rings.append(ring)
    for k,a in enumerate(rings):
        k2=(k+1)%len(rings)
        b=rings[k2]
        if len(a)==len(b)==1:
            continue
        v1=(profil[k][1]-zmin)/dz
        v2=(profil[k2][1]-zmin)/dz
        for i in range(n):
            j=(i+1)%n
            u1,u2=i/n,(i+1)/n
            if len(a)==1:
                faces.append((a[0],b[j],b[i]))
                uvs.append((((u1+u2)/2,v1),(u2,v2),(u1,v2)))
            elif len(b)==1:
                faces.append((a[i],a[j],b[0]))
                uvs.append(((u1,v1),(u2,v1),((u1+u2)/2,v2)))
            else:
                faces.append((a[i],a[j],b[j],b[i]))
                uvs.append(((u1,v1),(u2,v1),(u2,v2),(u1,v2)))
    return mesh_baru(nama,verts,faces,mat,uvs)


def batang(nama, awal, akhir, profil, mat, n=12):
    # Profil radius sepanjang arah batang, koordinat mesh sudah dalam meter.
    awal,akhir=Vector(awal),Vector(akhir)
    t=(akhir-awal).normalized()
    u=t.cross(Vector((0,1,0))).normalized()
    v=t.cross(u).normalized()
    verts,faces,uvs=[],[],[]
    for f,r in profil:
        pusat=awal.lerp(akhir,f)
        for i in range(n):
            a=TAU*i/n
            verts.append(tuple(pusat+r*(u*math.cos(a)+v*math.sin(a))))
    for k in range(len(profil)-1):
        for i in range(n):
            j=(i+1)%n
            faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
            uvs.append(((i/n,profil[k][0]),((i+1)/n,profil[k][0]),
                        ((i+1)/n,profil[k+1][0]),(i/n,profil[k+1][0])))
    faces.extend([tuple(reversed(range(n))),
                  tuple(range((len(profil)-1)*n,len(profil)*n))])
    uvs.extend([tuple((0.5+0.4*math.cos(TAU*i/n),0.5+0.4*math.sin(TAU*i/n))
                      for i in reversed(range(n))),
                tuple((0.5+0.4*math.cos(TAU*i/n),0.5+0.4*math.sin(TAU*i/n))
                      for i in range(n))])
    return mesh_baru(nama,verts,faces,mat,uvs)


def buat_tempat(mat):
    profil=[(0,0),(0.052,0),(0.061,0.002),(0.068,0.005),
            (0.075,0.012),(0.076,0.017),(0.073,0.020),
            (0.069,0.020),(0.065,0.016),(0.059,0.011),
            (0.050,0.008),(0.018,0.008),(0,0.008)]
    obj=putar("Dupa_Tempat_Tanah_Liat",profil,mat["tanah"],48)
    bevel=obj.modifiers.new("Bevel_Bibir","BEVEL")
    bevel.width=0.0007
    bevel.segments=2
    bevel.limit_method="ANGLE"
    putar("Dupa_Cincin_Wadah",[(0.073,0.013),(0.0755,0.013),
          (0.0755,0.0145),(0.073,0.0145)],mat["gelap"],48)
    putar("Dupa_Dudukan",[(0.0035,0.008),(0.015,0.008),(0.014,0.012),
          (0.010,0.019),(0.008,0.022),(0.0035,0.022)],mat["tanah"],32)


def buat_batang(mat):
    a=Vector((0,0,0.013))
    ujung=Vector((0.073,0.006,0.263))
    def titik(z):
        return a.lerp(ujung,(z-a.z)/(ujung.z-a.z))
    batang("Dupa_Bambu",a,titik(0.058),[(0,0.0015),(1,0.0015)],mat["bambu"])
    batang("Dupa_Batang",titik(0.050),titik(0.252),
           [(0,0.0028),(0.10,0.0032),(0.85,0.0028),(1,0.0024)],mat["bubuk"])
    batang("Dupa_Bara",titik(0.250),titik(0.259),
           [(0,0.0025),(0.55,0.0027),(1,0.0019)],mat["bara"])
    batang("Dupa_Abu",titik(0.258),titik(0.264),
           [(0,0.0021),(0.55,0.0023),(1,0.0010)],mat["abu"],10)
    return titik(0.264)


def buat_asap(awal,mat):
    # Dua helai tipis bertaper, memakai material alpha glTF.
    for helai in range(2):
        verts,faces=[],[]
        n,m=29,6
        for i in range(n):
            t=i/(n-1)
            fase=helai*1.9
            x=awal.x+0.025*math.sin(t*9+fase)*t+helai*0.004*t
            y=awal.y+0.012*math.sin(t*7+fase)*t
            z=awal.z+(0.135-helai*0.022)*t
            r=(0.0007+0.0023*math.sin(math.pi*t)**0.8)*(1-0.85*t)
            for j in range(m):
                a=TAU*j/m
                verts.append((x+r*math.cos(a),y+r*math.sin(a),z))
        for i in range(n-1):
            for j in range(m):
                a,b=i*m+j,i*m+(j+1)%m
                faces.append((a,b,b+m,a+m))
        mesh_baru("Dupa_Asap_%02d"%(helai+1),verts,faces,mat)


def ekspor():
    folder=os.path.join(folder_proyek(),"assets","models")
    os.makedirs(folder,exist_ok=True)
    jalur=os.path.abspath(os.path.join(folder,"dupa.glb"))
    hasil=bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur,export_format="GLB",
        export_apply=True,export_materials="EXPORT",export_image_format="AUTO",
        export_yup=True,use_selection=False,collection=KOLEKSI.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("Ekspor berhasil:",jalur,"|",os.path.getsize(jalur),"byte")


def main():
    global KOLEKSI
    lama=bpy.data.collections.get("Dupa_Tradisional")
    if lama:
        for obj in list(lama.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(lama)
    KOLEKSI=bpy.data.collections.new("Dupa_Tradisional")
    bpy.context.scene.collection.children.link(KOLEKSI)
    mat=buat_material()
    buat_tempat(mat)
    ujung=buat_batang(mat)
    buat_asap(ujung,mat["asap"])
    ekspor()


if __name__=="__main__":
    main()
