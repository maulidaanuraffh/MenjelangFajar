"""Model 3D Semak Rimbun Oval & Bulat Bertumpuk (semak.glb) untuk Menjelang Fajar.
Dibentuk dari tumpukan bola dan oval mulus (smooth shading) sehingga terlihat rapi,
alami, dan serasi dengan gaya visual game. Titik asal di dasar (0, 0, 0).

Jalankan:
    blender --background --python tools/blender/semak.py
"""

import os
import bpy
import bmesh

FOLDER = os.path.dirname(os.path.abspath(__file__))
KELUAR = os.path.normpath(os.path.join(FOLDER, "..", "..", "assets", "models", "semak.glb"))


def bersihkan_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def buat_material(nama, warna, roughness=0.90):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*warna, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def tambah_oval(nama, pusat, skala, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * skala[0] + pusat[0]
        v.co.y = v.co.y * skala[1] + pusat[1]
        v.co.z = max(0.0, v.co.z * skala[2] + pusat[2])

    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(nama, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    bersihkan_scene()

    mat_gelap = buat_material("SemakGelap", (0.14, 0.28, 0.11), roughness=0.92)
    mat_sedang = buat_material("SemakSedang", (0.18, 0.34, 0.14), roughness=0.90)
    mat_terang = buat_material("SemakTerang", (0.22, 0.39, 0.16), roughness=0.88)

    # 8 bola & oval mulus bertumpuk (lebar ~1.05 m, tinggi ~0.95 m)
    gumpalan = [
        ("OvalInti", (0.00, 0.00, 0.34), (0.42, 0.38, 0.44), mat_sedang),
        ("BulatPuncak", (0.06, -0.04, 0.62), (0.30, 0.28, 0.32), mat_terang),
        ("OvalAtas", (-0.15, 0.08, 0.54), (0.27, 0.25, 0.28), mat_sedang),
        ("OvalSisi1", (0.32, 0.12, 0.24), (0.28, 0.25, 0.26), mat_gelap),
        ("OvalSisi2", (-0.31, 0.16, 0.26), (0.30, 0.26, 0.28), mat_gelap),
        ("BulatSisi3", (0.20, -0.29, 0.24), (0.27, 0.27, 0.26), mat_sedang),
        ("OvalSisi4", (-0.24, -0.24, 0.26), (0.28, 0.25, 0.28), mat_gelap),
        ("BulatDepan", (0.02, 0.32, 0.22), (0.26, 0.24, 0.24), mat_terang),
    ]
    semua = [tambah_oval(nama, pusat, skala, mat) for nama, pusat, skala, mat in gumpalan]

    # Gabungkan jadi 1 mesh tunggal agar ringan (1 draw call / siap GPU MultiMesh)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in semua:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = semua[0]
    bpy.ops.object.join()
    semua[0].name = "Semak"

    os.makedirs(os.path.dirname(KELUAR), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=KELUAR,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
    )
    print(f"Diekspor ke: {KELUAR}")


if __name__ == "__main__":
    main()
