"""Konversi semak.glb menjadi sprite 2D transparan.
Sumber: assets/models/semak.glb (tidak diubah).
Jalankan: blender -b -P tools/blender/semak_2d.py
"""
import bpy
import os
from pathlib import Path
from mathutils import Vector

def main():
    root=Path(__file__).resolve().parents[2]
    sumber=root/"assets"/"models"/"semak.glb"
    hasil=root/"assets"/"images"/"semak.png"
    if not sumber.is_file():
        raise FileNotFoundError(sumber)
    os.makedirs(hasil.parent,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(sumber))
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    if not meshes:
        raise RuntimeError("Model semak tidak memiliki mesh.")
    titik=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in titik) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in titik) for i in range(3)))
    tengah=(lo+hi)*.5
    scene=bpy.context.scene
    data=bpy.data.cameras.new("Semak_Kamera")
    cam=bpy.data.objects.new("Semak_Kamera",data)
    scene.collection.objects.link(cam)
    cam.location=tengah+Vector((0,-5,.42))
    cam.rotation_euler=(tengah-cam.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    kanan=cam.rotation_euler.to_matrix() @ Vector((1,0,0))
    atas=cam.rotation_euler.to_matrix() @ Vector((0,1,0))
    px=[(p-tengah).dot(kanan) for p in titik]
    py=[(p-tengah).dot(atas) for p in titik]
    cam.location+=kanan*((min(px)+max(px))*.5)+atas*((min(py)+max(py))*.5)
    data.ortho_scale=max(max(px)-min(px),(max(py)-min(py))*1024/768)*1.14
    scene.camera=cam
    for nama,pos,daya,ukuran in [
        ("Key",tengah+Vector((-2,-3,4)),420,3),
        ("Fill",tengah+Vector((2,1,3)),180,3)]:
        lampdata=bpy.data.lights.new(nama,"AREA")
        lampdata.energy=daya
        lampdata.shape="DISK"
        lampdata.size=ukuran
        lamp=bpy.data.objects.new(nama,lampdata)
        scene.collection.objects.link(lamp)
        lamp.location=pos
        lamp.rotation_euler=(tengah-pos).to_track_quat("-Z","Y").to_euler()
    scene.world=bpy.data.worlds.new("Semak_World")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.55,.55,.55,1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.6
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=8
    scene.render.resolution_x=1024
    scene.render.resolution_y=768
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.image_settings.color_depth="8"
    scene.render.use_stamp=False
    scene.render.filepath=str(hasil)
    bpy.ops.render.render(write_still=True)
    if not os.path.exists(hasil) or os.path.getsize(hasil)==0:
        raise RuntimeError("Render PNG gagal.")
    print("SUKSES:",hasil,"Ukuran:",os.path.getsize(hasil),"byte")

if __name__=="__main__":
    main()
