"""
Sepeda Ontel (Menjelang Fajar)
Pembuat: Callista Rahma Putri (251511004)
Target: Blender 3.6+
Ekspor: buka scene sepeda, lalu Run Script di Scripting.
Output: assets/models/sepeda_ontel.glb

Sumbu X = panjang (depan +X), Y = lebar, Z = tinggi. Satuan meter.
"""

import math
import os
import tempfile

import bpy
from mathutils import Vector

TAU = math.tau
KOLEKSI = None
NAMA_BERKAS = "sepeda_ontel.glb"
Z_RODA = 0.355
BELAKANG = (-0.56, 0, Z_RODA)
DEPAN = (0.56, 0, Z_RODA)
BB = Vector((-0.10, 0, 0.32))
JOK = Vector((-0.29, 0, 0.79))
KEPALA_ATAS = Vector((0.34, 0, 0.83))
KEPALA_BAWAH = Vector((0.39, 0, 0.68))


def bersihkan_adegan():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    lama = bpy.data.collections.get("Sepeda_Ontel")
    if lama:
        bpy.data.collections.remove(lama)


def folder_proyek():
    """Cari root dari file tersimpan, lalu lokasi repo yang telah diverifikasi."""
    sumber = [globals().get("__file__"), bpy.data.filepath]
    sumber.extend(
        bpy.path.abspath(t.filepath) for t in bpy.data.texts
        if t.filepath and os.path.basename(t.filepath).lower() == "sepeda_ontel.py"
    )
    for file in sumber:
        if not file or not os.path.isabs(file) or not os.path.isfile(file):
            continue
        folder = os.path.dirname(os.path.realpath(file))
        while True:
            if os.path.isfile(os.path.join(folder, "project.godot")) and os.path.isdir(
                os.path.join(folder, "tools", "blender")
            ):
                return folder
            induk = os.path.dirname(folder)
            if induk == folder:
                break
            folder = induk

    # Lokasi proyek pada komputer ini, termasuk saat Text Editor belum disimpan.
    lokasi = r"D:\Coding\GitHub\MenjelangFajar-Baru"
    if os.path.isfile(os.path.join(lokasi, "project.godot")) and os.path.isfile(
        os.path.join(lokasi, "tools", "blender", "sepeda_ontel.py")
    ):
        return os.path.realpath(lokasi)
    raise RuntimeError(
        "Root MenjelangFajar tidak ditemukan. Simpan script di tools/blender "
        "dalam proyek yang berisi project.godot."
    )


def ekspor(nama_berkas=NAMA_BERKAS):
    """Ekspor koleksi yang sudah ada tanpa membangun atau mengubah model."""
    sementara = None
    try:
        koleksi = bpy.data.collections.get("Sepeda_Ontel")
        if koleksi is None or not any(o.type == "MESH" for o in koleksi.all_objects):
            raise RuntimeError("Koleksi Sepeda_Ontel tidak ditemukan atau tidak berisi mesh. "
                               "Buka scene yang sudah berisi sepeda terlebih dahulu.")
        folder = os.path.join(folder_proyek(), "assets", "models")
        os.makedirs(folder, exist_ok=True)
        jalur = os.path.abspath(os.path.join(folder, nama_berkas))
        # Tulis ke berkas sementara di folder tujuan agar hasil lama tetap aman bila gagal.
        fd, sementara = tempfile.mkstemp(prefix=".sepeda_ontel_", suffix=".glb", dir=folder)
        os.close(fd)
        hasil = bpy.ops.export_scene.gltf(
            export_copyright='Pembuat: Callista Rahma Putri (251511004)',
            filepath=sementara, export_format="GLB", export_apply=True,
            export_yup=True, export_materials="EXPORT", export_image_format="AUTO",
            use_selection=False, use_visible=False, use_renderable=False,
            collection=koleksi.name
        )
        if ("FINISHED" not in hasil or not os.path.exists(sementara)
                or os.path.getsize(sementara) == 0):
            raise RuntimeError("Exporter tidak menghasilkan GLB yang valid.")
        with open(sementara, "rb") as file:
            if file.read(4) != b"glTF":
                raise RuntimeError("Berkas hasil bukan GLB.")
        os.replace(sementara, jalur)
        sementara = None
        if not os.path.exists(jalur) or os.path.getsize(jalur) == 0:
            raise RuntimeError("Berkas tujuan tidak ditemukan atau kosong.")
        print("Ekspor Sepeda_Ontel berhasil:", jalur, "|", os.path.getsize(jalur), "byte")
        return jalur
    except Exception as exc:
        print("ERROR ekspor Sepeda_Ontel:", exc)
        raise RuntimeError("Ekspor Sepeda_Ontel gagal: " + str(exc)) from exc
    finally:
        if sementara and os.path.exists(sementara):
            os.remove(sementara)


def material(nama, warna, kasar, metal=0, transmisi=0):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = (*warna, 1)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Metallic"].default_value = metal
    p.inputs["Transmission Weight"].default_value = transmisi
    return mat


def buat_material():
    return {
        "cat": material("MAT_Cat_Hijau_Tua", (0.025, 0.060, 0.039), 0.49, 0.48),
        "ban": material("MAT_Karet_Ban", (0.012, 0.014, 0.013), 0.88),
        "baja": material("MAT_Baja_Kusam", (0.32, 0.35, 0.34), 0.39, 0.82),
        "gelap": material("MAT_Baja_Gelap", (0.055, 0.060, 0.056), 0.54, 0.75),
        "kulit": material("MAT_Kulit_Sadel", (0.105, 0.043, 0.021), 0.68),
        "aksen": material("MAT_Kuningan_Tua", (0.23, 0.15, 0.055), 0.48, 0.74),
        "kaca": material("MAT_Kaca_Lampu", (0.92, 0.94, 0.88), 0.12, 0, 1),
        "reflektor": material("MAT_Reflektor", (0.48, 0.43, 0.31), 0.30, 0.82),
    }


def mesh_baru(nama, verts, faces, mat, halus=True):
    # Titik mesh disimpan relatif terhadap pusat objek.
    pusat = sum((Vector(v) for v in verts), Vector()) / len(verts)
    mesh = bpy.data.meshes.new(nama + "_Mesh")
    mesh.from_pydata([Vector(v)-pusat for v in verts], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    KOLEKSI.objects.link(obj)
    obj.location = pusat
    mesh.materials.append(mat)
    if halus:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def bevel(obj, lebar=0.001):
    mod = obj.modifiers.new("Bevel_Tepi", "BEVEL")
    mod.width = lebar
    mod.segments = 2
    mod.limit_method = "ANGLE"
    return obj


def balok(nama, posisi, ukuran, mat, tepi=0.001):
    bpy.ops.mesh.primitive_cube_add(location=posisi)
    obj = bpy.context.object
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    KOLEKSI.objects.link(obj)
    obj.name = nama
    obj.dimensions = ukuran
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return bevel(obj, tepi) if tepi else obj


def tabung(nama, jalur, radius, mat, sisi=10):
    # Penampang bundar sepanjang jalur, termasuk tutup pada kedua ujung.
    pts = [Vector(p) for p in jalur]
    verts, faces = [], []
    n = None
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        if n is None:
            ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((0, 0, 1))
            n = t.cross(ref).normalized()
        else:
            n = (n-t*n.dot(t)).normalized()
        b = t.cross(n).normalized()
        for j in range(sisi):
            a = TAU*j/sisi
            verts.append(p + radius*(n*math.cos(a)+b*math.sin(a)))
    for i in range(len(pts)-1):
        for j in range(sisi):
            a, b = i*sisi+j, i*sisi+(j+1)%sisi
            faces.append((a, b, b+sisi, a+sisi))
    faces.extend([tuple(reversed(range(sisi))),
                  tuple(range((len(pts)-1)*sisi, len(pts)*sisi))])
    return mesh_baru(nama, verts, faces, mat)


def batang(nama, a, b, r, mat, sisi=12):
    return tabung(nama, [a, b], r, mat, sisi)


def lintasan_halus(titik, langkah=6):
    p = [Vector(v) for v in titik]
    q = [p[0]] + p + [p[-1]]
    hasil = []
    for i in range(1, len(q)-2):
        a, b, c, d = q[i-1:i+3]
        for j in range(langkah):
            t = j / langkah
            hasil.append(0.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t
                              +(-a+3*b-3*c+d)*t*t*t))
    return hasil+[p[-1]]


def cincin_roda(nama, pusat, radius, tebal, mat, n=64, m=10):
    # Cincin pada bidang XZ, sumbu putarnya Y.
    x, y, z = pusat
    verts, faces = [], []
    for i in range(n):
        a = TAU*i/n
        for j in range(m):
            b = TAU*j/m
            r = radius+tebal*math.cos(b)
            verts.append((x+r*math.cos(a), y+tebal*math.sin(b), z+r*math.sin(a)))
    for i in range(n):
        for j in range(m):
            a, b = i*m+j, i*m+(j+1)%m
            c, d = ((i+1)%n)*m+(j+1)%m, ((i+1)%n)*m+j
            faces.append((a, b, c, d))
    return mesh_baru(nama, verts, faces, mat)


def gabung(nama, objek):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objek:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objek[0]
    bpy.ops.object.join()
    bpy.context.object.name = nama
    return bpy.context.object


def buat_roda(label, pusat, mat):
    x, _, z = pusat
    cincin_roda("Sepeda_Ban_"+label, pusat, 0.329, 0.026, mat["ban"], 64, 12)
    cincin_roda("Sepeda_Velg_"+label, pusat, 0.299, 0.010, mat["baja"], 64, 8)
    batang("Sepeda_Hub_"+label, (x,-0.052,z), (x,0.052,z), 0.021, mat["baja"], 16)
    batang("Sepeda_Axel_"+label, (x,-0.069,z), (x,0.069,z), 0.008, mat["gelap"])
    spokes = []
    for i in range(28):
        a = TAU*i/28
        sisi = -1 if i%2 else 1
        h = a + sisi*0.22
        awal = (x+0.017*math.cos(h), sisi*0.032, z+0.017*math.sin(h))
        akhir = (x+0.294*math.cos(a), 0, z+0.294*math.sin(a))
        spokes.append(batang("Jari", awal, akhir, 0.0017, mat["baja"], 6))
    gabung("Sepeda_Jari_Jari_"+label, spokes)


def buat_rangka(mat):
    cat = mat["cat"]
    batang("Sepeda_Frame_Seat_Tube", BB, JOK, 0.019, cat)
    batang("Sepeda_Frame_Top_Tube", JOK, KEPALA_ATAS, 0.017, cat)
    batang("Sepeda_Frame_Down_Tube", BB, KEPALA_BAWAH, 0.021, cat)
    batang("Sepeda_Frame_Head_Tube", KEPALA_BAWAH, KEPALA_ATAS, 0.025, cat)
    for sisi, y in (("Left", 0.04), ("Right", -0.04)):
        batang("Sepeda_Frame_Chain_Stay_"+sisi, (BB.x,y*0.55,BB.z),
               (BELAKANG[0],y,Z_RODA), 0.012, cat)
        batang("Sepeda_Frame_Seat_Stay_"+sisi, (JOK.x,y*0.4,JOK.z-0.025),
               (BELAKANG[0],y,Z_RODA), 0.011, cat)
        jalur = lintasan_halus([(0.39,y*0.35,0.68), (0.42,y,0.57),
                                (0.49,y,0.42), (0.56,y,Z_RODA)], 5)
        tabung("Sepeda_Fork_"+sisi, jalur, 0.013, cat)
    batang("Sepeda_Seat_Post", JOK, (-0.31,0,0.86), 0.012, mat["baja"])
    batang("Sepeda_Bottom_Bracket", (BB.x,-0.05,BB.z), (BB.x,0.05,BB.z),
           0.026, mat["gelap"], 16)


def buat_setang(mat):
    batang("Sepeda_Stem", KEPALA_ATAS, (0.31,0,0.96), 0.015, mat["baja"])
    jalur = lintasan_halus([(0.17,-0.25,0.94), (0.23,-0.24,0.95),
                            (0.31,-0.15,0.965), (0.32,0,0.96),
                            (0.31,0.15,0.965), (0.23,0.24,0.95),
                            (0.17,0.25,0.94)], 5)
    tabung("Sepeda_Handlebar", jalur, 0.012, mat["baja"])
    for label, s in (("Left",1), ("Right",-1)):
        batang("Sepeda_Grip_"+label, (0.17,s*0.25,0.94),
               (0.23,s*0.24,0.95), 0.018, mat["ban"], 12)
    batang("Sepeda_Bell_Stem", (0.31,0.075,0.96), (0.31,0.075,0.986), 0.008, mat["gelap"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=(0.31,0.075,0.995))
    obj = bpy.context.object
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    KOLEKSI.objects.link(obj)
    obj.name = "Sepeda_Bell"
    obj.scale = (0.024,0.024,0.014)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat["aksen"])


def buat_sadel(mat):
    # Penampang melintang melebar di belakang dan meruncing di hidung.
    penampang = [(-0.435,0.035,0.009,0.865), (-0.414,0.077,0.018,0.873),
                 (-0.375,0.087,0.020,0.878), (-0.330,0.074,0.019,0.875),
                 (-0.285,0.043,0.017,0.869), (-0.235,0.026,0.014,0.866),
                 (-0.205,0.012,0.009,0.867)]
    verts, faces = [], []
    n = 12
    for x, lebar, tebal, z in penampang:
        for i in range(n):
            a = TAU*i/n
            verts.append((x, lebar*math.cos(a), z+tebal*math.sin(a)))
    for i in range(len(penampang)-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    faces.extend([tuple(reversed(range(n))), tuple(range((len(penampang)-1)*n,len(penampang)*n))])
    mesh_baru("Sepeda_Seat", verts, faces, mat["kulit"])


def buat_gear(nama, pusat, radius, gigi, mat):
    x,y,z = pusat
    verts, faces = [], []
    n = gigi*4
    for yy in (y-0.0025,y+0.0025):
        for dalam in (False, True):
            for i in range(n):
                a = TAU*i/n
                r = radius*0.73 if dalam else radius*(1 if i%4 in (1,2) else 0.94)
                verts.append((x+r*math.cos(a),yy,z+r*math.sin(a)))
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,j+n,i+n), (2*n+i,3*n+i,3*n+j,2*n+j),
                      (i,2*n+i,2*n+j,j), (n+i,n+j,3*n+j,3*n+i)])
    return mesh_baru(nama, verts, faces, mat, False)


def buat_rantai(jalur, mat):
    """Pelat rantai berulang sepanjang lintasan, disatukan menjadi satu mesh."""
    pts = [Vector(p) for p in jalur]
    jarak = [0.0]
    for a, b in zip(pts, pts[1:]):
        jarak.append(jarak[-1] + (b-a).length)
    jumlah = max(8, round(jarak[-1]/0.0127))
    def posisi(s):
        s %= jarak[-1]
        for i in range(len(jarak)-1):
            if s <= jarak[i+1]:
                t = (s-jarak[i]) / max(1e-9, jarak[i+1]-jarak[i])
                return pts[i].lerp(pts[i+1], t)
        return pts[0].copy()
    verts, faces = [], []
    for i in range(jumlah):
        a = posisi(jarak[-1]*i/jumlah)
        b = posisi(jarak[-1]*(i+1)/jumlah)
        arah = (b-a).normalized()
        samping = Vector((-arah.z, 0, arah.x))
        pusat = (a+b)/2
        panjang = (b-a).length/2
        # Ujung pelat membulat, bergantian di sisi dalam dan luar.
        for sisi in (-1, 1):
            y = sisi*(0.0032 + (i%2)*0.0014)
            awal = len(verts)
            for tebal in (-0.0007, 0.0007):
                for j in range(8):
                    sudut = TAU*j/8
                    p = pusat + arah*((panjang+0.0015)*math.cos(sudut))
                    p += samping*(0.0025*math.sin(sudut))
                    p.y += y+tebal
                    verts.append(tuple(p))
            faces.extend([tuple(awal+j for j in reversed(range(8))),
                          tuple(awal+8+j for j in range(8))])
            for j in range(8):
                k = (j+1)%8
                faces.append((awal+j, awal+k, awal+8+k, awal+8+j))
    return mesh_baru("Sepeda_Chain", verts, [tuple(reversed(f)) for f in faces], mat, False)


def buat_transmisi(mat):
    y = -0.067
    buat_gear("Sepeda_Chainring", (BB.x,y,BB.z), 0.092, 28, mat["baja"])
    buat_gear("Sepeda_Rear_Sprocket", (BELAKANG[0],y,Z_RODA), 0.042, 14, mat["baja"])
    for i in range(5):
        a = TAU*i/5
        batang("Sepeda_Chainring_Arm_%02d"%i, (BB.x,y,BB.z),
               (BB.x+0.073*math.cos(a),y,BB.z+0.073*math.sin(a)), 0.006, mat["baja"], 8)
    # Garis singgung luar menghubungkan dua sprocket berbeda ukuran.
    c1, c2 = Vector((BELAKANG[0], Z_RODA)), Vector((BB.x,BB.z))
    r1,r2 = 0.043,0.093
    d = c2-c1
    phi = math.atan2(d.y,d.x)
    alpha = math.acos((r1-r2)/d.length)
    atas,bawah = phi+alpha,phi-alpha
    def titik(c,r,a):
        return (c.x+r*math.cos(a),y,c.y+r*math.sin(a))
    jalur = [titik(c1,r1,atas)]
    for i in range(25):
        a = atas+(bawah-atas)*i/24
        jalur.append(titik(c2,r2,a))
    for i in range(17):
        a = bawah+(atas-TAU-bawah)*i/16
        jalur.append(titik(c1,r1,a))
    buat_rantai(jalur, mat["gelap"])
    for label, s in (("Right",-1), ("Left",1)):
        a = 0.60 if s < 0 else 0.60+math.pi
        x,z = BB.x+0.165*math.cos(a), BB.z+0.165*math.sin(a)
        batang("Sepeda_Crank_"+label, (BB.x,s*0.072,BB.z), (x,s*0.085,z), 0.012, mat["baja"])
        batang("Sepeda_Pedal_Axle_"+label, (x,s*0.085,z), (x,s*0.17,z), 0.006, mat["baja"])
        balok("Sepeda_Pedal_"+label, (x,s*0.145,z), (0.075,0.065,0.022), mat["ban"], 0.004)


def buat_spatbor(label, pusat, mat):
    x,_,z = pusat
    verts, faces = [], []
    n = 36
    for i in range(n+1):
        a = math.radians(12+156*i/n)
        for j in range(5):
            y = (j/4-0.5)*0.069
            r = 0.376-0.009*(2*j/4-1)**2
            verts.append((x+r*math.cos(a),y,z+r*math.sin(a)))
    for i in range(n):
        for j in range(4):
            a=i*5+j
            faces.append((a,a+1,a+6,a+5))
    obj=mesh_baru("Sepeda_Spatbor_"+label, verts, faces, mat["cat"])
    mod=obj.modifiers.new("Tebal_Pelat", "SOLIDIFY")
    mod.thickness=0.0025
    for s in (-1,1):
        batang("Sepeda_Spatbor_Stay_"+label+str(s), (x,s*0.04,z),
               (x-0.30,s*0.031,z+0.22), 0.004, mat["baja"], 8)


def buat_rak_lampu(mat):
    for s in (-1,1):
        y=s*0.075
        batang("Sepeda_Rack_Rail_"+str(s), (-0.85,y,0.775), (-0.31,y,0.775), 0.007, mat["cat"])
        batang("Sepeda_Rack_Stay_"+str(s), (-0.56,s*0.045,Z_RODA), (-0.80,y,0.775), 0.006, mat["baja"])
        batang("Sepeda_Rack_Mount_"+str(s), (-0.31,y,0.775), (-0.29,0,0.79), 0.006, mat["baja"])
    for i in range(5):
        x=-0.83+i*0.12
        batang("Sepeda_Rack_Cross_%02d"%i, (x,-0.075,0.775), (x,0.075,0.775), 0.005, mat["cat"], 8)
    batang("Sepeda_Lamp_Mount", (0.39,0,0.71), (0.46,0,0.78), 0.008, mat["baja"])
    batang("Sepeda_Lamp_Case", (0.43,0,0.80), (0.493,0,0.80), 0.037, mat["gelap"], 24)
    batang("Sepeda_Lamp_Reflector", (0.492,0,0.80), (0.495,0,0.80), 0.032, mat["reflektor"], 24)
    batang("Sepeda_Lamp_Glass", (0.496,0,0.80), (0.500,0,0.80), 0.030, mat["kaca"], 24)


def buat_model_baru():
    global KOLEKSI
    bersihkan_adegan()
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.scene.unit_settings.scale_length=1
    KOLEKSI=bpy.data.collections.new("Sepeda_Ontel")
    bpy.context.scene.collection.children.link(KOLEKSI)
    mat=buat_material()
    buat_roda("Rear", BELAKANG, mat)
    buat_roda("Front", DEPAN, mat)
    buat_rangka(mat)
    buat_setang(mat)
    buat_sadel(mat)
    buat_transmisi(mat)
    buat_spatbor("Rear", BELAKANG, mat)
    buat_spatbor("Front", DEPAN, mat)
    buat_rak_lampu(mat)
    # Bevel kecil pada sambungan logam utama.
    for obj in list(KOLEKSI.objects):
        if obj.name.startswith(("Sepeda_Frame_", "Sepeda_Chainring", "Sepeda_Rear_Sprocket",
                                "Sepeda_Crank_", "Sepeda_Rack_Rail_")):
            bevel(obj, 0.0008)
    root=bpy.data.objects.new("Sepeda_Ontel_Root", None)
    KOLEKSI.objects.link(root)
    for obj in list(KOLEKSI.objects):
        if obj != root:
            obj.parent=root
    bpy.context.view_layer.update()
    print("Sepeda siap:", len(KOLEKSI.objects), "objek.")
    ekspor(NAMA_BERKAS)


def main():
    # Ekspor scene aktif tanpa membuat ulang model.
    ekspor(NAMA_BERKAS)


if __name__ == "__main__":
    main()
