"""
Karpet Kampung · Menjelang Fajar
Pembuat: Callista Rahma Putri (251511004)
Blender 3.6+ | Karpet mendatar, panjang mengikuti X, atas +Z.
Jalankan melalui Scripting atau:
  blender --background --python tools/blender/karpet_kampung.py
Output: assets/models/karpet_kampung.glb
"""

import math
import os
import random

import bpy
import numpy as np
from mathutils import Vector

PANJANG = 1.65
LEBAR = 1.05
TEBAL = 0.009
KOLEKSI = None


def folder_proyek():
    sumber = [globals().get("__file__")]
    sumber.extend(bpy.path.abspath(t.filepath) for t in bpy.data.texts
                  if t.filepath and os.path.basename(t.filepath).lower() == "karpet_kampung.py")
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
    raise RuntimeError("Root proyek tidak ditemukan. Simpan script di tools/blender.")


def material(nama, warna, kasar=0.95):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    return mat


def gambar_pak(nama, piksel, data=False):
    h,w,_ = piksel.shape
    img = bpy.data.images.new(nama, width=w, height=h, alpha=False)
    img.colorspace_settings.name = "Non-Color" if data else "sRGB"
    img.pixels.foreach_set(np.ascontiguousarray(piksel, dtype=np.float32).ravel())
    img.update()
    img.pack()
    return img


def buat_tenun():
    # Motif belah ketupat dan garis bingkai dihitung dalam ukuran fisik karpet.
    w,h = 1280,816
    j,i = np.mgrid[0:h,0:w].astype(np.float32)
    x,y = (i/(w-1)-0.5)*PANJANG, (j/(h-1)-0.5)*LEBAR
    dx,dy = PANJANG/2-np.abs(x), LEBAR/2-np.abs(y)
    tepi = np.minimum(dx,dy)
    marun = np.array((0.42,0.15,0.105), dtype=np.float32)
    krem = np.array((0.74,0.59,0.37), dtype=np.float32)
    coklat = np.array((0.235,0.105,0.055), dtype=np.float32)
    hijau = np.array((0.16,0.255,0.16), dtype=np.float32)
    rgb = np.empty((h,w,3), dtype=np.float32)
    rgb[:] = marun

    def isi(mask, warna):
        rgb[mask] = warna

    # Medali berselang-seling pada bidang tengah.
    baris = np.floor((y+0.09)/0.18).astype(np.int32)
    xx = ((x + (baris%2)*0.115 + 0.115) % 0.23 - 0.115)/0.105
    yy = ((y+0.09)%0.18-0.09)/0.082
    d = np.abs(xx)+np.abs(yy)
    bidang = tepi > 0.105
    isi(bidang & (np.abs(d-0.82)<0.065), krem)
    isi(bidang & (d<0.48), coklat)
    isi(bidang & (np.abs(d-0.32)<0.10), hijau)
    isi(bidang & (d<0.14), krem)
    # Garis kecil penghubung di antara medali.
    isi(bidang & (np.abs(d-1.05)<0.035), coklat)

    isi(tepi <= 0.105, coklat)
    isi((tepi>0.010)&(tepi<0.016), krem)
    isi((tepi>0.021)&(tepi<0.026), hijau)
    pita = (tepi>0.030)&(tepi<0.080)
    sepanjang = np.where(dx<dy, y, x)
    d_pita = np.abs(((sepanjang/0.055+0.5)%1)-0.5)/0.43 + np.abs(tepi-0.055)/0.022
    isi(pita & (np.abs(d_pita-0.8)<0.16), krem)
    isi(pita & (d_pita<0.27), hijau)
    isi((tepi>0.086)&(tepi<0.091), krem)
    isi((tepi>0.098)&(tepi<0.102), marun)

    # Serat silang dan perubahan warna lembut, tetap terbaca dari jauh.
    rng = np.random.default_rng(51)
    tau = math.tau
    tenun = (0.028*np.sin(tau*x/0.0031)*np.sin(tau*y/0.0035)
             + 0.018*np.cos(tau*(x/0.0062+y/0.007)))
    aus = (0.035*np.sin(tau*(x/0.63+y/0.71))
           +0.022*np.cos(tau*(x/0.38-y/0.51)))
    variasi = np.clip(1+tenun+aus+rng.normal(0,0.012,(h,w)),0.82,1.14)
    rgba = np.ones((h,w,4), dtype=np.float32)
    rgba[:,:,:3] = np.clip(rgb*variasi[:,:,None],0,1)
    warna = gambar_pak("Karpet_Motif_Tenun", rgba)

    # Normal tangent sederhana dari persilangan benang.
    nx = 0.16*np.cos(tau*x/0.0031)*np.sin(tau*y/0.0035)
    ny = 0.16*np.sin(tau*x/0.0031)*np.cos(tau*y/0.0035)
    nz = np.ones_like(nx)
    panjang = np.sqrt(nx*nx+ny*ny+nz*nz)
    normal = np.ones((h,w,4),dtype=np.float32)
    normal[:,:,0] = nx/panjang*0.5+0.5
    normal[:,:,1] = ny/panjang*0.5+0.5
    normal[:,:,2] = nz/panjang*0.5+0.5
    normal_img = gambar_pak("Karpet_Normal_Tenun", normal, True)
    mat = material("MAT_Karpet_Motif_Tenun", (0.22,0.06,0.035))
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    p = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = warna
    tex.location = (-550,220)
    links.new(tex.outputs["Color"],p.inputs["Base Color"])
    ntex = nodes.new("ShaderNodeTexImage")
    ntex.image = normal_img
    ntex.location = (-550,-100)
    n = nodes.new("ShaderNodeNormalMap")
    n.inputs["Strength"].default_value = 0.45
    n.location = (-260,-80)
    links.new(ntex.outputs["Color"],n.inputs["Color"])
    links.new(n.outputs["Normal"],p.inputs["Normal"])
    return mat, material("MAT_Karpet_Tepi", (0.075,0.025,0.014)), \
        material("MAT_Rumbai_Krem_Tua", (0.38,0.28,0.15))


def mesh_baru(nama, verts, faces, mat, induk=None):
    mesh = bpy.data.meshes.new(nama+"_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    obj.parent = induk
    mesh.materials.append(mat)
    return obj


def posisi_xy(u,v):
    return (u*PANJANG/2 + 0.0025*math.sin(9*v+0.5)*abs(u)**12,
            v*LEBAR/2 + 0.0020*math.sin(11*u-0.3)*abs(v)**12)


def buat_badan(motif, tepi):
    nx,ny = 41,27
    verts,faces,uv_verts = [],[],[]
    for atas in (False,True):
        for j in range(ny):
            v=2*j/(ny-1)-1
            for i in range(nx):
                u=2*i/(nx-1)-1
                x,y=posisi_xy(u,v)
                gelombang = 0.0012*(0.5+0.5*math.sin(5*u+2*v))*math.sin(3*v-u)**2
                z=TEBAL+gelombang if atas else 0.0
                verts.append((x,y,z))
                uv_verts.append(((u+1)/2,(v+1)/2))
    n=nx*ny
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i
            q=(a,a+1,a+nx+1,a+nx)
            faces.append(tuple(reversed(q)))
            faces.append(tuple(k+n for k in q))
    awal_sisi=len(faces)
    keliling=(list(range(nx)) + [j*nx+nx-1 for j in range(1,ny)]
              + list(range(n-2,n-nx-1,-1)) + [j*nx for j in range(ny-2,0,-1)])
    for i,a in enumerate(keliling):
        b=keliling[(i+1)%len(keliling)]
        faces.append((a,b,b+n,a+n))
    obj=mesh_baru("Karpet_Kampung",verts,faces,motif)
    obj.data.materials.append(tepi)
    uv=obj.data.uv_layers.new(name="UVMap")
    for p in obj.data.polygons:
        if p.index>=awal_sisi:
            p.material_index=1
        else:
            p.use_smooth=True
        for li in p.loop_indices:
            uv.data[li].uv=uv_verts[obj.data.loops[li].vertex_index]
    return obj


def buat_rumbai(label, arah, mat, induk):
    rng=random.Random(100+arah)
    verts,faces=[],[]
    sisi=5
    # Serat pendek sedikit berpencar, semua ujung berada di atas lantai.
    for i in range(83):
        v=-0.985+1.97*i/82
        x,y=posisi_xy(arah,v)
        panjang=rng.uniform(0.031,0.047)
        geser=rng.uniform(-0.005,0.005)
        awal=len(verts)
        for t,r in ((0,0.0012),(0.48,0.0010),(1,0.00045)):
            pusat=Vector((x+arah*panjang*t,y+geser*t*t,
                          0.0045-0.0026*t+0.0006*math.sin(math.pi*t)))
            for k in range(sisi):
                a=math.tau*k/sisi
                verts.append(tuple(pusat+Vector((0,r*math.cos(a),r*math.sin(a)))))
        for j in range(2):
            for k in range(sisi):
                a=awal+j*sisi+k
                b=awal+j*sisi+(k+1)%sisi
                f=(a,b,b+sisi,a+sisi)
                faces.append(f if arah>0 else tuple(reversed(f)))
        faces.append(tuple(awal+2*sisi+k for k in (range(sisi) if arah>0 else reversed(range(sisi)))))
    obj=mesh_baru("Karpet_Rumbai_"+label,verts,faces,mat,induk)
    for p in obj.data.polygons:
        p.use_smooth=True
    return obj


def ekspor():
    folder=os.path.join(folder_proyek(),"assets","models")
    os.makedirs(folder,exist_ok=True)
    jalur=os.path.abspath(os.path.join(folder,"karpet_kampung.glb"))
    hasil=bpy.ops.export_scene.gltf(
        export_copyright='Pembuat: Callista Rahma Putri (251511004)',filepath=jalur, export_format="GLB",
        export_apply=True, export_materials="EXPORT", export_image_format="AUTO",
        export_yup=True, use_selection=False, collection=KOLEKSI.name)
    if "FINISHED" not in hasil or not os.path.exists(jalur) or os.path.getsize(jalur)==0:
        raise RuntimeError("Ekspor gagal: "+jalur)
    print("Ekspor berhasil:",jalur,"|",os.path.getsize(jalur),"byte")


def main():
    global KOLEKSI
    # Hanya mengganti koleksi aset ini saat dijalankan ulang.
    lama=bpy.data.collections.get("Karpet_Kampung")
    if lama:
        for obj in list(lama.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(lama)
    KOLEKSI=bpy.data.collections.new("Karpet_Kampung")
    bpy.context.scene.collection.children.link(KOLEKSI)
    motif,tepi,rumbai=buat_tenun()
    karpet=buat_badan(motif,tepi)
    buat_rumbai("Kiri",-1,rumbai,karpet)
    buat_rumbai("Kanan",1,rumbai,karpet)
    ekspor()


if __name__ == "__main__":
    main()
